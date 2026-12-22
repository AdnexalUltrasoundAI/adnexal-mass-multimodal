"""Validate the paired table and derive correctness from the original labels."""

import csv
from string import ascii_uppercase
from pathlib import Path

import pandas as pd

CLASSES = {0: "benign", 1: "borderline", 2: "malignant"}
GROUPS = ("Senior", "Middle-grade", "Junior")
READER_KEY = ["experience_group", "reader_id"]
COLUMNS = [
    "patient_id", "reader_id", "experience_group", "reference", "ai_prediction",
    "diagnosis_r1", "confidence_r1", "diagnosis_r2", "confidence_r2",
]
# Support the original paired table. Ignore previously derived flags and outcomes.
ALIASES = {
    "Case_ID": "patient_id", "Reader": "reader_id", "Group": "experience_group",
    "Reference": "reference", "AI": "ai_prediction", "HD": "diagnosis_r1",
    "FHD": "diagnosis_r2", "First_confidence": "confidence_r1",
    "Second_confidence": "confidence_r2",
}


def load_data(path: Path, classes=None) -> pd.DataFrame:
    """Require one complete row per patient and reader in a fully crossed design."""
    classes = CLASSES if classes is None else classes
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream)
        header = next(rows, [])
        for row in rows:
            if len(row) != len(header):
                raise ValueError(f"Unexpected field count near CSV line {rows.line_num}.")
    names = [ALIASES.get(c, c) for c in header]
    if len(set(names)) != len(names):
        raise ValueError("Duplicate or ambiguous input headers.")
    missing = set(COLUMNS) - set(names) - {"experience_group"}
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    # Read identifiers as strings so leading zeros and the literal ID 'NA' survive.
    data = pd.read_csv(path, encoding="utf-8-sig", dtype=str, keep_default_na=False,
                       index_col=False).rename(columns=ALIASES)
    if "experience_group" not in data:
        data["experience_group"] = "Unspecified"
    data = data[COLUMNS].copy()
    if data.empty:
        raise ValueError("The study table has no assessments.")
    for col in COLUMNS:
        data[col] = data[col].str.strip()
        if data[col].eq("").any() or data[col].isna().any():
            raise ValueError(f"Missing values in {col}. No imputation is performed.")

    if "experience_group" in names:
        mapping = {"senior": "Senior", "mid-level": "Middle-grade",
                   "middle-grade": "Middle-grade", "middle": "Middle-grade", "junior": "Junior"}
        data["experience_group"] = data.experience_group.str.lower().map(mapping)
        if data.experience_group.isna().any():
            raise ValueError("Use Senior, Middle-grade or Junior for experience_group.")

    for col in ["reference", "ai_prediction", "diagnosis_r1", "diagnosis_r2",
                "confidence_r1", "confidence_r2"]:
        is_rating = col.startswith("confidence")
        allowed = range(1, 6) if is_rating else classes.keys()
        if not is_rating:
            data[col] = data[col].str.lower().replace({v.lower(): str(k) for k, v in classes.items()})
        numeric = pd.to_numeric(data[col], errors="coerce")
        if not numeric.isin(allowed).all():
            raise ValueError(f"Invalid {col}. Allowed integer values: {list(allowed)}.")
        data[col] = numeric.astype(int)

    # Reader letters are local to a group. Senior A and Junior A are different people.
    if data.duplicated(["patient_id", *READER_KEY]).any():
        raise ValueError("Duplicate patient-group-reader records.")
    reader_count = data[READER_KEY].drop_duplicates().shape[0]
    patients = data.groupby("patient_id")
    for col in ["reference", "ai_prediction"]:
        if patients[col].nunique().gt(1).any():
            raise ValueError(f"Inconsistent {col} within a patient.")
    if patients.ngroups < 2:
        raise ValueError("At least two independent patients are required.")
    if not patients.size().eq(reader_count).all():
        raise ValueError("Incomplete reader-by-patient grid. Check the pairing.")

    for result, source in [("HD", "diagnosis_r1"), ("AI", "ai_prediction"),
                           ("FHD", "diagnosis_r2")]:
        data[result] = data[source].eq(data.reference).astype(int)
    # Both terms are integer correctness indicators, so the change is -1, 0 or +1.
    data["gain"] = data.FHD - data.HD
    ranked = rank_readers(data)
    ranked.attrs["classes"] = classes
    return ranked


def rank_readers(data: pd.DataFrame) -> pd.DataFrame:
    """Assign letters separately in each group, once on the complete cohort.

    The fully crossed design gives all readers equal denominators. Order by
    first-round correct count, descending. Break exact ties by the input
    reader ID in ascending lexical order. No second-round outcome enters.
    """
    ranks = data.groupby(READER_KEY, as_index=False)["HD"].sum()
    ranks = ranks.sort_values(["experience_group", "HD", "reader_id"],
                              ascending=[True, False, True])
    position = ranks.groupby("experience_group").cumcount()
    if position.max() >= len(ascii_uppercase):
        raise ValueError("The A-Z labeling scheme supports up to 26 readers per group.")
    ranks["letter"] = position.map(ascii_uppercase.__getitem__)
    ranked = data.merge(ranks[READER_KEY + ["letter"]], on=READER_KEY, validate="many_to_one")
    ranked["_order"] = ranked.experience_group.map({g: i for i, g in enumerate(GROUPS)})
    ranked = ranked.sort_values(["patient_id", "_order", "letter"])
    return ranked.drop(columns="_order").reset_index(drop=True)


def individual_readers(frame):
    """Use both key components when iterating over readers in display order."""
    yield from frame.groupby(["experience_group", "letter"], sort=False)


def groups(data: pd.DataFrame, pooled: bool = True):
    """Return assessment-weighted strata in manuscript order."""
    if pooled:
        yield "Overall", data
    for name in GROUPS:
        frame = data[data.experience_group.eq(name)]
        if len(frame):
            yield name, frame
