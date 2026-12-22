"""Make a local, relabeled analysis table without exporting patient linkage keys."""

import argparse
from pathlib import Path

from analysis.data import COLUMNS, READER_KEY, load_data


def prepare(source, target, key_path=None):
    """Keep lexical patient order for reproducible finite bootstrap replicates."""
    destinations = [target] if key_path is None else [target, key_path]
    if len({p.resolve() for p in [source, *destinations]}) != len(destinations) + 1:
        raise ValueError("Choose distinct input, output and optional key paths.")
    data = load_data(source)
    if "Unspecified" in set(data.experience_group):
        raise ValueError("Supply experience_group for within-group labels.")
    ordered_ids = sorted(data.patient_id.unique())
    width = max(4, len(str(len(ordered_ids))))
    codes = {pid: f"P{i:0{width}d}" for i, pid in enumerate(ordered_ids, 1)}
    paired = data.assign(patient_id=data.patient_id.map(codes), reader_id=data.letter)
    paired["_order"] = paired.experience_group.map({"Senior": 0, "Middle-grade": 1, "Junior": 2})
    paired = paired.sort_values(["_order", "reader_id", "patient_id"])
    target.parent.mkdir(parents=True, exist_ok=True)
    paired[COLUMNS].to_csv(target, index=False, lineterminator="\n")
    if key_path is not None:
        # Keep this reader crosswalk private. Patient identifiers are never exported here.
        roster = data.groupby(READER_KEY + ["letter"], sort=False, as_index=False).agg(
            patients=("HD", "size"), correct_r1=("HD", "sum"), correct_r2=("FHD", "sum"))
        for phase in ("r1", "r2"):
            roster[f"accuracy_{phase}_pct"] = roster[f"correct_{phase}"] / roster.patients * 100
        key_path.parent.mkdir(parents=True, exist_ok=True)
        roster.to_csv(key_path, index=False, lineterminator="\n")
    print(f"Prepared {len(paired)} paired assessments in {target}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("data/paired.csv"))
    parser.add_argument("--reader-key", type=Path, help="Optional private reader crosswalk")
    args = parser.parse_args()
    prepare(args.input, args.output, args.reader_key)
