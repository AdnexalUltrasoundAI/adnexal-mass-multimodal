"""Compute diagnostic metrics and test paired accuracy changes."""

import pandas as pd

from .data import CLASSES, groups, individual_readers
from .inference import exact_mcnemar, exact_sign_flip, holm


def performance(frame, prediction, bootstrap, scope):
    """Compute accuracy and one-vs-rest metrics from the same confusion counts."""
    classes = frame.attrs.get("classes", CLASSES)
    # Reference class and predicted class for the AI or reader round being evaluated.
    truth = frame.reference
    predicted = frame[prediction]
    rows = [{**scope, "class": "all", "metric": "accuracy",
             **bootstrap.ratio(frame, predicted == truth)}]
    matrix = []
    # Treat one class code at a time as positive and pool the other two.
    for code, label in classes.items():
        # Identify reference positives and predicted positives for the current class.
        positive = truth == code
        called = predicted == code
        # A true positive matches both masks. A true negative matches neither.
        tp = positive & called
        tn = ~positive & ~called
        # F1 = 2 TP / (2 TP + FP + FN). Cast before adding Boolean masks.
        # Sensitivity uses reference positives, specificity uses reference negatives,
        # and PPV uses predicted positives as the denominator.
        measures = [
            ("sensitivity", tp, positive),
            ("specificity", tn, ~positive),
            ("ppv", tp, called),
            ("f1", 2 * tp.astype(int), positive.astype(int) + called.astype(int)),
        ]
        for metric, numerator, denominator in measures:
            rows.append({**scope, "class": label, "metric": metric,
                         **bootstrap.ratio(frame, numerator, denominator)})
        for j, predicted_label in classes.items():
            matrix.append({**scope, "reference": label, "predicted": predicted_label,
                           "count": int((positive & predicted.eq(j)).sum())})
    return rows, matrix


def paired_change(frame, bootstrap):
    """Positive values indicate a net gain in correct diagnoses, in percentage points."""
    return {
        "assessments": len(frame),
        "correct_r1": int(frame.HD.sum()),
        "correct_r2": int(frame.FHD.sum()),
        "accuracy_r1_pct": 100 * frame.HD.mean(),
        "accuracy_r2_pct": 100 * frame.FHD.mean(),
        "corrections": int(frame.gain.eq(1).sum()),
        "new_errors": int(frame.gain.eq(-1).sum()),
        **bootstrap.ratio(frame, frame.gain),
    }


def analyze(data, bootstrap):
    # Keep one AI prediction per patient, since the input repeats it for each reader.
    ai = data.drop_duplicates("patient_id")
    metrics, matrix = performance(ai, "ai_prediction", bootstrap,
                                  {"group": "AI", "reader": "", "round": "AI"})

    # Step 2. Repeat each estimate with all paired readings of each sampled patient.
    group_tests, reader_tests = [], []
    scopes = [(g, "", x) for g, x in groups(data)]
    for (group, letter), x in individual_readers(data):
        scopes.append((group, letter, x))

    for group, reader, x in scopes:
        scope = {"group": group, "reader": reader}
        for phase, column in [("HD", "diagnosis_r1"), ("FHD", "diagnosis_r2")]:
            rows, counts = performance(x, column, bootstrap, {**scope, "round": phase})
            metrics.extend(rows)
            matrix.extend(counts)

        # Step 3. Exchange both rounds jointly for all readers of one patient.
        change = {**scope, **paired_change(x, bootstrap)}
        if reader:
            reader_tests.append({**change, "p_raw": exact_mcnemar(x.gain)})
        elif group == "Overall":
            pooled = {**change, **exact_sign_flip(x, x.gain), "p_holm": None}
        else:
            group_tests.append({**change, **exact_sign_flip(x, x.gain)})

    # Step 4. The pooled test is separate. Groups and individual readers are
    # two distinct families. Report both raw and adjusted individual P values.
    holm(group_tests)
    holm(reader_tests)
    return {
        "metrics_pct": pd.DataFrame(metrics),
        "confusion_counts": pd.DataFrame(matrix),
        "accuracy_change_pp": pd.DataFrame([pooled, *group_tests]),
        "reader_mcnemar_pp": pd.DataFrame(reader_tests),
    }
