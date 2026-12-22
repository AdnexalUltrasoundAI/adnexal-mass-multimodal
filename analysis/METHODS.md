# Statistical methods and output guide

## 1. Physician diagnostic performance

The unit of analysis is a physician–patient assessment observed twice.
Use HD, AI and FHD as correctness indicators for the first-round human
diagnosis, AI prediction and final human diagnosis, respectively. Correctness requires exact agreement with the reference
class. The individual contribution to the accuracy change is FHD − HD.

**Reader identifiers.** Each reader assessed all 436 patients. Within each
experience group, rank the three readers by the number of correct first-round
diagnoses in descending order. Use the group and letter together as the reader
identifier. The rank remains fixed across outcomes, rounds and bootstrap draws.
The rank does not define an additional inferential subgroup.

**Measures.** For each class, designate that class as positive and the other
two as negative. Sum counts within the requested stratum before taking ratios.
Pooling counts and averaging reader-specific predictive values can give
different results.

| Measure | Numerator | Denominator |
|---|---|---|
| Accuracy | Number of correct three-class labels | All assessments in the stratum |
| Sensitivity | TP | TP + FN |
| Specificity | TN | TN + FP |
| Positive predictive value | TP | TP + FP |
| F1 | 2 TP | 2 TP + FP + FN |
| Accuracy change in percentage points | 100 × sum(FHD − HD) | Paired assessments |

**Intervals and tests.** Use paired patient bootstrap intervals. For the group
test, sum FHD − HD across the readers of each patient. Jointly exchanging rounds
within a patient reverses this sum. The exact two-sided test compares the
absolute observed sum with the distribution under all patient sign assignments.
Under the null, blocks must be independently exchangeable across rounds or the
block differences sign-symmetric. This analysis does not isolate a causal AI
effect from reading order, recall or practice.

For each physician, use the exact two-sided McNemar test, conditioning on
the total number of corrections and new errors. With no discordant pairs the
P value is 1. Apply Holm adjustment across the three group tests and separately
across the individual readers. The supplementary pooled test is unadjusted.

**Tables.** `metrics_pct` includes the patient-level AI comparator, pooled,
group and individual-reader estimates. `confusion_counts` enumerates all nine
reference-by-prediction combinations, including zeros. `accuracy_change_pp`
contains the group and pooled tests. `reader_mcnemar_pp` contains individual
tests. The denominator for standalone AI is the patient count.

## 2. Diagnostic transitions and Sankey construction

Each path has three correctness bits ordered HD, AI, FHD. The AI node represents
a comparator. It cannot identify exposure to advice. Two incorrect labels
can denote different classes.

| Code | HD | AI | FHD | Outcome |
|---|---:|---:|---:|---|
| 111 | 1 | 1 | 1 | Remained correct |
| 110 | 1 | 1 | 0 | New error |
| 101 | 1 | 0 | 1 | Remained correct |
| 100 | 1 | 0 | 0 | New error |
| 011 | 0 | 1 | 1 | Corrected |
| 010 | 0 | 1 | 0 | Remained incorrect |
| 001 | 0 | 0 | 1 | Corrected |
| 000 | 0 | 0 | 0 | Remained incorrect |

**Path counts and edges.** Divide each path count by all assessments in the
stratum. Every path contributes its count once to HD → AI and once to AI → FHD.
Retain the path ID across both edges to preserve the entire ribbon. Summing
both edge layers counts every assessment twice.

**Events.** Write Nxyz for a path count. Corrections equal N011 + N001.
New errors equal N110 + N100. The difference divided by all assessments is
the net accuracy gain. Conditional rates use N110 / (N111 + N110) and
N001 / (N000 + N001). Corrections per new error use the two event counts.
Class summaries distinguish unique patients from assessments.

**Intervals and tests.** Calculate patient bootstrap intervals for the event
and conditional estimates. Use the Section 1 test for net accuracy change.
No additional tests are performed on individual paths. The net change and
both confidence limits must agree with Section 1.

**Tables.** `sankey_paths`, `sankey_links`, `changes`, `conditional_rates`
and `class_transitions`.

## 3. Confidence changes

Use the first-round score C1 and the final recorded second-round score C2.
The first AI display could precede confidence entry. Following a low rating,
AI could be displayed again and the physician could revise the saved rating.
The data do not show whether a particular score was actively reassessed.
C2 − C1 measures a cross-round difference in recorded scores. A zero value
does not establish that the reader did not edit the rating during round 2.

**Analysis sample.** Use all paired assessments. Calculate counts and
percentages for decreases, unchanged ratings and increases. All three use
the entire stratum as denominator.

**Within-group inference.** Let S be the sign of C2 − C1. The mean of S is
the increase proportion minus the decrease proportion. Sum S within patients
and enumerate patient-block sign reversals. In the outcome analysis hold
observed outcome membership fixed. This exploratory test assumes conditional
sign symmetry within the observed stratum. It does not swap patients between
the corrected and new-error strata.

**Mean changes.** Treat the five categories as equally spaced in the secondary
analysis. Report mean changes, patient bootstrap intervals and a one-parameter
patient-clustered Wald test against zero. Mean and directional tests address
distinct hypotheses.

**Between-group inference.** Form one vector per assessment for each endpoint.

| Endpoint | Coordinates | Global degrees of freedom for three groups |
|---|---|---:|
| Three-category distribution | Decrease and increase indicators | 4 |
| Increase minus decrease | S | 2 |
| Mean score change | C2 − C1 | 2 |

