# LG M50 DFN v2

LG M50 DFN v2 is an opt-in profile for a characterized LG Chem INR21700
M50. Three held-out Stanford cells met the voltage RMSE, usable capacity
and cutoff-time screens for a 5 A discharge at 25 °C. The uncharacterized
factory workflow and the Chen-calibrated v1 preset remain available.

## Open a characterized cell

1. Select **Cylindrical**, **21 × 70 mm**, **DFN** and **CCCV** with
   Pack Simulation off.
2. Use **Open** or **Import Materials** in **Physical Parameters** to load
   [the Stanford k3 example](../examples/cell_profiles/lg_m50_dfn_v2_stanford_k3.json).
   For another cell, use that cell's two independently measured values
   in a copy of the file.
3. For the verified condition, select **Discharging**, clear **Charging**,
   and run at **5 A** and **25 °C**. The simulation begins at equilibrium
   full SOC and ends at **2.5 V**.

| JSON field | Measurement | Accepted range |
| --- | --- | ---: |
| `measured_capacity_ah` | Integrate the separate C/20 (0.25 A) discharge from a full charge to 2.5 V at 25 °C | 4.8–4.95 Ah |
| `measured_step_resistance_ohm` | Divide the voltage rise between the end of the initial rest and the first 1.625 A charge sample, about 1 s into charge, by that sample's measured current | 0.025–0.065 Ω |

The second reading is an apparent resistance for the source test protocol
and measurement setup. Sample timing, state of charge, and the fixture can
affect it. Use the documented test conditions for both measurements. Ranges
are checked on import, AI validation, and worker preparation. The existing
Save action retains the readings. The AI can use an open profile or
explicitly pass `profile_id: "lg-m50-dfn-v2"` with both measurements in
`parameters`. Preflight and result provenance include the values used.

