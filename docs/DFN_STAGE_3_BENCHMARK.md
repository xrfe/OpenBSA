# Stage 3 DFN benchmark

Verification run on December 5, 2026, using OpenBSA 0.2.0.dev0,
Python 3.12.10, PyBaMM 26.10.1.1, and NumPy 2.4.6 on Windows 11.

These archived results used the ordinary DFN formulation before double-layer
physics became the full-cell default. See [scientific scope](SCIENTIFIC_SCOPE.md#differential-dfn-and-impedance)
for the current model and its EIS option.

The current OpenBSA DFN remains suitable for research and demonstration. It
reproduced a direct PyBaMM reference case, but neither the default CCCV
configuration nor the LG M50 replay met all of this benchmark's screening
limits. The limits are provisional engineering criteria chosen before running
the cases. Product qualification still requires agreed limits and independent
cell data.

## Numerical accuracy

The benchmark uses the same model preparation, materials, parameter overrides
and protocol conversion as the DFN worker. The four cases include the actual
default CCCV charge, a low-current discharge, and 7.5 A discharges at 10 °C
and 40 °C ambient. The baseline uses 20 points in each electrode and separator
through the thickness, 20 radial points in each particle, IDAKLU relative
tolerance `1e-4`, absolute tolerance `1e-6`, and a 10-second reporting
period. The checks varied axial points, radial points, tolerances and output
cadence independently. Combined refinement used 80 and 100 points per
domain. The latter used a 1.25-second reporting period.

| Case | Worst voltage delta to refined reference | Time and capacity at the end of CC | Screen |
| --- | ---: | --- | --- |
| Default 2.5 A CCCV, 25 °C | 111.0 mV during CC, 64.4 mV at identical reporting times | CC to CV at 983.1 s versus 950.4 s. CC capacity differed by 3.44%. | Missed voltage, CC time, CC/CV Ah and Wh limits |
| Chen2020, 0.5 A discharge, 27 °C | 1.63 mV | Cutoff time and usable Ah each differed by less than 0.001%. | Passed this numerical case |
| Chen2020, 7.5 A discharge, 10 °C | 22.38 mV | Cutoff time and usable Ah each differed by about 0.010%. | Missed voltage limit |
| Chen2020, 7.5 A discharge, 40 °C | 22.51 mV | Cutoff time and usable Ah each differed by about 0.010%. | Missed voltage limit |

The numerical screen uses 2 mV maximum voltage difference, 1% for event time
and phase Ah/Wh, 0.2 °C for peak temperature, 5 mA for final current, 0.001%
for total lithium inventory drift, and 0.05% for native Ah versus integrated
current. It also requires the same terminating event. The comparison uses the
union of the two reporting grids and linear interpolation within each phase,
without changing phase duration. The largest voltage differences occurred
in the first few seconds, where reporting cadence matters. In the default
case the voltage delta after the first 10 seconds still reached 67.5 mV.
Increasing radial resolution to 40 reduced the CC timing discrepancy to
0.76%. Changing only axial resolution or tolerances had little effect on
that transition. At 80 points the default CC voltage still differed by
4.67 mV at identical reporting times.

The strictest 100-point attempt for the UI default encountered an IDAKLU
error and is recorded in the evidence. The successful 100-point calculation
at `rtol=1e-7`, `atol=1e-9` served as a finite reference. The remaining
gap to the 80-point run means the default CC voltage has no demonstrated
convergence to 2 mV. The discharge experiments used a successful 100-point
calculation at `rtol=1e-8`, `atol=1e-10`. The default solve took about
0.8 s in the matrix. The 100-point reference took about 12 s for the solve
alone, before startup, extraction or history.

Conservation and current integration passed for the default profile in all
four cases. The 2.5 A Chen2020 discharge replay matched the public PyBaMM
DFN with its native Bruggeman transport closure in all reported metrics.
The regression suite also exercises an independent analytical Thevenin RC
check and checks DFN lithium transfer against the imposed current.
[DFN conservation tests](../tests/test_p2d_wiring.py) ·
[ECM analytical test](../tests/test_scientific_scope.py)

The default configuration resolved to 2.246 Ah, charged to 4.2 V in
983.1 s, then held at 4.2 V for 7,200 s and ended at 0.232 A charge-current
magnitude. It transferred 1.832 Ah and 7.379 Wh. The refined reference also
reached the CV duration limit near 0.23 A. Both results support the current
warning that full charge was not established before the two-hour limit.

## Comparison with measured LG M50 data

The source is version 1 of the Chen et al. validation dataset, distributed
under CC BY 4.0. The input files are the original `LGM50_cell02.csv`,
`LGM50_cell03.csv` and `LGM50_cell04.csv` and are checked against the
publisher's hashes. They contain measurements from three nominal 5 Ah
cylindrical LG M50 21700 cells with graphite/SiOx negative and Ni-rich NMC
positive electrodes. The CSV headers identify a Maccor cycler, voltage and
current channels, and cell and chamber temperature channels. The publication
specifies a chamber set to 25 °C and two-hour rests. The recorded chamber
temperature averaged about 26.7–27.8 °C over the scored discharge steps.
The files do not supply a traceable sensor calibration or uncertainty budget.
[Dataset and license](https://zenodo.org/records/4032561) ·
[Chen et al., 2020](https://research.birmingham.ac.uk/en/publications/development-of-experimental-techniques-for-parameterization-of-mu/)

OpenBSA used the stock Chen2020 electrode parameters through the
Graphite/NMC recipe. Discharge starts at equilibrium 100% SOC with voltage
limits of 2.5 and 4.2 V. The replay uses the observed nominal constant current
and average chamber temperature per trace, with the initial bulk temperature
set to that average. The voltage comparison interpolates simulation values
onto the measured timestamps and weights the squared error by elapsed time.
Endpoints are scored separately against the full measured duration and Ah.
The recharge replay uses the preceding 2.5 A discharge to 2.5 V and a
two-hour rest. It then charges at the recorded 1.5 A setpoint to 4.2 V and
holds to 50 mA. Current magnitude comes from the data because the logger
records positive charge and discharge values in distinct modes. The main
chart uses the shipping mesh and solver. The benchmark supplies the longer
step ceilings needed for the measured 0.5 A discharge and 1.5 A recharge.
The normal UI still sets a two-hour ceiling per CCCV step.

Cell 02 was inspected for step identification. Cells 03 and 04 are the scored
evaluation cells. OpenBSA performed no fitting. These measurements belong to
the source study, which tuned parameter values for different discharge rates.
The replay uses the fixed PyBaMM bundle, so its results and the paper's
rate-specific fits are different experiments. An independent holdout from any
future OpenBSA fit should use additional cells from outside this dataset.
See page 19 of the [source study](https://research.birmingham.ac.uk/en/publications/development-of-experimental-techniques-for-parameterization-of-mu/)
for the model fitting procedure.

| Discharge | Voltage RMSE across cells 03 and 04 | Usable Ah error | Cutoff time error |
| --- | ---: | ---: | ---: |
| 0.5 A | 80.0–81.9 mV | 2.66–2.83% | 2.65–2.83% |
| 2.5 A | 83.7–84.9 mV | 2.93–3.02% | 2.93–3.02% |
| 5.0 A | 74.3–76.0 mV | 1.37–1.44% | 1.37–1.44% |
| 7.5 A | 65.2–66.9 mV | 0.04–0.14% | 0.04–0.13% |

All eight evaluation traces missed the 50 mV voltage RMSE screen. At both
lower currents the model also missed the 2% Ah and 2% cutoff-time screens.
The largest pointwise voltage error was about 428 mV near the 0.5 A cutoff.
Replaying the same eight traces at 80 mesh points with tighter tolerances
and 2.5-second output improved voltage RMSE by at most 1.1 mV. All eight
still missed the voltage screen, so refining the solver alone is insufficient.
The voltage comparison covers at least 99.9% of the measured discharge time.
On recharge the CC-to-CV transition was 8.1–8.8 minutes late and charge Ah
was 2.40–2.54% high. Both missed their 2% limits. The CV duration error was
2.05–4.92%, within the 5% screen, and the simulated current reached 50 mA
on both runs. The measured charge of 4.932–4.939 Ah compares with 5.057 Ah
in the replay. The surface temperature readings and volume-averaged DFN
temperature are retained in the evidence. A surface-to-bulk comparison has
no calibrated acceptance limit here.

![LG M50 voltage traces and OpenBSA DFN replays](benchmarks/dfn-stage-3/discharge.png)

## Performance

The workstation had an AMD Ryzen 9 5900X (12 cores, 24 threads), 96 GiB of
RAM and Windows 11. Twelve runs went from the real Dash Run callback through
unmodified fresh worker processes. Twelve additional runs instrumented
worker stages. Six cancellation trials used the Dash cancel callback after
the real worker entered `solve()`, and waited for the worker and observed
descendants to exit. The p95 uses the nearest-rank sample and is the
observed maximum at these sample sizes.

| Measurement | p50 | p95 |
| --- | ---: | ---: |
| Dash Run submission to terminal job | 5.107 s | 6.263 s |
| Worker dispatch to terminal database record | 4.970 s | 5.067 s |
| Worker startup imports | 2.186 s | 2.214 s |
| Prepare model, parameters and experiment | 0.297 s | 0.302 s |
| PyBaMM solve including experiment build | 0.941 s | 0.964 s |
| Experiment build within solve | 0.222 s | 0.227 s |
| Extract results | 0.671 s | 0.683 s |
| Save solution history | 0.256 s | 0.269 s |
| Encode worker result JSON | 0.182 s | 0.185 s |
| Dash result poll endpoint | 0.338 s | 0.359 s |
| Dash voltage and Capacity figure endpoint | 0.180 s | 0.343 s |
| Peak sampled worker process-tree RSS | 341 MiB | 342 MiB |
| Cancel callback to worker tree exit | 0.151 s | 0.180 s |

All three performance screens passed on this host. The p95 budgets were
10 s from Run submission to terminal state, 1 GiB worker RSS and 2 s to
cancel. The app polls once per second while active, so the visible status
can update on the following tick. The Dash endpoint measurements cover
server work and response encoding. Browser paint and network latency were
outside this benchmark.

The 821 time samples produced about 9.66 MB of worker-result JSON, dominated
by spatial fields such as electrolyte potential, current density and
concentration. The Dash terminal poll sent an 834-byte response with the
result reference. The two-curve Plot response was 67.0 kB. The largest
single timing component was fresh worker imports, followed by solving and
extraction. For future optimization, measure cold import cost and the
duplicated result encoding and storage before changing physics settings.
Full-resolution spatial results currently serve the analysis and history
features.

## Compatibility

The solver defaults and Run/AI lifecycle, result plots, layout, theme and
colors were preserved. The only production code change replaces deprecated
PyBaMM initial-state calls with the public `set_initial_state` API. Comparing
the two methods produced identical lithium concentrations and capacity in 27
full-cell and nine pack-cell preparation checks. The default DFN trajectory
was identical point for point in time, voltage, current, signed capacity and
temperature. Half-cell and composite initialization use their existing
specialized paths.

The full Windows regression suite passed 601 tests after the migration. It
covered the original single Run control, status and double-click cancellation,
fresh workspace on refresh, the four-column dashboard, the signed-derived
Capacity curve, and a real AI-submitted DFN job through the Dash result store.
The eight packaged assets and six checked UI modules also matched the Stage 2
wheel byte for byte.

## Release decision

Keep this DFN configuration within the documented research scope until a
cell-specific parameter recipe and bounded operating envelope meet the agreed
accuracy limits. The room-temperature discharge and recharge results do not
qualify the UI default, other material recipes, degradation, pack, or thermal
predictions. The 10 °C and 40 °C cases are numerical stress tests. Investigate
the early-time voltage and radial resolution in a separately versioned solver
profile. Fit the cell-specific electrochemical and thermal parameters against a
dedicated calibration set and confirm voltage, endpoints and runtime on
independent cells before offering an engineering-qualified default.

## Reproduce the checks

From the OpenBSA checkout with Python 3.12 in an activated virtual
environment, install the app and the benchmark dependencies. The performance
benchmark isolates its job database, history and result objects in a
temporary workspace. Run it on an idle workstation for comparable timings.
The accuracy script fetches the published CSVs on first run. For offline
execution, put the original three CSVs in the directory given by `--data`.

```powershell
python -m pip install -e ".[dev]" matplotlib==3.11.2 psutil==7.2.2
python scripts/benchmark_dfn_accuracy.py
python scripts/benchmark_dfn_performance.py
python -m pytest tests/test_original_ui_contract.py tests/test_ai_job_lifecycle.py tests/test_p2d_wiring.py tests/test_scientific_scope.py
```

The [accuracy script](../scripts/benchmark_dfn_accuracy.py) and
[performance script](../scripts/benchmark_dfn_performance.py) write machine-readable
results. See [accuracy evidence](benchmarks/dfn-stage-3/accuracy.json) and
[performance evidence](benchmarks/dfn-stage-3/performance.json) for the exact
transported UI configuration, thresholds, units, solver variants, measured
endpoints and per-run samples.
