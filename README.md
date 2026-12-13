# MARS for Liquid Cosmetic Formulation Research

**Status: reproducible benchmark scaffold. Real-data model results are pending raw dataset retrieval and execution.**

This repository starts an evidence-based MARS (Multivariate Adaptive Regression Splines) investigation using the peer-reviewed shampoo formulation dataset of Chitre et al. (2024), Scientific Data 11, 728.

> Scope warning: this is a shampoo/rinse-off formulation benchmark, not an herbal-cosmetics dataset. It can test a MARS workflow on measured formulation data, but cannot validate botanical formulations or establish ingredient safety, compatibility, efficacy, or shelf stability.

## Research question
Can MARS learn nonlinear relationships between measured formulation composition and rheological response in this published dataset?

## Dataset
The paper reports 812 formulations, 18 ingredients, and 294 stable samples with turbidity/rheology measurements. Dataset collection: https://springernature.figshare.com/collections/Accelerating_Formulation_Design_via_Machine_Learning_Generating_a_High-throughput_Shampoo_Formulations_Dataset/7132624

Paper: https://doi.org/10.1038/s41597-024-03573-w
Full text: https://pmc.ncbi.nlm.nih.gov/articles/PMC11222379/

Rheology was measured at 25 C over shear rates from 1 to 1000 s^-1. Initial target: viscosity at exactly 100 s^-1, but only if the raw JSON explicitly supports extracting that observation. The code must inspect the schema before target selection.

## Reproduce
1. Use Python 3.10 or 3.11.
2. Install dependencies with pip install -r requirements.txt.
3. Run python src/run_analysis.py.
4. Inspect results/data_audit.json, results/flattened_dataset_audit.csv, and results/report.md.
5. If Figshare API access is unavailable, download the original JSON manually and save it as data/raw/formulations.json, then rerun.

## Validity safeguards
- Do not treat repeated shear-rate observations as independent formulations.
- Do not report rheology metrics for all 812 formulations if rheology exists only for stable samples.
- Keep held-out test data untouched until final evaluation.
- Do not describe shampoo benchmark performance as herbal-cosmetic performance.
- Do not claim MARS establishes causal effects or chemical mechanisms.

## Reference
Chitre, A., Querimit, R. C. M., Rihm, S. D., et al. (2024). Accelerating Formulation Design via Machine Learning: Generating a High-throughput Shampoo Formulations Dataset. Scientific Data, 11, 728. https://doi.org/10.1038/s41597-024-03573-w
