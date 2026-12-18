# Scientific AI for Herbal Cosmetics

**Research status:** Elastic Net, Generalized Additive Model (GAM), and custom MARS viscosity benchmarks completed on a published shampoo/rinse-off formulation dataset. Full reconstruction validation passed for the 294 processed rheology targets.

> **Dataset scope:** The current benchmark data are shampoo/rinse-off surfactant formulations, not herbal or botanical cosmetic formulations. Results are exploratory and must not be presented as validation of herbal formulations, ingredient safety, efficacy, compatibility, or shelf stability.

## Current benchmark

The target is `Viscosity_at_100_s-1`, derived from the original rheology curves by log-log interpolation at 100 s^-1.

| Model | Target mode | Test MAE | Test RMSE | Test R2 |
|---|---|---:|---:|---:|
| Elastic Net | Raw | 166.1770 | **268.5153** | **0.2394** |
| Elastic Net | Log | **113.3364** | 298.5416 | 0.0597 |
| GAM | Raw | 170.4918 | 281.8789 | 0.1618 |
| GAM | Log | 152.8103 | 401.6278 | -0.7017 |
| Median baseline | Raw | 135.1121 | 334.8070 | -0.1826 |

The log-target Elastic Net has the lowest test MAE. The raw-target Elastic Net has the lowest test RMSE and highest test R2 among the fitted models. MARS raw-target results improved test RMSE and R2 over the median baseline, but its test MAE was worse than that baseline; MARS log-target performance was poor. MARS mean training-only CV R2 was strongly negative in both target modes, indicating unstable generalization. All results remain exploratory.

## Data validation

- Original source JSON: 812 records.
- Processed rheology subset: 294 formulations with 18 ingredient predictors.
- Common train/test split: 235 / 59, 80/20, random state 42.
- Full target reconstruction: 294/294 processed targets reproduced from original rheology arrays within numerical tolerance; zero mismatches and zero missing/invalid curves.

## Research reports

- [Elastic Net and GAM benchmark report (Markdown)](reports/ELASTIC_NET_GAM_BENCHMARK.md)
- [MARS benchmark report, exact settings and results](results/mars/MARS_BENCHMARK.md)\n- [MARS training script](src/train_mars.py)\n- [Research status and evidence log](reports/RESEARCH_STATUS.md)

A PDF companion to the Markdown report is supplied with this research handoff.

## Software compatibility

The successful local modelling environment used Python 3.12.10, NumPy 2.5.5, SciPy 1.16.3, and pyGAM 0.12.0. pyGAM 0.12.0 requires SciPy `>=1.11.1,<1.17`; SciPy 1.16.3 is compatible with NumPy `>=1.25.2,<2.6.0` and Python 3.11-3.13. The previous sparse-matrix error (`csr_matrix` has no attribute `.A`) was associated with older pyGAM code and SciPy versions after the `.A` attribute removal.

See `requirements.txt` for the compatible dependency constraints. Exact scikit-learn, pandas, matplotlib, and joblib versions were not captured in the experiment log; commit a lockfile/environment export before claiming bit-for-bit reproducibility.

## Current limitations and next steps

1. Tune model hyperparameters using training-only cross-validation; do not tune against the 59-row holdout.
2. Investigate errors in the high-viscosity tail.
3. Investigate MARS's unstable cross-validation performance and tune its complexity only within training folds; keep the test set untouched.
4. Check target coverage and class balance before extending to turbidity or stability prediction.
5. Obtain and validate botanical/herbal cosmetic formulation data before extending claims to herbal products.

## Dataset reference

Chitre, A., Querimit, R. C. M., Rihm, S. D., et al. (2024). *Accelerating Formulation Design via Machine Learning: Generating a High-throughput Shampoo Formulations Dataset*. Scientific Data, 11, 728. https://doi.org/10.1038/s41597-024-03573-w
