# OpenBSA 0.2.0rc3 Windows workstation verification

The supported engineering scope is the opt-in LG M50 DFN v2 profile on a
trusted, single-user Windows workstation. The measured electrical checks cover
5 A discharge from full SOC to 2.5 V at 25 °C, and 1.5 A / 4.2 V / 50 mA CCCV
charge at 25 °C under the recorded beginning-of-life LG M50T test conditions.
The charging study used separate C/10 capacity and 1.5 A resistance proxies to
characterize each cell and initialized the model from measured resting voltage.
[Measured charge qualification](LG_M50_WINDOWS_CHARGE_QUALIFICATION.md) ·
[Measured discharge qualification](LG_M50_WINDOWS_RELEASE.md)

## Artifact and accuracy

The exact Windows-verified wheel is `openbsa-0.2.0rc3-py3-none-any.whl`, with
SHA-256 `686da6937f79132dc09db53fe593ae6f2f170ba392c1312559b91180a8ef03cb`.
A clean Windows 11 x64 environment with Python 3.12 and the locked dependencies
passed `pip check`. The qualification runs checked the installed package files
against the wheel.

All three Kirkaldy charge holdouts reached 4.2 V and 50 mA. Their measured
errors and numerical comparisons were identical to RC2. All three Stanford
discharge cases reproduced RC2's measured and numerical metrics exactly.
The charge model, mesh and solver tolerances are unchanged. Packaged browser
assets are byte-identical to RC2. These electrical results cover the two
protocols at the specified temperature and initial conditions.
The full Windows source regression suite passed 666 tests, including pack,
EIS, AI, persistence and UI contract coverage.

## Performance

The Run callback now writes the profile input snapshot without loading a
generic DFN parameter bundle. The worker resolves the characterized capacity
from the cell's electrode inventories. Saved solutions retain the full native
state and the model expressions. Compiled observation functions are rebuilt
on demand after reload.

The timed workflow starts at the Dash Run callback and ends when the worker's
terminal result is published. It uses the shipped characterized Stanford k3
preset, with a fresh worker for every run. The limits are 10 s p95 elapsed,
1 GiB peak worker RSS, and 2 s from the cancellation callback to process exit.
Instrumented solves and cancellation are measured separately from the
unmodified worker timing.

| Exact RC3 wheel on Windows | p50 | p95 | Limit |
| --- | ---: | ---: | ---: |
| Run to terminal, six fresh workers | 9.40 s | 9.61 s | 10 s |
| Peak worker process-tree RSS | 474 MiB | 490 MiB | 1 GiB |
| Cancellation to process exit, three runs | 0.071 s | 0.185 s | 2 s |

The six charge runs ranged from 9.30 to 9.61 s. The observed maximum is
the nearest-rank p95 at this sample size. These timings cover the shipped
charge-only preset on the test workstation. The saved full-state solution for
the measured preset dropped from about 184 MB to 140 MB.

```powershell
$wheel = 'dist/openbsa-0.2.0rc3-windows/openbsa-0.2.0rc3-py3-none-any.whl'
$preset = 'examples/cell_profiles/lg_m50_dfn_v2_stanford_k3.json'
python -I scripts/benchmark_dfn_performance.py --wheel $wheel --parameters $preset --output cache/lg-m50/performance-rc3 --repeats 6 --cancel-repeats 3
```

## Browser and recovery

Chrome exercised the installed wheel's original Run button, factory DFN CCCV
defaults, LG M50 import, amber running state, double-click cancellation, ready
reset, 50 mA completion, Voltage and Capacity plots, and saved History after
refresh. The installed-wheel workstation drill exercised job recovery and the
AI provider adapter with a deterministic local fixture. A separate Chrome run
used live llama.cpp b13023 with LFM2.5-8B-A1B-UD-Q4_K_M. The AI submitted a
factory DFN CCCV job, delivered app-verified results, and preserved History and
provider settings across refresh. Live-provider evidence applies to that pair.

The restore drill started on RC2, backed up its stopped cache, and reopened
the existing History solution in RC3. After adding an RC3 charge run, it saved
portable CSV exports of voltage, current and Capacity and archived the newer
cache. It restored RC2 with the pre-upgrade backup, then separately restored
the RC3 archive with RC3. Both restores recovered the session, provider
settings, job record, full PyBaMM solution, and a spatial diagnostic.
[Operator backup and rollback procedure](LOCAL_OPERATIONS.md#backup-restore-and-rollback)

The rollback verifier accepts separate Python environments containing the
previous and candidate wheels. It checks the installed packages against both
archives and runs in a new workspace. The evidence includes the portable CSV
checksums. It does not include session cookies or signing secrets.
[Rollback verifier](../scripts/verify_windows_profile_rollback.py)
