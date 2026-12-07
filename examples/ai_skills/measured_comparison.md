# Interpret comparisons with measured cycling data

Establish data provenance and whether the curve is measured or synthetic. Check
time origin, current waveform/polarity, voltage, SOC, capacity and temperature.
OpenBSA result time is minutes and temperature is Celsius; protocol durations
are hours. Convert explicitly when source data uses seconds or Kelvin. Protocol
current is positive charge; result current is positive discharge.

Use the app's existing comparison/export features. The AI result tools provide
compact summaries, not arbitrary file access or full-array computation. Do not
claim to have read an uploaded measurement or computed residuals unless those
data and computed outputs are actually available in the returned evidence.

For a comparison that was actually computed, report voltage RMSE, MAE and bias
alongside current mismatch, phase coverage and any available residual structure.
Disclose missing metrics. Compare only covered intervals, disclose partial
overlap, do not extrapolate, and do not fit a time shift without authorization.
Inspect both sides of current switches rather than smoothing over voltage jumps.
Explain weighting: densely sampled rests may dominate a sample-weighted RMSE.

Discuss alternative explanations for mismatch, including initial SOC, temperature,
hysteresis, capacity or input-current mismatch. A low voltage error does not
uniquely identify kinetics, diffusion or degradation parameters. Use independent
experiments to support calibration claims; synthetic references prove regression
consistency only. Keep the original inputs and available provenance with results.

Adapted from K-Dense scientific-agent-skills/pybamm (MIT); see
THIRD_PARTY_NOTICES.md in the OpenBSA project for attribution and licence.
