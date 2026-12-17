# Elastic Net and Generalized Additive Model Benchmark

**Project:** Scientific AI for Herbal Cosmetics  
**Report date:** 17 December 2026  
**Experiment status:** Baseline benchmark completed; data-target validation passed  
**Scope:** Viscosity prediction at a shear rate of 100 s^-1

> **Scope statement:** The dataset used in this benchmark is a published liquid shampoo/rinse-off formulation dataset. It is not a botanical or herbal-cosmetics dataset. These results demonstrate a modelling workflow on surfactant formulation data; they do not validate herbal formulations, botanical ingredient safety, efficacy, compatibility, or shelf life.

## 1. Executive summary

Two regression methods were evaluated in four configurations: Elastic Net on the raw viscosity target, Elastic Net on log-transformed viscosity, a Generalized Additive Model (GAM) on the raw target, and GAM on the log-transformed target. All four runs completed. A common 80/20 train-test split and five-fold cross-validation on the training subset were used.

The **log-target Elastic Net** produced the lowest held-out mean absolute error (MAE = 113.3364) and the lowest cross-validation mean MAE (114.2474). The **raw-target Elastic Net** produced the best held-out RMSE (268.5153) and R2 (0.2394) among the four model configurations. Neither result supports claiming that a reliable general-purpose viscosity predictor has been achieved: all four mean cross-validation R2 values were negative, and the high-viscosity tail remains difficult to predict.

The model-comparison file and saved test predictions were independently reconciled after identifying a post-processing mismatch. The final pipeline evaluates the non-negative predictions that it writes to the primary prediction columns and preserves unconstrained predictions in separate columns.

A separate data audit reconstructed the viscosity-at-100-s^-1 target from the original rheology curves for all 294 processed formulations. All 294 reconstructed targets matched the processed targets within the validation tolerance (relative tolerance 1e-9; absolute tolerance 1e-8).

## 2. Dataset and target

| Item | Value |
|---|---:|
| Original JSON records | 812 |
| Formulations with processed rheology target | 294 |
| Model rows | 294 |
| Ingredient predictors | 18 |
| Training rows | 235 |
| Held-out test rows | 59 |
| Test fraction | 0.20 |
| Random state | 42 |
| Cross-validation | 5-fold shuffled KFold on training data |
| Target | `Viscosity_at_100_s-1` |

The 294 measured records form a selected subset of the 812 original formulations. They are not a random representation of all records, and the current rheology model is not trained on all 812 samples. Do not describe the 294 as evidence that rheology or stability measurements exist for all 812 formulations.

The full processed-target audit reported a minimum viscosity of 0.6085, a median of 10.6107, a mean of 126.8128, a maximum of 3374.5057, a standard deviation of 338.6042, and skewness of 5.4173. This is a strongly right-skewed target distribution. The held-out test subset had a median of 14.6363 and a maximum of 1431.9377.

## 3. Target-generation validation

The original JSON stores rheology data as three parallel arrays in `Rheology_Data`: `shear_rate`, `avg_viscosity`, and `std_dev`. The processed target is recovered by log-log interpolation of average viscosity at 100 s^-1, without extrapolation.

Validation results:

| Validation check | Result |
|---|---:|
| Processed formulations checked | 294 |
| Curves reconstructed | 294 |
| Targets reproduced within tolerance | 294 |
| Mismatches | 0 |
| Missing or invalid curves | 0 |
| Mean absolute reconstruction difference | 0.0000000000 |
| Maximum absolute reconstruction difference | 0.0000000000 |

This establishes that the processed target-generation procedure is reproducible from the original JSON for the 294 records examined. It does not independently validate the physical measurement protocol or instrument calibration.

## 4. Model definitions and expected behavior

### 4.1 Elastic Net

Elastic Net is a regularized linear regression model combining L1 and L2 penalties. It was expected to provide a relatively stable baseline for 18 ingredient predictors and a modest sample size, while shrinking unstable coefficients. The model is implemented as `StandardScaler` followed by scikit-learn `ElasticNet`.

Configuration used:

| Parameter | Value |
|---|---:|
| `alpha` | 0.1 |
| `l1_ratio` | 0.5 |
| `max_iter` | 20000 |
| Feature scaling | StandardScaler |

Two target modes were tested:
- **Raw:** fit directly to viscosity.
- **Log:** fit to `ln(viscosity)` and exponentiate predictions back to the original target scale before evaluation.

Expected behavior: regularization should reduce coefficient variance; log transformation should reduce the influence of the extreme right tail and potentially improve typical absolute prediction error. A linear model is not expected to capture complex nonlinear ingredient interactions automatically.

### 4.2 Generalized Additive Model (GAM)

The GAM used `pyGAM.LinearGAM` with an additive spline term for each of the 18 ingredient predictors. It was expected to capture smooth nonlinear main-effect trends that a linear model might miss.

Configuration used:

