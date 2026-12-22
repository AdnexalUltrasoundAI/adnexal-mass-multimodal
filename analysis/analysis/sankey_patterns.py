"""Encode HD, AI and FHD correctness as three-bit paths."""

import pandas as pd

from .data import CLASSES, groups
from .inference import divide

# The first and last bits define the outcome. The middle bit distinguishes
# concordance in correctness from actual agreement on a three-class label.
OUTCOME = {
    "111": "remained_correct", "110": "new_error",
    "101": "remained_correct", "100": "new_error",
    "011": "corrected", "010": "remained_incorrect",
    "001": "corrected", "000": "remained_incorrect",
}


def classify(data):
    """Keep leading zeros in memory. An explicit path ID also survives Excel."""
    frame = data.copy()
    # Each bit is 1 for a match to the reference class and 0 otherwise.
    frame["pattern"] = frame.HD.astype(str) + frame.AI.astype(str) + frame.FHD.astype(str)
    frame["outcome"] = frame.pattern.map(OUTCOME)
    return frame


def path_counts(frame, group):
    """Include all eight paths, even when a path has no observations."""
    counts = frame.pattern.value_counts()
    for path, outcome in OUTCOME.items():
        n = int(counts.get(path, 0))
        yield {
            "group": group, "path_id": "P" + path, "pattern": path, "outcome": outcome,
            "hd_correct": int(path[0]), "ai_correct": int(path[1]), "fhd_correct": int(path[2]),
            "count": n, "assessments": len(frame), "percent": divide(n, len(frame), 100),
        }


def analyze(data, bootstrap):
    classes = data.attrs.get("classes", CLASSES)
    frame = classify(data)
    paths, links, events, conditional, by_class = [], [], [], [], []
    for group, x in groups(frame):
        # Step 1. Each path contributes equal flow to both adjacent edges.
        # Keep the path ID when rendering, or distinct three-node paths can merge.
        for row in path_counts(x, group):
            paths.append(row)
            path = row["pattern"]
            nodes = [f"{stage}_{bit}" for stage, bit in zip(("HD", "AI", "FHD"), path)]
            for source, target in zip(nodes, nodes[1:]):
                links.append({"group": group, "path_id": row["path_id"], "source": source,
                              "target": target, "weight": row["count"]})

        # Step 2. The denominator for each bar is every assessment in the stratum.
        # Reuse the paired difference from Section 01. No additional testing.
        for metric, values, units in [
            ("corrections", x.gain.eq(1), "percent"),
            ("new_errors", x.gain.eq(-1), "percent"),
            ("net_change", x.gain, "percentage_points"),
        ]:
            events.append({"group": group, "metric": metric, "unit": units,
                           **bootstrap.ratio(x, values)})

        # Step 3. Conditional rates have different denominators from the bars.
        for metric, num, den, scale in [
            ("error_given_both_correct", x.pattern.eq("110"), x.pattern.isin(["110", "111"]), 100),
            ("correction_given_both_wrong", x.pattern.eq("001"), x.pattern.isin(["000", "001"]), 100),
            ("corrections_per_new_error", x.gain.eq(1), x.gain.eq(-1), 1),
        ]:
            conditional.append({"group": group, "metric": metric,
                                "unit": "percent" if scale == 100 else "ratio",
                                **bootstrap.ratio(x, num, den, scale)})

        # Step 4. Count distinct patients separately from physician assessments.
        for code, label in classes.items():
            y = x[x.reference.eq(code)]
            fixed = y[y.gain.eq(1)]
            errors = y[y.gain.eq(-1)]
            by_class.append({
                "group": group, "reference": label, "patients": y.patient_id.nunique(),
                "assessments": len(y), "correct_r1": int(y.HD.sum()), "correct_r2": int(y.FHD.sum()),
                "corrections": len(fixed), "patients_corrected": fixed.patient_id.nunique(),
                "new_errors": len(errors), "patients_with_new_errors": errors.patient_id.nunique(),
                "correction_pct_of_initial_errors": divide(len(fixed), y.HD.eq(0).sum(), 100),
                "new_error_pct_of_initial_correct": divide(len(errors), y.HD.sum(), 100),
                "sensitivity_change_pp": divide(len(fixed) - len(errors), len(y), 100),
            })
    return {
        "sankey_paths": pd.DataFrame(paths),
        "sankey_links": pd.DataFrame(links),
        "changes": pd.DataFrame(events),
        "conditional_rates": pd.DataFrame(conditional),
        "class_transitions": pd.DataFrame(by_class),
    }
