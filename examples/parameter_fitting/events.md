# Full discharge and CCCV fitting

Select an editable fresh DFN, SPMe or SPM full cell. In **Battery Model → Model Validation → Parameter Fitting**, choose the calibration experiments together with [parameters.csv](hybrid/parameters.csv). Leave the single-parameter controls blank when using that file. Select independent validation experiments in the other upload. Keep the same cell design and use separate cells or experiments to assess transfer. The fit leaves your active parameters unchanged.

Use one CSV per uninterrupted discharge or charge. Include the following header for charge.

```csv
Time [s],Current [A],Voltage [V],Step Time [s],Temperature [C],SOC [%],Fit phase,CC [A],Limit [V],Cutoff [A]
```

- Record positive discharge current and negative charging current. Use the original seconds clock throughout the file. The optional Step Time column preserves a delayed first sample and must continue across CC and CV.
- For discharge, enter `discharge` throughout. Record through the measured low-voltage event. Omit the Cutoff column for discharge.
- For charge, label rows `CC` through the voltage transition and `CV` thereafter. Include at least three samples per phase, including the transition and the final cutoff reading. Use a positive current magnitude for both CC and cutoff settings. The solver controls voltage during CV and predicts current.
- Repeat the same CC magnitude, voltage limit, cutoff, ambient temperature and **starting** SOC on each row. You may omit the temperature and SOC columns when using group inputs. Each file starts from its own initial state. A separate discharge file does not automatically initialize a charge file. Keep each experiment within 6,000 rows and 12 hours.
- Use the event format for every trace in the study. Select up to four rates or experiments in each group. For example, calibrate at two discharge rates and two charge rates, then hold out four independent tests at the same rates.

## Optional CCCV refinement

Use [the taper manifest](taper/parameters.csv) with the existing calibration upload. It fits both electrodes' exchange currents and diffusivities. The extended header is `field,lower,upper,method,objective,start,max_nfev`. Use `default` for bounded least squares. Each starting value must be within its bounds. Repeat the same objective and evaluation limit (2–40) on each row. Derivative and sensitivity probes are additional solves. The original three- and four-column formats retain their previous behavior.

Choose `standard` for the original search weights or `taper` for a calibration objective that also measures the late current decay. The taper option retains discharge scoring. It weights six charging components equally after scaling CC voltage by 15 mV, CV current by 75 mA, the natural log of the predicted-to-measured current magnitude ratio by 0.2, CC duration and capacity by 2% each and CV duration by 5%. Additional penalties apply when a calibration trace gets worse than the starting cell. Penalty scales are 5 mV for voltage RMSE, one percentage point for absolute CC timing error and three percentage points for absolute CV timing error. These are research weights. They cannot guarantee improvement on a different cell.

The [experimental transport manifest](transport/parameters.csv) replaces anode exchange current with `ca_high_soc_factor`, a dimensionless multiplier for Graphite/NMC DFN. It scales the cathode diffusivity by `1 + (factor - 1) * (1 + tanh(85 * (0.30 - sto))) / 2` where sto is the cathode lithium fraction. The same law applies during charge and discharge. Unity preserves the reference law. The transition is an empirical assumption for this research study. This coefficient has no standalone UI field. Use the manifest for fitting or the full fitted override dictionary for programmatic replay on the editable cell.

The trial history and diagnostics describe the search objective. The original unpenalized error remains in the comparison table and the calibration and validation summaries. Check `stages` for solver termination, `nfev` and convergence. A local stopping criterion does not establish global optimality. Inspect current, duration, voltage and capacity separately for each cell before using any fit.

## Joint LG M50 accuracy constraints

Use the [joint manifest](joint/parameters.csv) with editable Chen2020 DFN and the characterization inputs below. Its starting values come from a preliminary calibration. Include both discharge and charge in calibration. The reference study used Chen 02 at 2.5 A and 5 A discharge, Chen 02 at 1.5 A CCCV and Stanford K1 at 1.625 A CCCV. Use separate files for validation.

The opt-in `joint` objective adds voltage penalties for discharge and timing penalties for charge to the normalized discharge and taper residuals. It emphasizes 5 A discharge and the 1.5 A CV clock. Only candidates meeting every calibration limit can be selected. An infeasible search fails explicitly. Validation is scored after selection. Check `accuracy_checks` in the exported report for each file's limits and misses. The comparison table retains its original score.