| Parameter | Value |
|---|---:|
| Spline terms | One per ingredient (18 total) |
| `n_splines` | 5 per term |
| `max_iter` | 1000 |
| Interaction terms | Not explicitly included |

Two target modes were evaluated: raw viscosity and log-transformed viscosity. The model is additive in the supplied terms; it should not be described as learning pairwise ingredient interactions in this configuration.

Expected behavior: smooth nonlinear main effects could improve on Elastic Net if ingredient-response relationships are nonlinear and supported by the available sample size. With only 294 records and 18 predictors, overfitting and unstable smooth estimates were also plausible risks.

## 5. Evaluation protocol

- A single common shuffled 80/20 split was created with `random_state=42` (235 training and 59 test rows).
- Five-fold shuffled KFold cross-validation with the same random state was applied only within the 235 training rows.
- Each CV fold fit its own model. Test data was not used in cross-validation.
- Log-target predictions were exponentiated back to the original viscosity scale before scoring.
- Because viscosity must be non-negative, predictions used for the primary metric tables were post-processed as `max(prediction, 0)`. The unconstrained outputs were retained separately for inspection.
- Metrics were MAE, RMSE, and R2 on the original viscosity scale.
- The median baseline predicts the training-set median (9.5642) for every test sample.

Hyperparameters were preliminary fixed values, not the result of a nested or cross-validated hyperparameter search. The single held-out test set is a final benchmark snapshot, not a tuning target.

## 6. Actual results

### 6.1 Test-set results

| Model | Target mode | Test MAE | Test RMSE | Test R2 |
|---|---|---:|---:|---:|
| Elastic Net | Raw | 166.1770 | **268.5153** | **0.2394** |
| Elastic Net | Log | **113.3364** | 298.5416 | 0.0597 |
| GAM | Raw | 170.4918 | 281.8789 | 0.1618 |
| GAM | Log | 152.8103 | 401.6278 | -0.7017 |
| Median baseline | Raw | 135.1121 | 334.8070 | -0.1826 |

Lower MAE and RMSE are better; higher R2 is better. Bold values identify the best result among the four model configurations for that metric, not necessarily a model that is good enough for deployment.

### 6.2 Training-only cross-validation means

| Model | Target mode | CV MAE mean | CV RMSE mean | CV R2 mean |
|---|---|---:|---:|---:|
| Elastic Net | Raw | 162.7981 | 309.0901 | -0.2659 |
| Elastic Net | Log | **114.2474** | 309.7489 | -0.0455 |
| GAM | Raw | 166.9710 | 319.6067 | -0.5806 |
| GAM | Log | 118.7258 | 312.0846 | -0.1505 |

The negative average CV R2 values show that none of the configurations consistently explained validation-fold variance better than a fold-specific mean predictor. Fold-level variation was substantial. This is a warning against overinterpreting one 59-row test split.

### 6.3 Expected versus observed

| Model configuration | Expected before running | Observed result | Assessment |
|---|---|---|---|
| Elastic Net, raw | Regularized linear baseline; stable but limited for nonlinear patterns | Best test RMSE and R2, but MAE worse than the median baseline; negative mean CV R2 | Partial support; useful reference model, not a robust predictor |
| Elastic Net, log | Reduce skew influence; improve typical absolute error | Best test MAE and CV MAE; positive but small test R2; high-tail errors remain large | Best current candidate when MAE is prioritized, subject to further validation |
| GAM, raw | Capture smooth nonlinear ingredient main effects | Did not beat Elastic Net raw on test metrics; mean CV R2 was -0.5806 | Expected nonlinear advantage was not demonstrated |
| GAM, log | Combine smooth nonlinear effects with a less-skewed target | Test R2 -0.7017 and highest test RMSE | Poor in this configuration; do not select as current champion |

### 6.4 Baseline comparison

The median baseline achieved test MAE 135.1121, RMSE 334.8070, and R2 -0.1826.

- Elastic Net log improved all three test metrics versus the median baseline.
- Elastic Net raw and GAM raw improved RMSE and R2 versus the baseline, but had worse MAE.
- GAM log did not improve on the baseline for RMSE or R2 and had worse MAE.

Therefore, the log Elastic Net is the current MAE-oriented candidate. The raw Elastic Net is the current RMSE/R2-oriented candidate. These are different selection priorities; one should not be presented as universally superior.

## 7. Diagnostics and scientific interpretation

The test-set distribution was dominated by low-viscosity observations but included a small number of high-viscosity formulations. In the `500+` test range there were only four observations. For Elastic Net log, the range-specific MAE in this band was 1054.236. The model strongly underpredicted some of the largest observed viscosities. This sparse upper tail is a major limitation.

The raw-target Elastic Net and raw-target GAM initially generated 6 and 9 negative unconstrained test predictions, respectively. Negative viscosity predictions are physically invalid. The final evaluation pipeline clipped predictions at zero and retained the unconstrained values in separately named CSV columns. This is post-processing; it does not make the underlying regression algorithm intrinsically positive-valued.

