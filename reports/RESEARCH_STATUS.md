# Research status and evidence log

## Current status

The real-data viscosity benchmarks for Elastic Net, GAM, and custom MARS are complete. Elastic Net/GAM were run in the local research environment; MARS was executed on a GitHub Actions hosted runner and its outputs were committed to the repository. Four configurations were run: Elastic Net raw target, Elastic Net log target, GAM raw target, and GAM log target. The experiment used 294 measured rheology formulations, 18 ingredient predictors, an 80/20 train-test split (235/59, random_state=42), and five-fold cross-validation on training data only.

The full processed-target validation is complete: all 294 viscosity-at-100-s^-1 targets were reconstructed from the original JSON rheology curves using log-log interpolation at 100 s^-1 within the validation tolerance. There were zero mismatches and zero missing/invalid curves.

## Verified dataset facts

- Original JSON: 812 formulation records.
- Processed rheology dataset: 294 formulations and 18 ingredient features.
- The 294 measured rheology records are a selected subset; do not claim the rheology target is available for all 812 records.
- The current benchmark is based on shampoo/rinse-off surfactant formulations, not botanical/herbal cosmetic formulations.
- Rheology target: `Viscosity_at_100_s-1`.

## Elastic Net and GAM test results

| Model | Target mode | Test MAE | Test RMSE | Test R2 |
|---|---|---:|---:|---:|
| Elastic Net | Raw | 166.1770 | 268.5153 | 0.2394 |
| Elastic Net | Log | 113.3364 | 298.5416 | 0.0597 |
| GAM | Raw | 170.4918 | 281.8789 | 0.1618 |
| GAM | Log | 152.8103 | 401.6278 | -0.7017 |
| Median baseline | Raw | 135.1121 | 334.8070 | -0.1826 |

Training-only CV mean R2 values were -0.2659 (Elastic Net raw), -0.0455 (Elastic Net log), -0.5806 (GAM raw), and -0.1505 (GAM log). All are negative, indicating that generalization is not yet reliable. Log Elastic Net produced the best test and CV MAE; raw Elastic Net produced the best test RMSE and R2 among fitted models. These are different optimization priorities, not one universally best model. MARS raw achieved test MAE 144.9516, RMSE 278.8930, and R2 0.1794; MARS log achieved MAE 173.7185, RMSE 403.2254, and R2 -0.7153. MARS training-only CV mean R2 was -4.1819 (raw) and -3.9172 (log), with large fold variation. The raw MARS model improved RMSE/R2 over the median baseline but had worse MAE; log MARS was weaker than the baseline on all three test metrics.

## Model configurations

- Elastic Net: StandardScaler + scikit-learn ElasticNet; alpha=0.1, l1_ratio=0.5, max_iter=20000.
- GAM: pyGAM LinearGAM with 18 additive spline terms; n_splines=5 per term, max_iter=1000. No explicit pairwise interaction terms were included.
- Raw and log target modes were tested. Log predictions were exponentiated to return to the original viscosity scale.
- Negative predictions were clipped to zero for primary metric calculation; unconstrained predictions were preserved separately.
- A median baseline used the training median (9.5642).
- Hyperparameters were preliminary fixed values, not tuned.

## Software compatibility

The successful local run used Python 3.12.10, NumPy 2.5.5, SciPy 1.16.3, and pyGAM 0.12.0. pyGAM 0.12.0 declares SciPy `>=1.11.1,<1.17`; SciPy 1.16.3 supports Python 3.11-3.13 and NumPy `>=1.25.2,<2.6.0`.

An earlier environment raised `AttributeError: 'csr_matrix' object has no attribute 'A'`. SciPy 1.14 removed sparse `.A` and `.H`; the older pyGAM path was incompatible. Aligning pyGAM and SciPy versions resolved the issue, and all four model experiments completed. Exact scikit-learn, pandas, matplotlib, and joblib patch versions were not captured in the transcript and should be recorded in a lockfile/environment export.

## Evidence and reports

- `reports/ELASTIC_NET_GAM_BENCHMARK.md`\n- `results/mars/MARS_BENCHMARK.md`\n- `results/mars/mars_environment_and_protocol.json`\n- `src/train_mars.py` and `.github/workflows/mars-benchmark.yml`

The Markdown report includes model expectations, observed test and CV results, target validation, compatibility notes, and limitations. A PDF companion is supplied with this research handoff.

## Next steps

1. Capture exact dependencies in a lockfile/environment export.
2. Tune Elastic Net and GAM with training-only cross-validation.
3. Investigate the high-viscosity tail without deleting valid records solely to improve metrics.
4. Investigate MARS's unstable cross-validation performance and tune its complexity only within training folds; do not tune against the 59-row holdout.
5. Inspect target availability before modelling turbidity or stability.
6. Validate on actual botanical/herbal formulations before claiming herbal-cosmetics performance.

## Limitations

- Shampoo/rinse-off benchmark results cannot be generalized to herbal cosmetics without botanical data and experimental validation.
- Predictive association is not causal evidence.
- Short-term stability labels do not demonstrate long-term shelf life, safety, or efficacy.
- Rheology is available for a selected stable subset, not necessarily the entire original dataset.

## Citation

Chitre, A., Querimit, R. C. M., Rihm, S. D., et al. (2024). *Accelerating Formulation Design via Machine Learning: Generating a High-throughput Shampoo Formulations Dataset*. Scientific Data, 11, 728. https://doi.org/10.1038/s41597-024-03573-w
