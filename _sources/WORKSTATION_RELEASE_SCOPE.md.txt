# Workstation release qualification

The Windows workstation qualification covers the opt-in LG M50 DFN v2
profile for 5 A discharge and 1.5 A CCCV charge at 25 °C. See
[discharge qualification](LG_M50_WINDOWS_RELEASE.md) and
[charge qualification](LG_M50_WINDOWS_CHARGE_QUALIFICATION.md) for the
measured evidence and operating limits. See the
[Windows production release record](LG_M50_WINDOWS_PRODUCTION_RELEASE.md) for the artifact,
performance, browser and recovery checks. The
factory example remains available for research and demonstration with its
existing effective configuration and result provenance.

| Feature | Current evidence and release status |
| --- | --- |
| Characterized LG M50 DFN v2 | At 25 °C, 5 A discharge from full SOC to 2.5 V on Stanford LG M50 holdouts, and 1.5 A / 4.2 V / 50 mA CCCV on beginning-of-life LG M50T holdouts using separate characterization proxies. |
| Factory Graphite/NMC DFN, no degradation | Research scope. Engineering qualification requires numerical limits and held-out measurements for the selected cell and operating range. |
| ECM | Independent analytical RC verification exists. A cell-specific ECM claim requires its own calibrated recipe, measured data and operating limits. |
| SPM/SPMe, other material recipes, coin cells, degradation and pack | Research or demo features. Each requires separate numerical and physical qualification before joining the engineering release scope. |
| Parameter Sensitivity and Model Validation dialogs | The qualified wheel has availability-only dialogs. The local source adds one-at-a-time cathode reruns and CSV comparisons with simulation results. Those additions are outside the wheel's qualification scope. |
| AI tools | Optional assistance. Simulation permission and result evidence come from the application. Provider readiness is evaluated separately. |

Use [Scientific scope](SCIENTIFIC_SCOPE.md) for the current execution combinations
and limitations, and the [readiness audit](PRODUCTION_READINESS_AUDIT.md) for the
remaining qualification and operational gates. Shared deployment requires a
separate release decision.

## Stage 0 and 1 verification

- Windows 11 x64, Python 3.12, OpenBSA 0.2.0.dev0. A fresh editable install
  and a separate installed-wheel environment passed `pip check`. The
  optional pack extra resolved in the development environment and also passed
  `pip check`.
- The installed wheel served the page, layout, and JavaScript from outside the
  source checkout. It included model data and scientific workflows. An isolated
  worker completed the Graphite/NMC DFN CCCV example and saved the solution with
  its protocol trace. See [wheel smoke check](../scripts/smoke_installed_wheel.py).
- Protocol regression coverage includes repeated cycles with skipped steps,
  saved-history attribution, a timed CV hold, successful CCCV cutoff, missed
  cutoff, early events, and later-step solver errors. Dash endpoint tests cover
  the Analysis availability states and CSV preview. A real AI-submitted DFN job
  exercises the Run button, log, results dashboard, and plot.
- The full Windows regression suite passed **593 tests** with 346 warnings.
  Most warnings were PyBaMM deprecations. Two existing ECM boundary cases
  emitted interpolant extrapolation warnings.
- The [CI matrix](../.github/workflows/tests.yml) exercises clean dependency
  resolution and installed-wheel smoke checks on Windows, Linux and macOS.
  The pack job exercises the optional dependencies separately. Linux, macOS,
  and Docker were outside the local verification run.

## Stage 2 recipe and parameter parity

- The existing selectors and admission use a common recipe policy. The
  requested model and canonical electrode pair determine the bundle, topology,
  research overlays, and degradation eligibility.
- Run and AI capture share material default transitions and lightweight request
  assembly. Physical preflight and execution build the same PyBaMM model and
  parameter values. Preflight checks setup. A queued job must still solve
  before it can produce results.
- A recipe-sourced ECM capacity is resolved from the chosen bundle. Explicit
  numeric capacities in older configurations and direct Python requests remain
  valid for ECM. Result and history provenance store both the submitted inputs
  and the effective recipe, model options, capacity, mesh, and parameter audit.
- The end-to-end parity regression submits the same configuration through Dash
  and the AI tool to real workers, and compares parameters, voltage, and
  capacity. Additional cases cover ECM chemistry changes, imported overrides,
  invalid bindings, and the Coin selection rule.
- The full Windows suite passed **599 tests**. A final focused run passed 58
  checks. The visible Dash component tree matched the Stage 1 wheel after
  excluding four new hidden stores and the page timestamp. All CSS files
  matched byte for byte.
- A fresh Windows wheel install passed `pip check`, served the app outside
  the source tree, and completed a DFN CCCV worker job with saved history.

See [module architecture](architecture.md) and the [parity regressions](../tests/test_recipe_parity.py).

## Stage 3 numerical and measured evidence

The DFN direct replay and conservation checks passed. The default CCCV
configuration exceeded its provisional numerical voltage and transition-time
limits. The stock Chen2020 recipe exceeded the 50 mV voltage RMSE screen on
all eight evaluation discharge traces. Refinement did not close that gap.
The default factory workflow remains outside the engineering qualification. See the
[Stage 3 benchmark](DFN_STAGE_3_BENCHMARK.md) for the numerical matrix,
measured recharge and discharge comparisons, runtime evidence, and
reproduction commands.

The opt-in [LG M50 DFN v1 profile](LG_M50_DFN_PROFILE.md) met the numerical
and Chen discharge screens. One CV-duration check narrowly missed its
target. The opt-in [LG M50 DFN v2 profile](LG_M50_DFN_V2_PROFILE.md) met
the 5 A, 25 °C discharge screens on three held-out Stanford cells using
separate characterization measurements. Both current LG M50 presets
met the runtime and memory budgets in the repeated CCCV runs. The factory
simulation defaults remain available as before.

## Stage 4 workstation verification

See the [installed-wheel, job recovery and AI evidence](STAGE_4_WORKSTATION_VERIFICATION.md)
and [workstation operations](LOCAL_OPERATIONS.md) for health, backup, restore
and rollback.