The results do not establish causal ingredient effects. Univariate Spearman correlations in the dataset were weak (strongest positive listed: Arlypon TT, rho=0.2277; strongest negative: Plantapon Amino SCG-L, rho=-0.3213). Ingredient combinations, formulation constraints, and omitted process variables may matter. The GAM configuration contained additive smooth terms but no explicit pairwise interactions.

## 8. Software and environment compatibility

The successful local model run was performed in the Python 3.12 environment. The environment was aligned around the following compatible dependency set:

| Component | Working version / constraint | Role |
|---|---|---|
| Python | 3.12.10 | Runtime |
| NumPy | 2.5.5 | Arrays and numerical operations |
| SciPy | 1.16.3 | Scientific computing and sparse operations |
| scikit-learn | Installed version not captured in the experiment transcript; `ElasticNet`, `StandardScaler`, `Pipeline` executed successfully | Elastic Net and metrics/splitting |
| pyGAM | 0.12.0 | `LinearGAM` and spline terms |
| pandas | 2.x-or-newer dependency line; exact version not captured in the transcript | Data loading and tables |
| matplotlib | Installed version not captured in the experiment transcript | Diagnostic plots |
| joblib | scikit-learn dependency; exact version not captured | Model persistence |

**Compatibility issue encountered:** An older pyGAM/SciPy combination raised `AttributeError: 'csr_matrix' object has no attribute 'A'`. SciPy 1.14 removed the sparse `.A` and `.H` attributes, while pyGAM 0.12.0 declares `scipy>=1.11.1,<1.17`. SciPy 1.16.3 supports Python 3.11-3.13 and NumPy versions `>=1.25.2,<2.6.0`, making it compatible with Python 3.12.10 and NumPy 2.5.5. The aligned environment successfully completed all four Elastic Net/GAM experiments.

**Repository reproducibility note:** The repository's original `requirements.txt` used broad SciPy/NumPy constraints and did not list pyGAM. It is being updated with a compatible NumPy/SciPy/pyGAM constraint set. The exact scikit-learn, pandas, matplotlib and joblib versions should be captured in a committed `uv.lock` or environment export before claiming fully bit-for-bit reproducibility.

## 9. Current conclusion

The baseline benchmark is complete and its output files have been checked for metric/prediction consistency. Target-generation validation passed for all 294 processed formulations. Among the tested configurations, log-target Elastic Net has the lowest MAE, while raw-target Elastic Net has the lowest RMSE and highest R2. GAM did not improve on the corresponding Elastic Net configuration in this experiment.

However, all four mean cross-validation R2 scores are negative and high-viscosity prediction errors remain large. The results are exploratory. No production-readiness, herbal-cosmetic generalization, formulation safety, efficacy, or stability claim is justified.

## 10. Recommended next steps

1. Record the exact package versions and commit the lockfile/environment export.
2. Tune Elastic Net and GAM only inside training data, using a repeatable CV protocol; do not repeatedly optimize against the 59-row test set.
3. Investigate upper-tail formulations and consider evaluation measures/stratified reporting that make tail performance visible without deleting valid observations.
4. Run the MARS experiment using the same split and scoring policy, then compare all algorithms on one consolidated benchmark.
5. Evaluate additional targets only after checking their measurement coverage and class balance in the source records.
6. Obtain and validate actual botanical/herbal cosmetic formulation data before claiming performance on herbal products.

## References

1. Chitre, A., Querimit, R. C. M., Rihm, S. D., et al. (2024). *Accelerating Formulation Design via Machine Learning: Generating a High-throughput Shampoo Formulations Dataset*. Scientific Data, 11, 728. [https://doi.org/10.1038/s41597-024-03573-w](https://doi.org/10.1038/s41597-024-03573-w)
2. pyGAM project metadata, version 0.12.0. [https://github.com/dswah/pyGAM/blob/main/pyproject.toml](https://github.com/dswah/pyGAM/blob/main/pyproject.toml)
3. SciPy 1.14.0 release notes (removal of sparse `.A` and `.H` attributes). [https://docs.scipy.org/doc/scipy/release/1.14.0-notes.html](https://docs.scipy.org/doc/scipy/release/1.14.0-notes.html)
4. SciPy toolchain roadmap (Python/NumPy compatibility table). [https://docs.scipy.org/doc/scipy/dev/toolchain.html](https://docs.scipy.org/doc/scipy/dev/toolchain.html)
5. scikit-learn `ElasticNet` API reference. [https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.ElasticNet.html](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.ElasticNet.html)
6. pyGAM documentation. [https://pygam.readthedocs.io/en/stable/](https://pygam.readthedocs.io/en/stable/)

---

**Repository:** [yesu166/Scientific-Ai-for-Herbal-Cosmetics-](https://github.com/yesu166/Scientific-Ai-for-Herbal-Cosmetics-)  
**Report status:** Research benchmark record; results are exploratory and not externally validated.
