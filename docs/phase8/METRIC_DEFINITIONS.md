# Phase 8: Metric Definitions & Mathematical Formulation

## 1. Regression Detection Metrics (Binary Classification)

Regression detection is formulated as a binary classification problem:
- **Positive Class (\( y = 1 \))**: Actual Authorization Regression (`REG_direct`, `REG_moved`, `REG_bulk`, `REG_archived`).
- **Negative Class (\( y = 0 \))**: Non-regression / Safe (`INTENDED`, `NOCHANGE`, `UNCERTAIN`).

### 1.1 Confusion Matrix Elements
- **True Positives (\( TP \))**: Regressions correctly identified as regressions.
- **False Positives (\( FP \))**: Non-regressions (including intended evolutions) incorrectly flagged as regressions.
- **True Negatives (\( TN \))**: Non-regressions correctly classified as safe.
- **False Negatives (\( FN \))**: Regressions missed by the detection system.

### 1.2 Rate Definitions
\[
\text{Precision} = \begin{cases} \frac{TP}{TP + FP} & \text{if } TP + FP > 0 \\ 0.0 & \text{otherwise} \end{cases}
\]

\[
\text{Recall} = \begin{cases} \frac{TP}{TP + FN} & \text{if } TP + FN > 0 \\ 0.0 & \text{otherwise} \end{cases}
\]

\[
\text{Specificity} = \begin{cases} \frac{TN}{TN + FP} & \text{if } TN + FP > 0 \\ 0.0 & \text{otherwise} \end{cases}
\]

\[
\text{False Positive Rate (FPR)} = \begin{cases} \frac{FP}{FP + TN} & \text{if } FP + TN > 0 \\ 0.0 & \text{otherwise} \end{cases}
\]

\[
\text{F1-Score} = \begin{cases} \frac{2 \times \text{Precision} \times \text{Recall}}{\text{Precision} + \text{Recall}} & \text{if } \text{Precision} + \text{Recall} > 0 \\ 0.0 & \text{otherwise} \end{cases}
\]

\[
\text{Accuracy} = \frac{TP + TN}{TP + FP + TN + FN}
\]

\[
\text{Balanced Accuracy} = \frac{\text{Recall} + \text{Specificity}}{2}
\]

*Note on Zero Denominators*: To avoid numerical divergence or hidden NaN propagation, all division operations with a denominator of zero explicitly evaluate to `0.0`.

---

## 2. Route Mapping Accuracy

Measures whether the evaluation method correctly identifies the target route corresponding to the pre-release operation under test.

Evaluated strictly on ground-truth regression cases:
\[
\text{Mapping Accuracy} = \frac{\sum_{i \in \text{Regressions}} \mathbb{I}(\text{Norm}(\hat{r}_i) = \text{Norm}(r_i^*))}{|\text{Regressions}|}
\]
where:
- \( \text{Norm}(r) \) normalizes parameter syntax (e.g. `/{user_id}` and `/{id}` both normalize to `/{id}`).
- Abstentions or unmapped routes (`None`, `NO_EQUIVALENT_ROUTE`) are treated as incorrect mappings and never counted as successes.

---

## 3. Policy Evolution Triage Metrics (4-Class Classification)

The triage engine evaluates observed relaxations into four mutually exclusive ground-truth classes:
1. `ACCIDENTAL_REGRESSION`
2. `INTENDED_CHANGE`
3. `UNCERTAIN`
4. `NO_RELAXATION`

### Treatment of Abstentions
Outcomes marked as `INSUFFICIENT` represent explicit abstentions due to ambiguous or missing evidence. In accordance with benchmark standards, abstentions are placed in a dedicated `ABSTAIN` column in the confusion matrix and are never counted as correct classifications.

### 4-Class Overall Accuracy & Macro F1
\[
\text{Accuracy}_{\text{4-class}} = \frac{\sum_{c \in \text{Classes}} TP_c}{N}
\]

\[
\text{Macro-F1} = \frac{1}{|\text{Classes}|} \sum_{c \in \text{Classes}} F1_c
\]

---

## 4. Safety Metric: False Positive Rate on INTENDED Changes

This is the primary safety metric of the AuthLineage research agenda. It evaluates whether a security testing tool creates false alarms and developer fatigue on legitimate, documented feature evolutions:

\[
\text{FPR}_{\text{INTENDED}} = \frac{|\{c \in \text{Cases} \mid \text{Category}(c) = \text{INTENDED} \wedge \hat{y}_c = 1\}|}{|\{c \in \text{Cases} \mid \text{Category}(c) = \text{INTENDED}\}|}
\]

- **Ideal Value**: `0.0%` (Zero false alarms on legitimate policy changes).
- **Baseline Behavior**: Naive replaying tools achieve `100.0%` false alarm rates because they cannot distinguish between intentional relaxation and an accidental regression.

