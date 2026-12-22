"""Reconstruct eligibility from diagnostic disagreement and second-round confidence."""

import pandas as pd

from .data import groups
from .inference import divide

PRIMARY = "second_round_confidence"


def rule_flags(data):
    # Use the round 1 diagnosis as a proxy for the initial round 2 diagnosis.
    return data.assign(
        disagreement=data.diagnosis_r1.ne(data.ai_prediction),
        low_confidence=data.confidence_r2.le(2),
    )


def rule_positive(frame):
    # Either HD–AI disagreement or a saved round 2 score of 1 or 2 qualifies.
    return frame.disagreement | frame.low_confidence


def analyze(data, bootstrap):
    cells, estimates, accuracy = [], [], []
    for group, x in groups(rule_flags(data)):
        low = x.low_confidence
        selected = rule_positive(x)
        # Each cell uses all assessments in the group as the denominator.
        for is_low in (True, False):
            for differs in (True, False):
                mask = low.eq(is_low) & x.disagreement.eq(differs)
                count = int(mask.sum())
                cells.append({"group": group, "low": is_low, "disagreement": differs,
                              "count": count, "assessments": len(x),
                              "percent": divide(count, len(x), 100)})

        measures = {
            "rule_positive": selected, "disagreement": x.disagreement,
            "low_confidence": low, "both": x.disagreement & low,
            "neither": ~selected, "low_only": low & ~x.disagreement,
            "disagreement_only": x.disagreement & ~low,
        }
        for metric, condition in measures.items():
            estimates.append({"group": group, "metric": metric,
                              **bootstrap.ratio(x, condition)})

        # AI is assessment-weighted here because membership is reader-specific.
        for status, mask in (("positive", selected), ("negative", ~selected)):
            subset = x[mask]
            for evaluator in ("HD", "AI", "FHD"):
                accuracy.append({"group": group, "subset": status, "evaluator": evaluator,
                                 **bootstrap.ratio(subset, subset[evaluator])})
    return {
        "four_cells": pd.DataFrame(cells),
        "eligibility_pct": pd.DataFrame(estimates),
        "subset_accuracy_pct": pd.DataFrame(accuracy),
    }
