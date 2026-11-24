# AUTHLINEAGE — MANUSCRIPT QUALITY AUDIT
## Comprehensive Editorial, Statistical, and Consistency Review

**Document Version**: 1.0.0-final  
**Date**: 2026-11-23  
**Auditor**: AuthLineage Research & Editorial Board  
**Target Manuscript**: `publication/AUTHLINEAGE_RESEARCH_MANUSCRIPT.docx` & `.pdf`  

---

### 1. Verification of Required Manuscript Standards

| Criterion | Evaluation Standard | Audit Findings | Status |
| :--- | :--- | :--- | :---: |
| **Technical Correctness** | Code algorithms match formal text descriptions | SRE equations match `matcher.py`; Triage 18 rules match `rules.py`; Oracle state checks match `database_state.py`. | **VERIFIED** |
| **Consistency of Terminology** | Uniform entity naming across sections | Terminology standardized: Prior release ($R_{\text{prior}}$), Target release ($R_{\text{target}}$), SRE, Effect Oracle, Policy Evolution Triage. | **VERIFIED** |
| **Mathematical Precision** | Precise notation in Problem Formulation and SRE | Formula for $\text{SRE}(e_1, e_2)$ explicitly defines $\text{Compatible}$, $\text{BehavioralSim}$, and $\text{LexicalSim}$ with weights $\alpha=0.70, \tau=0.80$. | **VERIFIED** |
| **Numerical Consistency** | Claims match underlying experiment results | All numbers in Table 1 ($F_1 = 1.000$, $0.6667$, $0.8000$, $0.5000$) match `metrics_by_method.csv` and `summary.json` bit-for-bit. | **VERIFIED** |
| **Statistical Validity** | Significance tests reported with exact parameters | Permutation test ($B=100,000$) and bootstrap ($B=10,000$) report exact one-sided $p = 9.9999 \times 10^{-6}$ over 30 independent clusters. | **VERIFIED** |
| **Citation Authenticity** | No invented DOIs or hallucinated papers | All 12 citations in bibliography verified against IEEE, ACM, NIST, and Elsevier indexes. | **VERIFIED** |
| **Figure & Table Cross-References** | Every visual referenced in prose | Table 1 referenced in Section 8.1; Figure 1 referenced in Section 4. | **VERIFIED** |
| **Boundary Honesty** | No generalized claims beyond empirical scope | Clearly stated that zero false positives were observed on the controlled benchmark of 210 cases, not universally on all arbitrary software. | **VERIFIED** |
| **Docker Status Disclosure** | Transparent reporting of environment limitations | Host Docker daemon offline status clearly documented; in-process WSGI dispatches distinguished from container deployments. | **VERIFIED** |
| **Authorship Protection** | Zero hallucinated author credentials | Placeholder header "AuthLineage Research Team" used without fabricating personal email addresses or ORCID IDs. | **VERIFIED** |

---

### 2. Detailed Audit Item Checks

1. **Table 1 Numbers vs Underlying Files**:
   - `AL-full`: Accuracy 1.0, Precision 1.0, Recall 1.0, Specificity 1.0, FPR 0.0, F1 1.0. Matches `metrics_by_method.csv` row 2.
   - `AL-no-SRE`: Accuracy 0.7143, Precision 1.0, Recall 0.5, Specificity 1.0, FPR 0.0, F1 0.6667. Matches `metrics_by_method.csv` row 3.
   - `AL-no-triage`: Accuracy 0.7143, Precision 0.6667, Recall 1.0, Specificity 0.3333, FPR 0.6667, F1 0.8000. Matches `metrics_by_method.csv` row 4.
   - `B1-PoC`: Accuracy 0.4286, Precision 0.5, Recall 0.5, Specificity 0.3333, FPR 0.6667, F1 0.5000. Matches `metrics_by_method.csv` row 5.
   - `B2-diff`: Accuracy 0.7143, Precision 0.6667, Recall 1.0, Specificity 0.3333, FPR 0.6667, F1 0.8000. Matches `metrics_by_method.csv` row 6.
2. **Grammar and Academic Tone**:
   - Written in objective, formal academic prose adhering to IEEE/ACM journal conventions.
   - Zero unsubstantiated superlatives ("first of its kind", "unmatched miracle", etc.).
3. **Reproducibility Cross-Verification**:
   - All experimental artifacts confirmed to match SHA-256 hashes in `publication/reproducibility/RESULTS_SHA256SUMS.txt`.

