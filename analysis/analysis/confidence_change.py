"""Summarize paired confidence changes and apply patient-clustered tests."""

from itertools import combinations

import numpy as np
import pandas as pd

from .data import groups, individual_readers
from .inference import clustered_mean, divide, exact_sign_flip, holm, wald
from .sankey_patterns import OUTCOME, classify

OUTCOMES = ("corrected", "new_error", "remained_correct", "remained_incorrect")


def add_changes(frame):
    # The sign gives direction. The difference gives the number of rating steps.
    delta = frame.confidence_r2 - frame.confidence_r1
    return frame.assign(delta=delta, direction=np.sign(delta),
                        up=delta.gt(0).astype(int), down=delta.lt(0).astype(int))


def summarize(x):
    """Retain unchanged scores in every percentage denominator."""
    row = {"assessments": len(x), "patients": x.patient_id.nunique()}
    for value, name in [(-1, "decreased"), (0, "unchanged"), (1, "increased")]:
        n = int(x.direction.eq(value).sum())
        row[name] = n
        row[name + "_pct"] = divide(n, len(x), 100)
    row["increased_minus_decreased_pp"] = row["increased_pct"] - row["decreased_pct"]
    row["mean_delta"] = x.delta.mean()
    return row


def within_test(x, bootstrap):
    """Direction and score magnitude address separate null hypotheses."""
    # Reverse all direction signs for one patient together. Within an outcome
    # stratum, condition on observed membership and assume sign symmetry there.
    signs = exact_sign_flip(x, x.direction)
    means, influence = clustered_mean(bootstrap, x, ["delta"])
    test = wald(means, influence)
    ci = bootstrap.ratio(x, x.delta, scale=1)
    return {
        **summarize(x),
        "nonzero_patients": signs["nonzero_patients"], "p_direction": signs["p_raw"],
        "mean_ci_low": ci["ci_low"], "mean_ci_high": ci["ci_high"],
        "mean_valid_draws": ci["valid_draws"], "p_mean": test["p_raw"],
        "mean_test_status": test["status"],
    }


def between_tests(strata, bootstrap):
    """Compare groups while retaining covariance induced by shared patients."""
    if len(strata) < 2:
        return []
    output = []
    for metric, columns in [
        ("three_categories", ["down", "up"]),  # The third proportion is redundant.
        ("increase_minus_decrease", ["direction"]),
        ("mean_delta", ["delta"]),
    ]:
        stats = {g: clustered_mean(bootstrap, x, columns) for g, x in strata}
        names = list(stats)

        def compare(pairs):
            estimates, scores = [], []
            for left, right in pairs:
                mu_left, psi_left = stats[left]
                mu_right, psi_right = stats[right]
                estimates.append(mu_left - mu_right)
                scores.append(psi_left - psi_right)
            return wald(np.concatenate(estimates), np.column_stack(scores))

        # K - 1 independent contrasts for the global null of equal means.
        global_pairs = [(names[0], other) for other in names[1:]]
        info = {"metric": metric}
        output.append({**info, "comparison": "omnibus", **compare(global_pairs), "p_holm": None})
        pairs = [{**info, "comparison": f"{a} vs {b}", **compare([(a, b)])}
                 for a, b in combinations(names, 2)]
        holm(pairs)
        output.extend(pairs)
    return output


def analyze(data, bootstrap):
    frame = add_changes(classify(data))
    summaries, patterns, readers, within, between = [], [], [], [], []
    strata = list(groups(frame, pooled=False))
    for group, x in [("Overall", frame), *strata]:
        scope = {"group": group}
        for outcome in ("all", *OUTCOMES):
            y = x if outcome == "all" else x[x.outcome.eq(outcome)]
            summaries.append({**scope, "outcome": outcome, **summarize(y)})
        for path, outcome in OUTCOME.items():
            y = x[x.pattern.eq(path)]
            patterns.append({**scope, "path_id": "P" + path, "pattern": path,
                             "outcome": outcome, **summarize(y)})

    for (group, letter), reader in individual_readers(frame):
        readers.append({"group": group, "reader": letter, **summarize(reader)})

    # In a pooled-only file there is one series of within-sample tests.
    # With three groups, there is a family of 3 and a family of 12.
    for family, outcomes in [("groups", ["all"]), ("group_by_outcome", OUTCOMES)]:
        tests = []
        for group, x in strata or [("Overall", frame)]:
            for outcome in outcomes:
                y = x if outcome == "all" else x[x.outcome.eq(outcome)]
                tests.append({"family": family, "group": group,
                              "outcome": outcome, **within_test(y, bootstrap)})
        holm(tests, "p_direction", "p_direction_holm")
        holm(tests, "p_mean", "p_mean_holm")
        within.extend(tests)
    between.extend(between_tests(strata, bootstrap))

    return {
        "by_outcome": pd.DataFrame(summaries),
        "by_pattern": pd.DataFrame(patterns),
        "by_reader": pd.DataFrame(readers),
        "within_group_tests": pd.DataFrame(within),
        "between_group_wald": pd.DataFrame(between, columns=[
            "metric", "comparison", "wald", "df", "p_raw", "status", "p_holm"]),
    }
