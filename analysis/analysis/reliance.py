"""Compute RAIR, RSR and confidence-aware AR from correctness paths."""

import pandas as pd

from .sankey_patterns import classify
from .data import groups
from .trigger_reconstruction import rule_flags, rule_positive


def ar_components(x):
    """Five disjoint contributions to confidence-aware appropriate reliance."""
    return pd.DataFrame({
        "n011": x.pattern.eq("011"),
        "n101": x.pattern.eq("101"),
        "n001": x.pattern.eq("001"),
        # Persistent errors count here only when confidence decreases.
        "n000_down": x.pattern.eq("000") & x.confidence_r2.lt(x.confidence_r1),
        # Persistently correct assessments count here only when confidence increases.
        "n111_up": x.pattern.eq("111") & x.confidence_r2.gt(x.confidence_r1),
    }, index=x.index)


def analyze(data, bootstrap):
    estimates, components = [], []
    frame = rule_flags(classify(data))
    for group, x in groups(frame):
        y = x[rule_positive(x)]
        info = {"group": group, "selected": len(y)}
        parts = ar_components(y)
        components.append({**info, **parts.sum().to_dict()})
        # A None denominator means every selected assessment.
        for metric, num, den in [
            ("RAIR", y.pattern.eq("011"), y.pattern.isin(["010", "011"])),
            ("RSR", y.pattern.eq("101"), y.pattern.isin(["100", "101"])),
            ("AR", parts.any(axis=1), None),
        ]:
            # Recompute the conditional ratio in each patient bootstrap draw.
            estimates.append({**info, "metric": metric,
                              **bootstrap.ratio(y, num, den, scale=1)})
    return {
        "reliance_proportions": pd.DataFrame(estimates),
        "ar_components": pd.DataFrame(components),
    }