| Absolute error limit | Calibration | Validation |
|---|---:|---:|
| Discharge voltage RMSE at or above 5 A | 22 mV | 26.95 mV |
| Other discharge voltage RMSE | 40 mV | 40 mV |
| Charging voltage RMSE | 25 mV | 25 mV |
| CV current RMSE | 81.25 mA | 81.25 mA |
| CV duration | 5% | 5% |
| CC duration and capacity, each | 2% | 2% |

The 5 A validation limit is just below the previous transport fit's 26.97 mV. The tighter calibration limit reserves margin for cell variability. These are benchmark-specific research criteria. Chen 04 and K3 informed development, so passing these checks does not establish blind qualification.

## Replay a frozen fit

To evaluate new experiments without optimizing, use the existing calibration upload with a [frozen parameters.csv](frozen/parameters.csv) and one to four event traces from the original calibration. Upload one to four different validation traces in the holdout group. Leave single-parameter controls empty. Use the same editable configuration and units as the original fit. The example values are research estimates for the editable Chen2020 setup.

Copy each parameter's bounds and full-precision fitted value from the original JSON into `lower`, `upper` and `start`. Use `default,frozen` for the method and objective, and zero for `max_nfev` on every row. Reproduce any per-trace characterization columns separately. The example manifest alone does not encode the electrode configuration or characterization rules.

Run **Fit and Validate** and download the report. Both groups are scored against the current starting cell and the unchanged supplied values. Check for `method` equal to `frozen`, zero trials, and empty search and stage lists. Local identifiability is unavailable because replay never perturbs the inputs. The app checks for duplicate samples across the submitted files. It cannot tell whether a validation trace influenced earlier development. Compare the base configuration, characterization inputs and sample hashes with the original report before interpreting changes.

## Optional cell characterization

For editable Graphite/NMC DFN event studies, repeat any of these optional numeric columns on every row of a given trace. The values are fixed inputs to both the baseline and the fit. They are recorded under each dataset's `events` in the exported report. Replay requires those inputs in addition to the shared fitted parameters.

| Column | Meaning |
|---|---|
| `Rest OCV [V]` | Pre-step relaxed voltage, 2.5–4.2 V. The check rejects disagreement above 5 mV with the initial electrode OCP difference. Supply the corresponding starting SOC separately. |
| `Extra resistance [Ohm]` | Incremental series resistance, 0–0.1 Ω, inside PyBaMM's voltage control and heating model. Exclude polarization already represented by DFN. |
| `Area scale` | Multiplier on the resolved electrode width, 0.8–1.2. Changes both electrode inventories and current density. |
| `OCP depression [V]` | Empirical midrange voltage reduction, 0–0.05 V. The cathode OCP correction is applied before SOC initialization in both directions. |

The correction uses two smooth steps in positive stoichiometry, rising at 0.375 and falling at 0.76 with tanh steepness 32. It represents a full-cell residual and cannot uniquely identify a cathode property. Look up each trace by sample hash in `initial_states_by_sha256` to inspect both stoichiometries, electrode potentials, equilibrium voltage and capacity. When SOC is inferred from the same OCV curve this checks consistency only.

The exploratory LG M50 study used a 36 mV depression for all eight traces, an area scale of 0.982 for Stanford and 1 for Chen. For Stanford the incremental resistance in ohms was estimated as `0.75 * max(0, (V_1s - V_rest) / 1.625 - 0.044)`. Chen used zero incremental resistance. These choices were developed after inspecting the benchmark, including validation errors. They are not default values or independently measured constants. For a blind evaluation, freeze all rules before collecting new cells and use a separate characterization pulse.

### Independent reference discharge before fitting

For an editable fresh Graphite/NMC DFN, measure a separate low-rate discharge on the same cell at the study temperature. Record the integrated discharge Ah and the relaxed open-circuit voltages before and after it. Keep its raw file and test ID separate from the calibration and validation traces. The app uses your summary measurements and cannot verify their provenance.

Repeat these columns on every row of each event CSV. Use the same reference for charge and discharge from a given cell and state of health.

| Column | Example | Measurement |
|---|---:|---|
| `Reference capacity [Ah]` | 4.83 | Positive discharge throughput from the separate reference |
| `Reference high OCV [V]` | 4.18 | Relaxed voltage before the reference discharge |
| `Reference low OCV [V]` | 2.92 | Relaxed voltage after the reference discharge |
| `Rest OCV [V]` | 4.17 | Relaxed voltage just before the scored trace |

