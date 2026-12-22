"""Run one section or all sections from a paired reader-study CSV."""

import argparse
import hashlib
import json
import platform
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import xlsxwriter

from analysis import (physician_performance, sankey_patterns, confidence_change,
                      trigger_reconstruction, reliance)
from analysis.data import load_data, READER_KEY
from analysis.workbook import export_workbook
from analysis.inference import MAIN_SEED, RELIANCE_SEED, PatientBootstrap

ROOT = Path(__file__).resolve().parent

SECTIONS = {
    "1": ("01_physician_performance", physician_performance, MAIN_SEED),
    "2": ("02_sankey_patterns", sankey_patterns, MAIN_SEED),
    "3": ("03_confidence_change", confidence_change, MAIN_SEED),
    "4": ("04_trigger_reconstruction", trigger_reconstruction, MAIN_SEED),
    "5": ("05_reliance", reliance, RELIANCE_SEED),
}


def run(source, output, section="all", draws=20_000, class_names=None):
    if not source.is_file():
        raise FileNotFoundError(
            f"Missing input: {source}. Use the bundled paired table or pass --input."
        )
    classes = None
    if class_names is not None:
        names = [name.strip() for name in class_names]
        if len(names) != 3 or not all(names) or len({name.casefold() for name in names}) != 3:
            raise ValueError("Provide three distinct class names.")
        if any(name.casefold() in {"all", "0", "1", "2"} for name in names):
            raise ValueError("Class names cannot be 'all' or a class code.")
        classes = dict(enumerate(names))
    data = load_data(source, classes)
    if section != "all" and section not in SECTIONS:
        raise ValueError(f"Unknown section: {section}")
    if draws < 1:
        raise ValueError("The number of bootstrap draws must be positive.")
    if data.experience_group.eq("Unspecified").all():
        print("No experience_group supplied. Skipping experience-specific analyses.")
    provenance = {
        "input_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "patients": int(data.patient_id.nunique()), "readers": len(data[READER_KEY].drop_duplicates()),
        "assessments": len(data), "bootstrap_draws": draws, "interval": "percentile_95",
        "cluster": "patient_id", "readers_fixed": True, "python": platform.python_version(),
        "implementation": platform.python_implementation(), "xlsxwriter": xlsxwriter.__version__,
        "numpy": np.__version__, "pandas": pd.__version__, "scipy": scipy.__version__,
    }
    combined = {}
    bootstrap = None
    previous_seed = None
    for key, (name, module, seed) in SECTIONS.items():
        if section not in ("all", key):
            continue
        if bootstrap is None or seed != previous_seed:
            bootstrap = PatientBootstrap(data, draws, seed)
            previous_seed = seed
        tables = module.analyze(data, bootstrap)
        combined.update(tables)
        directory = output / name
        directory.mkdir(parents=True, exist_ok=True)
        for stem, table in tables.items():
            table.to_csv(directory / f"{stem}.csv", index=False, lineterminator="\n")
        meta = {**provenance, "section": name, "seed": seed,
                "rows": {k: len(v) for k, v in tables.items()}}
        (directory / "run.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
        print(f"{name}: wrote {len(tables)} tables to {directory}")


    if section == "all":
        path = output / "reader_study_results.xlsx"
        export_workbook(path, combined, provenance)
        print(f"Review workbook: {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data" / "paired.csv", help="Paired reader-study CSV")
    parser.add_argument("--output", type=Path, default=ROOT / "results")
    parser.add_argument("--section", choices=["all", *SECTIONS], default="all")
    parser.add_argument("--draws", type=int, default=20_000, help="Use 20000 for the study")
    parser.add_argument("--class-names", nargs=3, metavar="NAME", help="Display names for class codes 0, 1, and 2")
    args = parser.parse_args()
    print(f"Running with {platform.python_implementation()} {platform.python_version()}, {args.draws:,} bootstrap draws")
    try:
        run(args.input, args.output, args.section, args.draws, args.class_names)
    except (ValueError, FileNotFoundError, PermissionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
