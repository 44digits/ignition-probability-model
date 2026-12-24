# Note 01: scoring core (`risk_core.ignition`, `risk_core.aspect`)

## What it does

`score_ignition()` turns a unit's features (wind speed, VPD, line length, ...) into an
ignition probability using a logistic regression trained elsewhere and saved as JSON.

For each unit:

1. Standardize each feature: `z = (value - mean) / scale`, with the mean and scale saved
   at training time.
2. Add up the log-odds: `intercept + log(r) + sum(beta * z)`.
3. Convert log-odds to probability with the logistic function `1 / (1 + exp(-x))`.

`aspect_components()` turns aspect in degrees into sine (east-west) and cosine
(north-south), so that 359 and 1 degrees count as nearly the same direction.

## Why this method

- **Logistic regression** gives a probability directly, each coefficient has a plain
  reading (the change in log-odds per standard deviation of a feature), and scoring it is
  a few lines of NumPy that run the same inside ArcGIS Pro and QGIS.
- **The `log(r)` correction.** Ignitions are rare, so training keeps every ignition but
  only a share `r` of the non-ignition cell-days. That makes ignitions look `1/r` times
  more common in the training data, so the model's odds are `1/r` too high. Multiplying
  the odds by `r`, which is adding `log(r)` to the log-odds, puts them back on the real
  scale. Example: with `r = 0.05`, a training odds of 0.02 becomes 0.001.
- **Standardizing** puts coefficients on a comparable scale and is required because the
  model was fit on standardized features.
- **The stable logistic form** `exp(-logaddexp(0, -x))` is the same function, written so
  that very negative log-odds return 0.0 instead of an overflow warning.

## What could be wrong with it

- The correction assumes non-ignitions were sampled **at random at one rate**. If sampling
  were stratified (say, by utility or month), each stratum would need its own correction.
- It only scores the logistic model. The boosted model can't be written as a few
  coefficients, so its scores are computed in the project environment and joined by
  `unit_id`.
- A unit with any missing feature returns NaN rather than a guess. That is deliberate, but
  it means missing data has to be counted and reported upstream.
- Any feature outside the range seen in training is extrapolated linearly in log-odds.

## Checks in place

- Hand-worked tests: p = 0.5 at zero log-odds, 0.75 at ln 3, the `log(r)` shift, two
  features adding up, NaN rows, extreme values, bad inputs.
- The same tests pass with NumPy 2.2.4 (QGIS) and 2.3.5 (ArcGIS Pro).
- Scoring the fixture under both NumPy versions gave results identical to the reference
  CSV (maximum relative difference 0).
- A test fails the build if any file under `src/` imports `arcpy` or `qgis`, or if the
  core imports GeoPandas, Rasterio, Fiona, GDAL, scikit-learn, statsmodels or xarray.
