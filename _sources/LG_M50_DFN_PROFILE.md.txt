# LG M50 DFN v1

This page records the original v1 release benchmarks. Both opt-in profiles
now use the faster numerical and result pipeline. The
[LG M50 DFN v2 report](LG_M50_DFN_V2_PROFILE.md) covers the current settings,
the Stanford validation, and the new runtime measurements.

LG M50 DFN v1 is an opt-in calibration of the single-cell DFN for the
LG Chem INR21700 M50 near room temperature. It improves agreement with the
Chen study cells and meets the Stage 3 numerical screen in the benchmarked
cases. It remains a research profile. One recharge result narrowly missed
the CV-duration screen, and the independent Stanford cells exceeded the
discharge error limits. Stage 4 remains pending.

## Open the profile

1. Select **Cylindrical**, **21 × 70 mm**, **DFN**, and **CCCV**. Turn Pack
   Simulation off.
2. In **Physical Parameters**, use **Open** or **Import Materials** to load
   [lg_m50_dfn_v1.json](../examples/cell_profiles/lg_m50_dfn_v1.json).
3. Click **Run Simulation** for 1.5 A charging to 4.2 V followed by a
   4.2 V hold to 0.05 A. For discharge only, select **Discharging**, clear
   **Charging**, and enter 0.5–7.5 A. The profile starts at the full-charge
   state and stops at 2.5 V. The profile accepts 24–28 °C ambient and one cycle.
4. To replay the measured recharge sequence, select **Discharging**,
   **Rest**, and **Charging**, set discharge to **2.5 A**, and leave both rest
   times at **2 h**. With this profile, a combined run discharges first,
   rests, charges, and rests again. The factory CCCV order stays the same.
5. Use **Reset parameters** or open a regular parameter file when you want
   to leave the profile and edit the underlying material properties. A fresh
   workspace starts with the factory defaults as before.

The existing controls and result views are used throughout. The profile
reference is included in result provenance, saved history, and AI tool
context. A permitted AI run can also select `profile_id: "lg-m50-dfn-v1"`
explicitly. The worker rejects incompatible geometry, pack, ageing, model,
or physical-parameter changes while the profile is active. The file stored
by the existing Save action contains the profile reference and ambient
temperature. Exact protocol inputs are retained with a completed solution.
For combined runs, the protocol preview and reloaded history keep the same
discharge-first phase order as the worker.
The profile's 14-hour per-step ceiling accommodates the measured low-rate
discharge. Its voltage and current termination events still end each step
when the target is reached. The factory CCCV ceiling remains two hours.

## Calibration and numerical accuracy

The base bundle is PyBaMM Chen2020. The fitted quantities are a smooth
effective cathode open-circuit potential correction, electrode width,
solid diffusivity and exchange-current scales on both electrodes, and an
effective contact resistance. They were fit using only Chen cell 02 at four
discharge currents and the 1.5 A recharge sequence. The OCP correction is
zero at the source bundle's upper-SOC cathode stoichiometry. No measured
voltage trace is looked up at runtime. The resulting coefficients are
effective model parameters inferred from terminal data.

The profile uses 48 points in each through-thickness domain and 55 radial
points in each electrode particle, with IDAKLU relative tolerance `1e-6`
and absolute tolerance `1e-8`. It reports extra samples within the first
10 seconds of each phase and then uses a nominal 10-second spacing. For
validation it was compared to an 85-point reference in both directions,
tolerances `1e-7 / 1e-9` and nominal 1-second output with the same early
samples.

Across five numerical cases, the largest voltage difference was **1.70 mV**
against the **2 mV** screen. Phase duration, Ah/Wh, final current, peak
temperature and conservation checks also met the Stage 3 numerical limits.
The five cases include charging, 0.5 A and 5 A discharge, and 7.5 A
discharge at 24 °C and 28 °C. These are same-model convergence checks. The
temperature comparison does not validate the lumped temperature against
surface or core measurements. [Numerical and measured evidence](benchmarks/lg-m50-dfn-v1/validation.json)

## Measured check on held-out Chen cells

Cells 03 and 04 were held out from optimization. The replay used nominal
current and the mean chamber temperature for each discharge trace. Voltage
RMSE is time-weighted on common coverage, without warping either trace.
Usable Ah and cutoff time are independently scored against the measured
endpoints. All eight discharge traces passed the existing validation
screens. The largest usable Ah and cutoff-time errors were about **1.28%**.

| Discharge current | Stock Chen2020 voltage RMSE | LG M50 v1 voltage RMSE |
| --- | ---: | ---: |
| 0.5 A | 80.0–81.9 mV | 16.0–18.6 mV |
| 2.5 A | 83.7–84.9 mV | 14.7–15.9 mV |
| 5 A | 74.3–76.0 mV | 15.9–16.0 mV |
| 7.5 A | 65.2–66.9 mV | 19.9–20.2 mV |

