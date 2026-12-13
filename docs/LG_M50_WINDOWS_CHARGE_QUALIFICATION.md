# LG M50 v2 CCCV charge assessment at 25 °C

**Initial assessment.** The OpenBSA `0.2.0rc1` Windows wheel executed the requested
CCCV sequence correctly. The profile failed the measured timing criteria on
both reference cells. The engineering release scope remains 5 A discharge at
25 °C, as documented in [the Windows release record](LG_M50_WINDOWS_RELEASE.md).

## Wheel and measurements

- Wheel `openbsa-0.2.0rc1-py3-none-any.whl`, SHA-256
  `43387d1e22b1cd6adb653703e822b8692c0d63084178920d0853456faed6e042`.
  Installed package files matched the archive byte for byte before testing.
- Two independent LG M50T cells, D and E, from the beginning-of-life reference
  tests in experiment 5, rig 2, with a 25 °C base temperature setpoint. We scored
  the initial CCCV phases in the `BoL (slow)_04` records. The source method
  specifies 0.3 C to 4.2 V and a C/100 CV cutoff. [Published data](https://doi.org/10.5281/zenodo.10637534)
  · [Test method, section 2.4](https://doi.org/10.1016/j.jpowsour.2024.234185)
- The released profile expects C/20 capacity and resistance from a 1.625 A step.
  The available same-cell characterization used C/10 discharge capacity and the
  one-second voltage response to a 1.5 A step from the separate `BoL (slow)_01`
  records. D used 4.860 Ah and 29.01 mΩ. E used 4.865 Ah and 28.83 mΩ. These
  characterization proxies and the test rig's base cooling limit the scope of
  the comparison. The wheel kept its released model and thermal settings.
- The comparison initialized each run from the measured precharge rest voltage
  using the model's equilibrium SOC relation. D started at 2.9380 V (3.15%
  modeled SOC). E started at 2.9321 V (3.08% modeled SOC). The observed charge
  traces supplied the scoring data and the initial rest voltage. The model
  coefficients were frozen before scoring.

## Results

Each row gives measured → simulated values. The accuracy limits were 2% for
CC-to-CV transition time, 5% for time in CV, and 2% for total charge capacity.

| Cell | Time to 4.2 V | Time in CV | Last CV current | Total charge capacity |
| --- | ---: | ---: | ---: | ---: |
| D | 173.59 → 178.48 min (+2.82%) | 59.34 → 41.98 min (−29.26%) | 50.83 → 50.00 mA | 4.8271 → 4.7377 Ah (−1.85%) |
| E | 174.10 → 178.86 min (+2.73%) | 59.20 → 41.89 min (−29.24%) | 51.55 → 50.00 mA | 4.8369 → 4.7465 Ah (−1.87%) |

The last logged CV samples preceded the first zero-current rest sample by
0.074–0.078 s. Those samples give the measured endpoint resolution for the
nominal 50 mA cutoff. The source's cumulative charge agreed with independent
integration of the measured current within 0.001 Ah for each trace.

The installed Windows worker completed both runs with the 4.2 V and 50 mA
events and zero protocol warnings. Its saved native phases agreed with the
reported charge capacity within 0.002 Ah. An additional charge-only worker
check used the profile's automatic 0% initial SOC and reached both events,
delivering 4.8924 Ah.

The 85-point mesh and tighter solver tolerances (`rtol=1e-7`, `atol=1e-9`)
changed transition time by less than 0.6 s and time to cutoff within the CV
stage by less than 1.2 s. All numerical acceptance checks passed. The measured
timing error persisted at the finer resolution.

## Reproduce the assessment

From the Zenodo experiment 5 archive, extract the four 25 °C cell D and E
`BoL (slow)_01` and `_04` `.mpt` files from
`Raw Data/Performance Checks/BoL/Slow`. Put the files in one directory and use
an isolated Python 3.12 environment with the exact published wheel and locked
dependencies. The verifier checks both the wheel and measurement checksums.

```powershell
python -I scripts/qualify_lg_m50_charge_windows_wheel.py --wheel dist/openbsa-0.2.0rc1-windows/openbsa-0.2.0rc1-py3-none-any.whl --measurements cache/lg-m50/kirkaldy --output cache/lg-m50/charge-check
```

The script saves `qualification.json` and returns a nonzero exit code when
an acceptance limit is missed. Add `--plot` in an environment with Matplotlib
to save the measured and simulated CC voltage and CV current overlays.

## 0.2.0rc2 requalification at 25 C

The correction adds charge-direction effective particle diffusivities and a
smooth high-SOC cathode open-circuit potential correction to the existing
LG M50 v2 DFN. PyBaMM switches the constitutive laws with current direction.
It solves the same CC and CV controls and terminates the CV solution on the
original current event. Charge-enabled jobs use more negative-particle radial
points to resolve the steeper initial lithium gradient. Discharge-only and
equilibrium EIS jobs retain their meshes and equations. A combined run uses
the original discharge branch with the finer mesh and switches to the
corrected branch during charge.

The calibration used the terminal charge curves of experiment 5 cells D and E.
The fit scored the CC voltage trace, time at six CV current levels, both phase
endpoints, and charge capacity. The development check used experiment 4 cells
D and E. The frozen candidate was scored on **three additional cells from
experiment 1, rig 3**, distinct from both development cohorts. Use the same
`BoL (slow)_01` characterization and `_04` charge record selection described
above. Each run matched its cell's measured precharge rest voltage and used the
same separate C/10 and 1.5 A characterization proxies. The 25 °C result applies
to beginning-of-life M50T cells at 1.5 A / 4.2 V / 50 mA under these conditions.
The coefficients are effective parameters fitted to terminal measurements.
[Published data](https://doi.org/10.5281/zenodo.10637534)

| Holdout cell | Time to 4.2 V, measured → simulated | CV duration, measured → simulated | Charge capacity, measured → simulated |
| --- | ---: | ---: | ---: |
| D | 176.08 → 172.98 min | 56.66 → 57.98 min | 4.8648 → 4.7683 Ah |
| E | 174.92 → 172.32 min | 58.10 → 58.29 min | 4.8418 → 4.7559 Ah |
| F | 174.09 → 172.84 min | 61.17 → 58.21 min | 4.8483 → 4.7678 Ah |

All three runs reached the **4.2 V** and **50.00 mA** events without protocol
warnings and met the original 2% CC timing, 5% CV duration and 2% capacity
limits. The largest errors were 1.76%, 4.85% and 1.984%, respectively.
On these same three cells, `0.2.0rc1` missed CV duration by 26.24–31.53%.
The last logged current before zero-current rest was 50.29–51.61 mA. The CV
overlays and intermediate current crossing errors show residual taper-shape
error within the phase of up to about 3.1 minutes at the sampled current levels.
A finer 85-point mesh and tighter tolerances changed phase timings by less
than 2 s and CC voltage by less than 1 mV at the worker's native samples.
The worker also completed charge from automatic 0% SOC
and saved and reloaded a combined discharge/rest/CC/CV/rest result.

The Windows candidate reproduced the `0.2.0rc1` 5 A discharge metrics exactly
on Stanford k3, k5 and k6. Their voltage RMSEs were 23.67, 10.56 and 8.94 mV.
The release artifacts keep both wheels separately versioned. The candidate's
packaged UI assets and all other runtime files matched `0.2.0rc1` byte for byte
outside the three simulation modules and version constants.

Use the experiment 1 files from `Raw Data/Performance Checks/BoL/Slow` and
the SHA-256 in `dist/openbsa-0.2.0rc2-windows/SHA256SUMS.txt` to reproduce the
candidate check in an isolated environment.

```powershell
$wheel = 'dist/openbsa-0.2.0rc2-windows/openbsa-0.2.0rc2-py3-none-any.whl'
$sha = 'fb4589ede16146f066691d3c1c2ac84abe99ae4be7b9abf1a6ea07fae99616d8'
python -I scripts/qualify_lg_m50_charge_windows_wheel.py --wheel $wheel --expected-sha256 $sha --experiment 1 --measurements cache/lg-m50/kirkaldy-confirm --output cache/lg-m50/charge-check-rc2
```