Omit `Area scale` and `SOC [%]`. With reference data, the worker ignores the dialog SOC and infers it from the pre-step OCV. An explicit CSV SOC acts as a cross-check within 0.5 percentage points. Upload through **Model Validation → Parameter Fitting** as usual. Files without reference columns retain the previous behavior.

Before optimization, PyBaMM solves the electrode balance at the cell voltage limits. The worker verifies the stoichiometry windows, both electrode capacities, particle lithium conservation and endpoint voltage agreement within 1 mV. It requires strictly increasing full-cell OCV on a 501-point SOC grid for unique inversion. The reference must span at least 80% of the equilibrium SOC range. The target capacity is reference Ah divided by that fractional span. The worker scales electrode width by target capacity divided by original equilibrium capacity (allowed range 0.8–1.2), prepares the cell again and checks the resulting capacity and initial OCV.

The downloaded JSON records original and resolved inventories under `esoh_by_sha256` and starting states under `initial_states_by_sha256`. The area adjustment preserves N/P and changes current density. It estimates effective capacity under the selected OCP model. It cannot identify individual electrode losses or measure lithium loss. Particle inventory excludes electrolyte lithium. No scored capacity or voltage residual is used for this adjustment.

### Optional paired low-rate curves and DVA

Use the same cell, temperature and state of health for both low-rate sweeps. Add a constant `DVA file` column to an event CSV with the reference measurements above, for example `C.dva.csv`. Select that file alongside its event CSVs in the same upload group. Include it in both groups when a cell has separate calibration and validation events. Each group accepts up to four scored traces plus their associated curves.

The companion CSV has the exact header

```csv
Discharged [Ah],Discharge [V],Charge [V]
```

Use a common increasing discharge-capacity axis, with zero at the high end. Integrate the reverse charge from the same discharged state and interpolate it at reference Ah minus discharged Ah. Leave the first charge values blank where the charge stopped short of the highest SOC. Do not extend a voltage beyond its measured range. Supply 101–6,000 paired rows covering at least 90% of the discharge. The last Ah must match the reference within 0.2%. Use comparable low currents in both directions, such as C/10. Keep characterization sweeps separate from scored tests.

The worker takes the mean of both voltages, resamples the overlap from at least 3% through 95% of discharged Ah, and differentiates with a 19-point cubic Savitzky–Golay filter. It compares both voltage and dV/dQ with the selected electrode OCPs. Bounded least squares estimates two electrode capacities and two endpoint stoichiometries with priors from eSOH and rested-voltage constraints. The worker applies effective thicknesses and particle lithium, then rechecks eSOH, capacity and cell volume. The JSON under `esoh_by_sha256` includes a `dva` block with the curve hash, diagnostics and estimates. A midpoint only approximates equilibrium. Hysteresis, polarization and OCP mismatch can bias these estimates, so avoid interpreting fitted thicknesses as physical measurements.

### Separate high-SOC taper calibration

For the editable four-parameter Graphite/NMC DFN joint fit, run the following from the project root with an earlier independent DVA-linked CCCV trace and an empty output directory.

```powershell
python -m scripts.calibrate_dva_taper joint-report.json Cpartial.csv C.dva.csv results/C
```

The script retains the prior multiplier if the reference CV time is within 5%. Otherwise it performs a bounded scalar search on the logarithm of the high-SOC cathode diffusivity multiplier. The cost adds squared relative CV time error scaled by 3% and squared log departure from the prior scaled by 0.35. Other shared values stay fixed. Inspect `calibration.json` for the prior, trials and selected duration. This single timing criterion cannot establish uniqueness or accuracy of CC, capacity or discharge.

Use the generated `parameters.csv` with the calibration trace and its curve for frozen replay. Put separate, later charge and discharge measurements with the same reference curve in validation. Check all validation limits independently. Keep each cell's parameter file separate and use the original editable material configuration.

### Base-cooled M50T research replay

Use the editable Chen2020 Graphite/NMC DFN, differential surface form, lumped thermal model and DVA inputs above. Keep the original 25 °C CSVs unchanged. The additional columns below opt into effective coefficients for Kirkaldy experiment 5 at 10 or 40 °C. These settings were fitted on the first uninterrupted cycles of cells A and G. They have no established validity at other setpoints, currents or cooling arrangements.

| Constant CSV column | Value |
|---|---|
| `M50 thermal study` | 1 |
| `Temperature [C]` | Cooling setpoint, 10 or 40 |
| `Rested cell [C]` | Measured cell temperature at the start of discharge |
| `Pre-discharge [A]` | Include only on the charge CSV, with value 5 |

