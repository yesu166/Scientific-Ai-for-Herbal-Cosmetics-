# Research status and evidence log

## Current status
Repository scaffold created. Peer-reviewed paper and dataset description verified. The raw JSON has not yet been downloaded into this execution environment, so no real-data MARS fit or predictive metric is claimed.

## Verified publication facts
- 812 formulation records; 18 formulation ingredients.
- 294 samples reported stable and with turbidity/rheology measurements.
- Rheology measured at 25 C over 1-1000 s^-1, with at least three repeats per sample.
- The system is shampoo/rinse-off formulation: two surfactants, one polyelectrolyte, one thickener in a water base.
- This is not a botanical/herbal cosmetics dataset.

## Modelling protocol after schema inspection
1. Confirm raw JSON structure and measurement fields.
2. Extract viscosity at exactly 100 s^-1 only if supported by source data.
3. Keep one row per formulation; do not count shear-rate points or repeats as independent samples.
4. Hold out test data before fitting; use 5-fold cross-validation on training data.
5. Fit MARS with a documented Earth implementation and report MAE, RMSE, R2, sample counts, fold variability, and residual diagnostics.

## Limitations
Shampoo benchmark results cannot be generalized to herbal formulations without botanical formulation data and experimental validation. Predictive association is not causal proof. Short-term stability is not equivalent to long-term shelf-life or safety testing. Rheology observations are available only for a selected stable subset.

## Citation
Chitre, A., Querimit, R. C. M., Rihm, S. D., et al. (2024). Scientific Data, 11, 728. https://doi.org/10.1038/s41597-024-03573-w
