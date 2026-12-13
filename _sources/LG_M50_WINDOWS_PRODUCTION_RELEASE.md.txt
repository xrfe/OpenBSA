# OpenBSA 0.2.0 Windows production release

The engineering release covers the opt-in LG M50 DFN v2 profile on a trusted,
single-user Windows 11 x64 workstation with Python 3.12 and the supplied
dependency lock. The qualified scope is electrical output at 25 °C for one
characterized cylindrical cell.

| Protocol | Qualified condition |
| --- | --- |
| Discharge | 5 A from full equilibrium SOC to 2.5 V on three held-out Stanford LG M50 cells, with separate characterization using the documented C/20 capacity and 1.625 A resistance step. |
| CCCV charging | 1.5 A CC to 4.2 V, then CV to 50 mA, on three held-out beginning-of-life LG M50T cells. Initial SOC was aligned to measured precharge resting voltage. The separate characterization records used C/10 capacity and a 1.5 A resistance step as proxies for the profile's standard inputs. |

The default factory workflow and existing features remain available. The
qualification applies to the named profile, protocols, temperature and initial
conditions above. Other models, packs, ageing, EIS, thermal prediction accuracy
and shared hosting are outside this engineering scope.
[Kirkaldy charging data](https://doi.org/10.5281/zenodo.10637534) ·
[Stanford discharge data](https://doi.org/10.17632/kxsbr4x3j2.2)

## Install the Windows-verified wheel

Extract the release ZIP and set the bundle path in PowerShell from your chosen
working directory. The working directory owns `cache/` and `logs/`. Use a new
virtual environment and keep the application bound to localhost. Dependency
installation uses your configured Python package index or a prepopulated cache.

```powershell
$release = 'C:\path\to\openbsa-0.2.0-windows'
py -3.12 -m venv .venv
$python = '.\.venv\Scripts\python.exe'
$wheel = Join-Path $release 'openbsa-0.2.0-py3-none-any.whl'
$expected = ((Get-Content (Join-Path $release 'SHA256SUMS.txt') |
    Where-Object { $_ -like '*  openbsa-0.2.0-py3-none-any.whl' }) -split '\s+')[0]
if ((Get-FileHash $wheel -Algorithm SHA256).Hash -ne $expected) { throw 'Wheel checksum mismatch' }
& $python -m pip install -r (Join-Path $release 'windows-python312-lock.txt') $wheel
& $python -m pip check
$env:PYBAMM_DISABLE_TELEMETRY = 'true'
.\.venv\Scripts\openbsa.exe --server --host 127.0.0.1 --port 8050
```

Open `http://127.0.0.1:8050` in your browser.

Select **Cylindrical**, **21 × 70 mm**, **DFN** and **CCCV**, with Pack Simulation
off. Open the included `lg_m50_dfn_v2_stanford_k3.json` example through
**Import Materials** in **Physical Parameters**. The example selects the profile
and its 1.5 A charging protocol. For the qualified discharge condition, select
**Discharging** only and set 5 A. Keep the ambient temperature at 25 °C.

For another LG M50 cell, enter that cell's own readings in a copy of the example.
Set `measured_capacity_ah` to the integrated capacity of a separate C/20 (0.25 A)
discharge from full charge to 2.5 V at 25 °C. Set `measured_step_resistance_ohm`
to the voltage increase from the end of rest to the first 1.625 A charge sample
(about 1 s after the step), divided by that sample's measured current. The profile
accepts 4.8–4.95 Ah and 0.025–0.065 Ω. The recorded M50T charge comparison used
the separate characterization and starting conditions described above.

## Upgrade and rollback

Stop the application and its workers, then back up the complete `cache/`
directory, including `session.secret`, the jobs database, and the session
directories. Keep the prior wheel and dependency lock with that backup.
Preserve the browser session cookie and any externally configured signing key.
API keys entered through the settings dialog are re-entered after restart.

For rollback, first export any new results you need as CSV. Stop the app,
archive the current cache with its wheel, then restore the pre-upgrade cache
to the original working-directory path. Start the prior wheel in a fresh
environment with its matching dependencies, check `/health/ready`, and reopen
a saved solution from History. Restore the newer archive with its matching
wheel to recover the full PyBaMM state of newer results. Keep backups private.

## Release verification

The release bundle contains the exact wheel, a locked Windows dependency list,
qualification records, browser and rollback reports, a performance report and
SHA-256 checksums. The release was promoted from RC3 with a version change.
Scientific model code, meshes, solver settings, default controls and browser
assets are identical to the verified candidate.

The final wheel SHA-256 is
`71dd104a87cf7fbab8185ce1df725b434b71b95c5ad880101c33324d9abd73fa`.

### Verified on the final wheel

- CCCV on all three held-out cells reached 4.2 V and the 50 mA cutoff. The maximum errors were 1.76% in CC duration, 4.85% in CV duration, and 1.98% in charge capacity.
- At 5 A, voltage RMSE was 8.9–23.7 mV across the three Stanford holdouts. Charge and discharge results and numerical comparisons reproduced RC3.
- For the six isolated Windows CCCV runs from 0% SOC, submit-to-terminal p95 was 9.63 s and peak worker RSS p95 was 490 MiB. Cancel-to-process-exit p95 was 0.10 s.
- The clean install, workstation recovery, Chrome profile and AI job checks, and version-matched backup/restore and rollback passed. All 666 regression tests passed.
- Both the deterministic fixture and a local llama.cpp model submitted a DFN job in Chrome. With the local model at an 8,192-token context, the provider rejected the final narrative request. The verified job status, plot and saved results were available.