Use two event traces. Score a 5 A discharge to 2.5 V in the first. In the second, supply the following 1.5 A CC and 4.2 V CV to 50 mA with the clock starting at charge. Use the same rested OCV, temperature and reference data from **before discharge** in both files. The worker simulates discharge again before charging in one continuous solve. The second trace scores only the charge. The report's initial state for this trace describes the beginning of discharge.

The setpoint selects an empirical correction for each electrode's diffusivity and exchange current, effective heat capacity and heat transfer. The rested temperature approximates the lumped model's equilibrium environment and initializes the cell. Built-in exchange-current temperature dependence remains active. These coefficients describe the combined cell and fixture response. They do not establish intrinsic activation energies. Inspect `thermal_factors` in dataset events and `predicted_temperature_c` on the scored time grid. Compare model volume averages with sensor readings cautiously.

### Transport study 2

Set `M50 thermal study` to `2` on both traces to select the revised research fit.
Keep the same pre-discharge and DVA conventions. The supported setpoints are
10, 25 and 40 °C. At 25 °C a standalone 2.5 A discharge to 2.5 V is also
supported. Omit the thermal columns for standalone rested CCCV controls.
Study 1 and unmarked inputs retain their original behavior.

The first eight factors are heat transfer coefficient, heat capacity scale,
negative bulk and low-SOC diffusivity scales, positive bulk and low-SOC
diffusivity scales, then negative and positive exchange-current scales.
At 10 °C the six additional factors are paired negative and positive values
for the transition location, local diffusivity multiplier and low-SOC
exchange-current multiplier. The transition coordinates are graphite
stoichiometry and one minus NMC stoichiometry. The local adjustments are
smooth functions of particle stoichiometry. They preserve the original
temperature dependence of the underlying functions.

The coefficients were tuned using [Kirkaldy et al.](https://zenodo.org/records/10637534)
beginning-of-life measurements, including experiment 5 cells B, C, E, F,
G and H and experiment 1 cell A. Treat replays on these data as development
checks. The coefficients are correlated, especially in the cold fit. Do
not extrapolate to drive cycles, other fixtures or intermediate temperatures.
This study does not update the qualified profile.

### Optional low-SOC charge reversal

For the first discharge in the Kirkaldy experiment 1 partial cycle, add
`M50 partial precharge [s]` to a study 2 discharge CSV. Enter the measured
duration of the immediately preceding 1.5 A charge (3300–3700 seconds).
Use the rested OCV (2.75–2.95 V) and cell temperature **before that charge**,
with independent reference capacity and DVA inputs. Start the CSV clock at
the reversal to 5 A discharge and record through 2.5 V. Omit this column
for all standalone or full-cycle traces.

The research replay initializes at the delithiated branch after discharge
and rest. It carries the DFN state through both steps and scores only the
discharge. It rejects early termination at 4.2 V. The two effective anode
OCP branches merge at the rested stoichiometry. PyBaMM's one-state model
tracks branch history. The additional transport and kinetic multipliers
in the exported event's `reversal` record apply to both steps.

These empirical coefficients were fitted on cells B, E and K of experiment 1
at 10, 25 and 40 °C respectively. They are specific to this history and
the editable M50 study inputs. The precharge voltage can be less accurate
than in study 2. Use this option only to evaluate the subsequent discharge.
The data do not uniquely identify electrode-specific hysteresis.

## Reading the report

The dimensionless score is the root mean square of normalized errors. Each experiment has equal weight, and each component within an experiment has equal weight. The engineering scales are 50 mV for time-weighted CC voltage error, 2% each for CC duration and total capacity, and additionally 5% each for CV duration and CV current error relative to the CC magnitude. These scales are fitting choices, not acceptance criteria. Constant-current discharge capacity and duration are closely related. Interpret their combined weight accordingly.

Measured capacity uses trapezoidal integration with the first current held back to time zero. Simulated capacity uses the change in PyBaMM's signed capacity over each phase. The solver must reach each requested event within the phase time limit. Curves are scored on measured phase clocks, holding the endpoint after an early finish and penalizing timing separately. The existing voltage plots and table use absolute elapsed time. The JSON includes phase errors, signed taper curves, actual termination events, aggregate scores and local sensitivity diagnostics for the normalized objective. Check individual holdouts as well as the combined score.
