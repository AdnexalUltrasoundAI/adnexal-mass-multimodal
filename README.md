# Selective Physician–AI Collaboration for Adnexal Mass Classification

This repository accompanies a study of multimodal ultrasound-based classification of adnexal masses as benign, borderline, or malignant, and the evaluation of a selective AI second-opinion strategy.

The repository contains two components:

- **Reading interface demo:** an interactive demonstration of selective AI assistance using three ultrasound cases.
- **Paired reader study analysis:** code for reproducing the statistical analyses of diagnostic performance and physician–AI collaboration.

## 1. Selective AI second-opinion demo

The demo uses three adnexal mass cases from external test set 1, one per diagnostic class.

### How to use

1. Open the [reading interface](demo/index_local_patient_with_AI.html) in a browser. Keep the HTML file, `patient.json`, and `images/` together.
2. Review the B-mode and color Doppler (CDFI) images. Click an image to enlarge it and use **Previous** and **Next** to navigate between cases.
3. Select **Benign**, **Borderline**, or **Malignant**. The AI second opinion appears if your diagnosis differs from the AI prediction.
4. Rate your diagnostic confidence from **1 (Very low)** to **5 (Very high)**. Selecting **1** or **2** also triggers the AI second opinion. You can revise your diagnosis and confidence after reviewing the advice.

**Export Results** saves the current diagnosis and confidence rating for each assessed case. **Export Click Log** saves individual clicks, including whether and why the AI pop-up appeared.

### Demo cases

The reference diagnoses and AI predictions are listed below. To try the interface without prior knowledge of the answers, open it before reviewing this table.

<details>
<summary>View demo case details</summary>

| Case ID     | Age (years) | Menopausal status | CA125 | Ultrasound findings                                                     | Reference diagnosis and source                           | AI prediction       |
| ----------- | ----------: | ----------------- | ----: | ----------------------------------------------------------------------- | -------------------------------------------------------- | ------------------- |
| `02-1-0157` |          31 | Premenopausal     |  48.7 | Benign teratoma with a dough-ball sign                                  | Benign teratoma (expert ultrasound review)               | Benign (99.89%)     |
| `02-R-0613` |          33 | Premenopausal     |   6.1 | Unilocular cyst with a solid component ≥3 mm in height                  | Borderline serous papillary cystadenoma (histopathology) | Borderline (95.04%) |
| `02-R-0643` |          49 | Premenopausal     |   557 | Solid or predominantly solid mass (>80% solid) with an irregular margin | High-grade serous carcinoma (histopathology)             | Malignant (97.23%)  |

</details>

## 2. Paired reader study analysis

The included dataset comprises 436 patients, nine readers, and 3,924 paired assessments.

### Installation and execution

From the repository root, run:

```sh
cd analysis
python -m pip install -r requirements.txt
python run_analysis.py
```

The default input is [analysis/data/paired.csv](analysis/data/paired.csv). Each row contains one paired assessment, including coded patient and reader identifiers, reference and AI labels, both diagnoses, and both confidence ratings.

Class codes `0`, `1`, and `2` denote benign, borderline, and malignant, respectively.

### Analyses and outputs

The analysis covers five components:

1. Diagnostic performance
2. Diagnostic transitions
3. Confidence changes
4. Reconstructed eligibility for AI assistance
5. Reliance

The default analysis uses 20,000 patient-level bootstrap draws with fixed seeds. Results include an Excel workbook and full-precision CSV tables under `analysis/results/`.

See [METHODS.md](analysis/METHODS.md) for metric definitions, denominators, and statistical tests.

## Availability and intended use

The materials described in this repository cover the reading interface demonstration and statistical analysis. The demo is intended for research and demonstration purposes rather than clinical decision-making.