For each group, subtract the group mean from every assessment vector,
sum the centered vectors for each patient, then divide by the number of
group assessments. Patients without eligible assessments contribute zero.
For each contrast, subtract contributions for the same patient across groups.
Stack the resulting patient rows in U. With M patients, the covariance estimate
is M/(M − 1) times U transpose times U. The Wald statistic is the quadratic
form in the observed contrast with the inverse covariance. Use the chi-square
reference distribution. A singular covariance gives an unreported P value
and a status flag. The omnibus test uses K − 1 linearly independent contrasts
for K groups.

**Multiplicity.** Apply Holm separately to the three
group tests and the twelve group-by-outcome tests. Direction and mean changes
use separate families. Omnibus tests are unadjusted. For each endpoint, adjust the three pairwise comparisons together. Preserve planned family
size when a row is not estimable. Its own P value remains blank.

**Tables.** `by_outcome`, `by_pattern` and `by_reader` contain descriptive
results. `within_group_tests` and `between_group_wald` provide inference.
A group-by-outcome test combines two paths. It does not test one ribbon.

## 4. Exploratory reconstruction of selective assistance

In the second round an independent physician diagnosis differing from AI
prompted display. An initial confidence rating of 1 or 2 could prompt display
regardless of that disagreement. Physicians could then revise the diagnosis
and confidence. The paired table lacks the original second-round diagnosis,
the editable score history and actual display logs.

**Proxies.** D indicates a first-round label different from the AI label.
Compute D from the labels themselves, including disagreements where both
labels are incorrect. L2 indicates C2 ≤ 2. The second-round confidence rule classifies an assessment
as rule-positive when D or L2 is true.

The manuscript reconstruction assumes stability of unaided diagnosis between
rounds. For assessments on which physician and AI initially agreed, the saved
rating must preserve the initial low-confidence classification to recover the
trigger correctly. These assumptions cannot be verified from the paired table.
Rule-positive proportions describe proxy eligibility. Actual display frequency
and the number of displays per case are unknown.

**Intervals and tests.** Cross-tabulate low confidence and disagreement.
Low confidence alone contributes P(low and agreement) additional eligibility.
Compute HD, AI and FHD accuracy within each subset, with patient bootstrap
intervals. Each selected reader–patient pair contributes once, including
to the conditional AI denominator. In the rule-negative subset, equal HD
and AI accuracy follows by definition. Comparisons are descriptive.

**Tables.** `four_cells`, `eligibility_pct` and `subset_accuracy_pct`.

## 5. Reliance measures

Within the rule-positive subset defined in Section 4, calculate the following proportions using the
Section 2 path counts. Here N is the number of eligible assessments with both
ratings. The input validator requires complete ratings.

| Measure | Formula | Interpretation |
|---|---|---|
| RAIR | N011 / (N010 + N011) | Final correctness when HD was wrong and AI correct |
| RSR | N101 / (N100 + N101) | Retention of a correct diagnosis when AI was wrong |
| Confidence-aware AR | (N011 + N101 + N001 + N000 with C2 < C1 + N111 with C2 > C1) / N | Fraction satisfying the adapted confidence-aware criterion |

The five AR events are mutually exclusive. RAIR and RSR use assessments in
which HD and AI differ in correctness. AR uses all rule-positive assessments.
In this reconstruction, C2 contributes to both eligibility and AR scoring. Treat AR as exploratory. Neither cross-round transitions nor agreement
with AI can establish whether a clinician followed advice or exhibited bias.

**Intervals and tests.** Estimate pointwise patient bootstrap intervals for each
ratio. No tests against 0.5 or clinical thresholds are performed.

**Tables.** `reliance_proportions` and `ar_components`. Reliance estimates use
the 0–1 scale.

## Shared implementation

1. Sort patient IDs lexicographically as strings. Each bootstrap resample draws
   M patients with replacement from the full M-patient roster. Multinomial
   weights count resampled patients. Use identical patient weights across
   readers, rounds and subgroups within each section.
2. Sum numerator and denominator contributions for each patient. Multiply
   both by the same bootstrap weights. Recompute the ratio for every draw.
   Omit an undefined draw for that ratio only. `valid_draws` records the
   resulting number. Undefined estimates and limits are blank.
3. Use 20,000 draws and NumPy's linear 2.5th and 97.5th percentiles. Sections
   1–4 use seed 20261120. Section 5 uses 20261121. Intervals are pointwise.
   Preserve the original ordering of pseudonymous IDs to reproduce finite-draw
   endpoints exactly. Renaming IDs can change the order and hence the finite bootstrap sample.
4. Sign tests use exact integer-count convolution. For patient block sums d,
   exclude zeros and count all sign choices with absolute total at least as
   large as the observed absolute total. An all-zero nonempty sample has P = 1.
   These tests use no random draws.
5. The patient bootstrap and Wald covariance condition on the observed readers.
   Inference does not cover sampling variability across a wider reader population.

## Metric sources

- Schemmer et al. [Should I Follow AI-based Advice? Measuring Appropriate Reliance in Human-AI Decision-Making](https://arxiv.org/abs/2204.06916).
  The study operationalizes RAIR and RSR as cross-round correctness ratios.
- Cabitza et al. [Calibrating Reliance: Addressing Misuse and Disuse in AI-Based Second-Opinion Systems for Medical Diagnosis](https://ojs.aaai.org/index.php/AAAI/article/view/41457),
  Equation 1. This implementation uses a reconstructed eligibility denominator.