The preset opens with 1.5 A CCCV charging selected, consistent with v1.
The 0.2.0rc2 Windows verification adds measured 25 °C CCCV timing and capacity
results for beginning-of-life M50T cells. See [the charge requalification](LG_M50_WINDOWS_CHARGE_QUALIFICATION.md#020rc2-requalification-at-25-c).
Other temperatures and discharge currents remain part of the profile's
exploratory range.

## Stanford measurements

Catenaro and Onori published the original Arbin workbooks for six LG M50
cells. Calibration uses the C/20 and 5 A curves for **k1, k2 and k4**. The
profile uses the separate C/20 workbooks for **k3, k5 and k6** only to obtain
the two input readings. Their 5 A traces are held out of fitting. The
characterization and 5 A workbooks are pinned by SHA-256. The benchmark
uses the recorded discharge time axis and integrates the sampled current
for measured Ah. It compares predictions at common times, requires at
least 98% time coverage, and separately checks the capacity, event time and
2.5 V termination. The 5 A workbooks include a preceding charge and
one-hour rest. The simulation starts at the full-SOC equilibrium state
as it does on a discharge-only run in the app.
[Stanford dataset v2](https://data.mendeley.com/datasets/kxsbr4x3j2/2) ·
[Data article and test procedure](https://pangea.stanford.edu/ERE/pdf/OnoriPDF/Journals/57.pdf)

The worker starts from Chen2020 and applies shared effective corrections
to the cathode OCP, diffusivity, exchange currents and heat transfer.
The measured Ah sets the per-cell electrode area scale. A shared mapping
of the measured step resistance sets the per-cell contact resistance.
Terminal measurements can constrain the electrical prediction without
uniquely identifying each physical quantity. The fitted heat transfer
coefficient was used in the electrical calibration. The study's
temperature signals were outside the fit and the verification here.

| Held-out cell | v1 voltage RMSE | v2 voltage RMSE | v2 usable Ah error | v2 cutoff-time error |
| --- | ---: | ---: | ---: | ---: |
| k3 | 78.1 mV | 23.7 mV | 1.25% | 1.23% |
| k5 | 53.3 mV | 10.6 mV | 0.59% | 0.57% |
| k6 | 180.4 mV | 8.9 mV | 0.50% | 0.48% |
| Screen | 50 mV | 50 mV | 2% | 2% |

![Measured and simulated Stanford holdout traces](benchmarks/lg-m50-dfn-v2/validation.png)

See the [per-cell evidence](benchmarks/lg-m50-dfn-v2/validation.json) for
the six complete results and numerical settings. The largest pointwise
voltage difference on a held-out trace was 133 mV. The held-out result is
specific to this dataset, conditioning and protocol. Cross-laboratory
transfer, uncharacterized cells, charge timing, thermal accuracy, ageing,
and pack accuracy remain outside this qualification.

## Numerical settings and result handling

The opt-in profiles keep IDAKLU's accepted time points and exact event
endpoints. They use 36 points per through-thickness domain, 55 per
particle radius, and relative and absolute tolerances of `1e-6` and
`1e-8`. V2 discharge above 5 A uses 72 points per radius for the early
voltage transient. Spatial fields are available at the reported time points.
Removing derived observation caches during extraction and history writes
keeps the full state available for later PyBaMM queries. Factory mesh,
solver and protocol settings stay as before.

The numerical checks use an 85-point reference in both directions with
tolerances of `1e-7` and `1e-9` and a 1-second reporting interval plus
early samples. They cover v2 CCCV charge, 5 A discharge for medium and high
resistance, and 7.5 A discharge at 28 °C. The v1 check repeats its five
original charge and discharge cases with the current settings. Screened
metrics include voltage, event timing, capacity and energy, final current,
peak model temperature, and conservation. Every numerical case passed.
The maximum voltage difference was 1.90 mV for v2 and 1.65 mV for v1
against the 2 mV screen.

Replaying the Chen history with the faster v1 settings kept all eight
held-out discharge traces within the existing limits. The legacy v1 CV
duration for Chen cell 04 remains about 5.11% high against the 5% screen.
V1's calibration coefficients were preserved.
[V1 measured replay](benchmarks/lg-m50-dfn-v2/validation-v1-recheck.json)

## Runtime and memory

The benchmarks use fresh workers on the same Windows 11 Ryzen 9 5900X
workstation as Stage 3. Timing starts at the Dash Run callback and stops
when the job reaches its terminal state. RSS is the sampled peak across
the worker process tree. Each new row uses six normal workers plus
separate profiling and cancellation runs. The nearest-rank p95 is the
observed maximum at this sample size. The benchmark excludes browser paint.

| Run | Median runtime | p95 runtime | p95 peak worker RSS |
| --- | ---: | ---: | ---: |
| Factory DFN CCCV rerun | 5.16 s | 6.21 s | 342 MiB |
| Original LG M50 v1 CCCV | 11.50 s | 14.97 s | 1,098 MiB |
| Current LG M50 v1 CCCV | 7.84 s | 8.87 s | 457 MiB |
| LG M50 v2 CCCV | 8.07 s | 9.19 s | 478 MiB |
| LG M50 v2, 5 A discharge | 6.19 s | 7.32 s | 378 MiB |

All current runs met the 10 s and 1 GiB budgets. V1 worker-result
JSON fell from 39.8 MB to 9.1 MB. The saved full-state solution fell from
284 MB to 116 MB. The existing plots, Capacity definition, diagnostics,
and saved-history reload continue to use PyBaMM data. Report and history
averages account for unequal sample spacing in adaptive runs.
[Original samples](benchmarks/lg-m50-dfn-v1/performance.json) ·
[Current v1 samples](benchmarks/lg-m50-dfn-v2/performance-v1-cccv.json) ·
[V2 CCCV samples](benchmarks/lg-m50-dfn-v2/performance-v2-cccv.json) ·
[V2 5 A discharge samples](benchmarks/lg-m50-dfn-v2/performance-v2-discharge.json) ·
[Factory DFN samples](benchmarks/lg-m50-dfn-v2/performance-factory.json)

## Reproduce the checks

Run these commands from the project directory in the activated OpenBSA
virtual environment. The science scripts download the publisher's
workbooks when missing. Cached files allow offline runs. Calibration writes
an output report. The runtime script drives the existing Open, Run, result
poll and plot callbacks and samples the new worker's process-tree RSS.

```powershell
python -m pip install -e ".[dev]" matplotlib psutil
python scripts/calibrate_lg_m50_v2.py --evaluate-released
python scripts/benchmark_lg_m50_v2.py
python scripts/benchmark_lg_m50.py --skip-numerics --output cache/lg-m50/v1-chen-recheck
python scripts/benchmark_dfn_performance.py --parameters examples/cell_profiles/lg_m50_dfn_v1.json --output cache/lg-m50/v1-after --repeats 6 --cancel-repeats 3
python scripts/benchmark_dfn_performance.py --parameters examples/cell_profiles/lg_m50_dfn_v2_stanford_k3.json --output cache/lg-m50/v2-after --repeats 6 --cancel-repeats 3
python scripts/benchmark_dfn_performance.py --parameters examples/cell_profiles/lg_m50_dfn_v2_stanford_k3.json --discharge-a 5 --output cache/lg-m50/v2-discharge --repeats 6 --cancel-repeats 3
python scripts/benchmark_dfn_performance.py --output cache/lg-m50/factory-after --repeats 6 --cancel-repeats 3
python -m pytest tests/test_lg_m50_profile.py tests/test_original_ui_contract.py tests/test_ai_job_lifecycle.py
```

[Profile admission](../modules/parameters/cell_profiles.py) ·
[PyBaMM overlay and mesh](../modules/simulations/lg_m50.py) ·
[Calibration script](../scripts/calibrate_lg_m50_v2.py) ·
[Frozen calibration check](benchmarks/lg-m50-dfn-v2/v2-fit.json) ·
[Measured and numerical benchmark](../scripts/benchmark_lg_m50_v2.py)
