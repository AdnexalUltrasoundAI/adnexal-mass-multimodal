"""Patient-cluster resampling and two-sided inference shared by the five sections."""

import math
from collections import Counter

import numpy as np
import pandas as pd
from scipy.stats import binomtest, chi2

MAIN_SEED = 20261120
RELIANCE_SEED = 20261121


def divide(num, den, scale=1.0):
    """An undefined ratio is missing, never a zero event rate."""
    return float(num) / den * scale if den else np.nan


class PatientBootstrap:
    """Give every reading of a sampled patient the same multiplicity.

    Sample the full patient roster even for conditional estimands. A patient
    with no eligible assessments contributes zero to both totals in that draw.
    """

    def __init__(self, data, draws, seed):
        self.patients = pd.Index(sorted(data.patient_id.unique()))
        n = len(self.patients)
        self.draws = draws
        rng = np.random.default_rng(seed)
        self.weights = rng.multinomial(n, np.full(n, 1 / n), size=draws).astype(float)

    def totals(self, frame, values):
        """One patient total per column, including zero totals outside a stratum."""
        table = pd.DataFrame(np.asarray(values, dtype=float), index=frame.patient_id)
        return table.groupby(level=0).sum().reindex(self.patients, fill_value=0).to_numpy()

    def ratio(self, frame, numerator, denominator=None, scale=100.0):
        """Compute a ratio of sums and its pointwise percentile interval.

        A signed numerator gives a paired difference. Its confidence limits
        come from the resampled differences, never from subtracting CI limits.
        """
        if denominator is None:
            denominator = np.ones(len(frame))
        blocks = self.totals(frame, np.column_stack([numerator, denominator]))
        num, den = blocks.sum(axis=0)
        if den == 0:
            return dict(numerator=num, denominator=den, estimate=np.nan,
                        ci_low=np.nan, ci_high=np.nan, valid_draws=0)
        boot_num, boot_den = (self.weights @ blocks).T
        valid = boot_den > 0
        ratios = boot_num[valid] / boot_den[valid] * scale
        limits = np.quantile(ratios, [0.025, 0.975], method="linear") if valid.any() else (np.nan, np.nan)
        return dict(numerator=num, denominator=den, estimate=num / den * scale,
                    ci_low=limits[0], ci_high=limits[1], valid_draws=int(valid.sum()))


def exact_sign_flip(frame, changes):
    """Exact two-sided patient-block permutation test.

    Under the null, each patient block may have its sign reversed independently.
    Sum the paired contrasts within each patient first. The polynomial for k
    patients of magnitude w is (1 + x**w)**k. Its coefficients count all signs
    without enumerating 2**n assignments. Zero blocks cancel from both tails.
    """
    if frame.empty:
        return {"nonzero_patients": 0, "p_raw": np.nan}
    values = np.asarray(changes)
    if not np.isfinite(values).all() or not np.equal(values, np.floor(values)).all():
        raise ValueError("Exact sign flipping requires finite integer contrasts.")
    blocks = pd.Series(values.astype(int), index=frame.patient_id).groupby(level=0).sum()
    counts = Counter(abs(int(v)) for v in blocks if v)
    total = sum(w * k for w, k in counts.items())
    observed = abs(int(blocks.sum()))
    polynomial = np.array([1], dtype=object)  # Arbitrary-precision integer counts.
    for weight, k in counts.items():
        factor = np.zeros(weight * k + 1, dtype=object)
        factor[::weight] = [math.comb(k, j) for j in range(k + 1)]
        polynomial = np.convolve(polynomial, factor)
    extreme = sum(count for j, count in enumerate(polynomial)
                  if abs(2 * j - total) >= observed)
    n = sum(counts.values())
    return {"nonzero_patients": n, "p_raw": extreme / (2 ** n)}


def exact_mcnemar(gain):
    """For one reader, condition on discordant correctness pairs only."""
    corrections = int((gain == 1).sum())
    discordant = corrections + int((gain == -1).sum())
    if not discordant:
        return 1.0
    return binomtest(corrections, discordant, p=0.5, alternative="two-sided").pvalue


def holm(rows, raw="p_raw", adjusted="p_holm"):
    """Adjust a single prespecified family in place, keeping untestable rows blank."""
    previous = 0.0
    for rank, row in enumerate(sorted(rows, key=lambda x: x[raw] if np.isfinite(x[raw]) else 1.0)):
        p = row[raw]
        if np.isfinite(p):
            previous = max(previous, min(1.0, p * (len(rows) - rank)))
            row[adjusted] = previous
        else:
            row[adjusted] = np.nan


def clustered_mean(bootstrap, frame, columns):
    """Estimate means and their aligned patient contributions for Wald tests."""
    if frame.empty:
        return np.full(len(columns), np.nan), np.full((len(bootstrap.patients), len(columns)), np.nan)
    values = frame[columns].to_numpy(dtype=float)
    means = values.mean(axis=0)
    influence = bootstrap.totals(frame, values - means) / len(frame)
    return means, influence


def wald(contrast, influence):
    """Test a vector contrast using independent patients and fixed readers."""
    n, df = influence.shape
    covariance = influence.T @ influence * n / (n - 1)
    if not np.isfinite(covariance).all() or np.linalg.matrix_rank(covariance) < df:
        return {"wald": np.nan, "df": df, "p_raw": np.nan, "status": "not_estimable"}
    statistic = float(contrast @ np.linalg.solve(covariance, contrast))
    return {"wald": statistic, "df": df, "p_raw": chi2.sf(statistic, df), "status": "ok"}
