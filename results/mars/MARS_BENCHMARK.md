# MARS viscosity benchmark

**Experiment status:** Completed by GitHub Actions. The results below are generated from the executed run.

## Dataset and protocol
- Raw formulations: 812
- Reconstructed rheology rows: 294
- Train/test rows: 235/59
- Target: viscosity at 100 s^-1, reconstructed by log-log interpolation from source rheology arrays; no extrapolation.
- Split: shuffled 80/20, random state 42 (same holdout policy as Elastic Net/GAM).
- Cross-validation: five-fold shuffled KFold on training rows only, random state 42.
- Skipped records: {"missing_curve": 0, "missing_features": 0, "not_stable": 518, "rate_outside_curve": 0}

## MARS method and exact settings
- Implementation: custom MARSRegressor in src/mars.py (not the external py-earth package).
- Forward pass: mirrored hinge basis functions at candidate feature quantiles.
- Interactions: pairwise hinge interactions enabled.
- Backward pass: generalized cross-validation (GCV) pruning.
- Least-squares fitting for basis coefficients; no feature scaling.
- Parameters: {"knot_quantiles": [0.2, 0.4, 0.6, 0.8], "max_interaction": 2, "max_terms": 10, "min_samples_leaf": 8, "penalty": 3.0}
- Both raw-viscosity and natural-log-viscosity target modes were evaluated. Log predictions were exponentiated before scoring.
- Non-negative clipping was applied for primary metrics; unclipped predictions are retained in the prediction CSV.

## Test-set results

| model                    | target_mode   |   test_MAE |   test_RMSE |   test_R2 |   basis_terms |        gcv |   cv_MAE_mean |   cv_RMSE_mean |   cv_R2_mean |   cv_MAE_std |   cv_RMSE_std |   cv_R2_std |
|:-------------------------|:--------------|-----------:|------------:|----------:|--------------:|-----------:|--------------:|---------------:|-------------:|-------------:|--------------:|------------:|
| Training median baseline | raw           |   135.1121 |    334.8070 |   -0.1826 |             0 |   nan      |      nan      |       nan      |     nan      |     nan      |      nan      |    nan      |
| Custom MARS              | raw           |   144.9516 |    278.8930 |    0.1794 |             7 | 46607.0681 |      184.0307 |       452.0964 |      -4.1819 |      52.9636 |      201.1578 |      8.0115 |
| Custom MARS              | log           |   173.7185 |    403.2254 |   -0.7153 |             5 |     2.3580 |      125.7200 |       398.3770 |      -3.9172 |      55.7053 |      228.9537 |      8.9410 |

## Training-only cross-validation fold results

| target_mode   |   fold |      MAE |     RMSE |       R2 |
|:--------------|-------:|---------:|---------:|---------:|
| raw           |      1 | 227.5241 | 703.8245 | -18.4321 |
| raw           |      2 | 176.5362 | 478.9833 |   0.0348 |
| raw           |      3 |  95.4391 | 140.3949 |  -0.5484 |
| raw           |      4 | 205.7858 | 474.2406 |  -2.0308 |
| raw           |      5 | 214.8684 | 463.0387 |   0.0672 |
| log           |      1 | 172.1067 | 730.0939 | -19.9098 |
| log           |      2 | 112.1803 | 413.9932 |   0.2789 |
| log           |      3 |  50.0999 | 113.4369 |  -0.0108 |
| log           |      4 | 105.6086 | 277.0087 |  -0.0341 |
| log           |      5 | 188.6042 | 457.3523 |   0.0900 |

## Interpretation and limitations
- Compare with Elastic Net/GAM only under the shared 294-row target set, 235/59 split, random state 42 and training-only five-fold CV.
- Do not tune against the 59-row holdout. These metrics are a benchmark snapshot, not proof of deployment readiness.
- Dataset scope is shampoo/rinse-off surfactant formulations, not herbal/botanical formulations.
- This dataset does not establish long-term shelf stability, product safety, efficacy or causal ingredient effects.

## Reproducibility
- Cleaned modelling dataset: data/processed/cleaned_rheology_294.csv (also mirrored in results/mars/).
- Exact runtime versions and model settings: mars_environment_and_protocol.json.
- Predictions, fold metrics, basis summaries and serialized models are stored in this directory.
