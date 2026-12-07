# OpenBSA 0.2.0rc1 Windows engineering qualification

This release qualifies the opt-in `lg-m50-dfn-v2` profile for the electrical
response of an individually characterized LG Chem INR21700 M50 cell during
**5 A constant-current discharge at 25 °C**, from full equilibrium SOC to
a **2.5 V** terminal cutoff. Use the profile's documented characterization
procedure, a cylindrical 21 × 70 mm single-cell geometry and DFN without ageing.
The qualified characterization inputs are 4.8–4.95 Ah measured at C/20 and
25 °C, and 25–65 mΩ apparent resistance measured using the documented
1.625 A charge step. See [profile setup](LG_M50_DFN_V2_PROFILE.md#open-a-characterized-cell).

The existing factory DFN charging defaults and profile controls are preserved.
The qualification covers the specified discharge condition. Charge predictions,
temperature predictions, other currents and ambient temperatures, ageing,
packs and shared deployment each require separate qualification.

## Windows artifact

- Wheel — `openbsa-0.2.0rc1-py3-none-any.whl`
- SHA-256 — `43387d1e22b1cd6adb653703e822b8692c0d63084178920d0853456faed6e042`
- Qualified installation — Windows 11 x64, Python 3.12.10, PyBaMM 26.10.1.1,
  NumPy 2.4.6 and IDAKLU. Use the Windows dependency lock alongside the wheel.

From the directory containing the wheel and its dependency lock, create a clean
environment and check the wheel hash before installing.

```powershell
Get-FileHash -Algorithm SHA256 .\openbsa-0.2.0rc1-py3-none-any.whl
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -c .\windows-python312-lock.txt .\openbsa-0.2.0rc1-py3-none-any.whl
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\openbsa.exe --server --host 127.0.0.1 --port 8050
```

Use the [workstation operations guide](LOCAL_OPERATIONS.md) for backup,
trusted local history storage, and rollback. When installing offline, add
`--no-index --find-links` with the prepared dependency wheelhouse to the pip command.

For the optional pack feature, use `windows-python312-pack-lock.txt` in
place of the base lock and append `[pack]` to the quoted wheel path. Add
`--find-links .\optional-pack-dependency` to use the bundled Windows
wheel for the legacy `importlib` package required by lcapy 1.26. The
tested lcapy version uses Python's standard metadata API. Pip selected an
older lcapy without that dependency wheel, and that version failed at runtime
because current setuptools no longer supplies `pkg_resources`.

## Measured acceptance

Frozen calibration used Stanford cells k1, k2, and k4. Independent
C/20 workbooks supplied the capacity and resistance inputs for k3, k5,
and k6. The corresponding 5 A discharge workbooks stayed held out of fitting.
Both sets of workbooks were verified against their pinned SHA-256 checksums.
Each discharge went through the existing Dash import and Run callbacks and an
isolated worker from the verified wheel. The acceptance script scored the
saved PyBaMM solution from the correct session against the measured trace.
[Stanford dataset v2, Catenaro and Onori, CC BY 4.0](https://data.mendeley.com/datasets/kxsbr4x3j2/2)

| Held-out cell | Voltage RMSE | Usable capacity error | Cutoff-time error | Max voltage difference to refined solve |
| --- | ---: | ---: | ---: | ---: |
| k3 | 23.67 mV | 1.25% | 1.23% | 1.897 mV |
| k5 | 10.56 mV | 0.59% | 0.57% | 1.897 mV |
| k6 | 8.94 mV | 0.50% | 0.48% | 1.894 mV |
| Acceptance limit | 50 mV | 2% | 2% | 2 mV |

All three reached the 2.5 V cutoff and had over 99.97% evaluation time
coverage. The largest pointwise error against a measured trace was 133.2 mV
on k3. The 50 mV limit is an RMSE criterion. The separate numerical
reference used 85 mesh points per domain, `rtol=1e-7`, `atol=1e-9`, and
one-second reporting. The numerical conservation, integrated capacity, energy,
event time, current, and temperature consistency screens also passed.

## Workstation acceptance

The exact wheel passed a fresh offline installation and `pip check`. The
installed app served its assets and default DFN case outside the source
checkout. Chrome verified the default DFN CCCV selections, the single Run button
states, LG M50 v2 import, 5 A discharge, voltage and Capacity plotting, and
saved History after refresh. The workstation drill verified health recovery
after SQLite write contention, recovery of a queued job after abrupt restart,
and offline rollback and reinstall with history and provider settings retained.
The AI check used the existing deterministic local HTTP fixture and a real DFN
worker. Live provider/model qualification remains separate.
The Windows source regression suite passed 664 tests. A separate install of
the same release wheel with the optional pack dependencies passed `pip check`
and an eight-cell worker smoke run with balancing and both thermal options.
The installed differential DFN also produced an EIS sweep with the existing
frequency settings.

Use [the installed-wheel qualification script](../scripts/qualify_lg_m50_windows_wheel.py)
with the exact wheel and the checksummed Stanford workbook directories.
The release directory contains the frozen wheel, dependency lock, and reports.