The recharge used the preceding 2.5 A discharge and two-hour rest. Both
checks reached 4.2 V and 50 mA. The CC-to-CV transition was **36–77 s late**,
down from about **8–9 minutes late** with the stock bundle. Charge capacity
was **0.15–0.29% low**. CV-duration errors were **2.26%** on cell 03 and
**5.14%** on cell 04, where the 5% duration screen was missed by roughly
five seconds. Cells 02–04 are from the same published study, whose data also
informed the base bundle. [Chen et al. data and license](https://zenodo.org/records/4032561) · [Source paper](https://research.birmingham.ac.uk/en/publications/development-of-experimental-techniques-for-parameterization-of-mu/)

![Held-out LG M50 voltage traces and model predictions](benchmarks/lg-m50-dfn-v1/validation.png)

## Independent Stanford check

Six independently published LG M50 cells were checked at 5 A in a chamber
set to 25 °C. The original Arbin worksheets have a different precharge and
rest protocol. The replay starts from equilibrium full SOC and compares the
5 A discharge to 2.5 V. This tests transfer across cells, laboratory and
conditioning. Measured Ah comes from integrating the Arbin current samples.
The study's measured usable discharge was approximately
4.71–4.79 Ah. The profile delivered about 4.90 Ah. Voltage RMSE was
**53–192 mV** and cutoff time was **2.4–4.1% late**. All six missed the
prespecified 50 mV voltage, 2% capacity and 2% cutoff-time criteria.
A second replay used each cell's measured precharge-rest voltage,
1.625 A CCCV to 4.2 V and 50 mA, and a one-hour post-charge rest.
Voltage RMSE was still **51–189 mV**, and usable Ah error was **2.09–3.83%**.
These results leave batch-to-batch and cross-laboratory qualification open. A measured thermal
qualification and ageing or pack qualification are outside this profile.
[Stanford data and license](https://data.mendeley.com/datasets/kxsbr4x3j2/2) ·
[Stanford data article](https://doi.org/10.1016/j.dib.2021.106894)

## Runtime and compatibility

On the Windows 11 Ryzen 9 5900X workstation, six fresh worker runs of the
opt-in 1.5 A CCCV charge took **11.50 s median** and **14.97 s p95** from Run
to terminal job state. Peak worker process-tree RSS was about **1,098 MiB
at p95**. Both exceeded the Stage 3 budgets of 10 s and 1 GiB. The solver and
build took **3.83 s median**. Result extraction took **2.77 s median** and
history saving took **1.06 s median**. Three observed cancellations returned
and reaped the worker within **0.18 s**. The browser paint time was outside
this benchmark. [Runtime samples](benchmarks/lg-m50-dfn-v1/performance.json)

The 1,472 reported times generated about **39.8 MB** of worker-result JSON.
A saved PyBaMM solution occupied about **284 MB** on disk. The spatial outputs
and full history are retained. Future runtime work should target extraction
and result storage so numerical accuracy and the analysis features remain
available. The benchmark used the same supervisor and
result pipeline as the factory DFN, whose Stage 3 baseline was **5.11 s median**.
[Factory runtime baseline](DFN_STAGE_3_BENCHMARK.md#performance)

The factory defaults do not select the profile. The existing layout,
theme, colors, single Run button, saved results, plot definitions and
ordinary material/geometry workflow are preserved. The layout entry point,
styles, UI assets, simulation button and results-dashboard module match the
earlier package byte for byte. The full Windows suite passed 604 tests.
A final focused run passed 24 tests, including the new combined-protocol
history and preview checks, profile import and save, UI/AI/worker parity,
and the existing button, dashboard and Capacity plot contracts.

## Reproduce the checks

Use an activated OpenBSA virtual environment. The benchmark downloads the
original measurements when they are missing, verifies their publisher hashes,
and writes per-cell metrics and the comparison plot. The calibration script
records its fitted coefficients to a local output file and does not edit the
profile. The fitting rerun reproduced the released coefficients on the
tested workstation. Use `--evaluate-released` to score the frozen coefficients
directly on the fitting cell. Offline copies can be supplied with the scripts' data-directory
arguments. Store raw measurements in the cache.

```powershell
python -m pip install -e ".[dev]" matplotlib psutil
python scripts/calibrate_lg_m50.py
python scripts/calibrate_lg_m50.py --evaluate-released --output cache/lg-m50/released-fit.json
python scripts/benchmark_lg_m50.py
python scripts/benchmark_dfn_performance.py --parameters examples/cell_profiles/lg_m50_dfn_v1.json --output cache/lg-m50/runtime --repeats 6 --cancel-repeats 3
python -m pytest tests/test_lg_m50_profile.py
```

[Profile and scope](../modules/parameters/cell_profiles.py) ·
[PyBaMM overlay and numerical settings](../modules/simulations/lg_m50.py) ·
[Calibration evidence](benchmarks/lg-m50-dfn-v1/calibration.json) ·
[Measured and numerical results](benchmarks/lg-m50-dfn-v1/validation.json)
