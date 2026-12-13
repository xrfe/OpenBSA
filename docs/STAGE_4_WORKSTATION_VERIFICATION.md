# Stage 4 workstation verification

## Clean install

Built an OpenBSA wheel and installed it in a Python 3.12 virtual environment
from a local wheelhouse resolved with `constraints-tested.txt`. The installed
application ran outside the source checkout. The dependency check passed.
The process served the application, its bundled assets and the health probes.
The pinned Dash split-pane package is distributed as source, so use
`pip wheel` to build an offline wheelhouse.

Uninstalled the candidate, restored a stopped cache backup, installed
the pre-Stage 4 wheel, and then reinstalled the candidate. Both wheels
opened the same saved PyBaMM solution, found the exact completed job,
and retained signed session access and the configured AI model.
The comparison found 56 identical presentation, defaults, assets and
callback files across the two wheels.
[Installed release evidence](benchmarks/stage4-workstation/windows-wheel.json) ·
[Dependency inventory](benchmarks/stage4-workstation/environment.txt) ·
[Wheel hashes](benchmarks/stage4-workstation/SHA256SUMS)

## Job recovery

The installed-wheel drill forcibly stopped a disposable supervisor while one
worker was active and a second session's real DFN job was queued. The interrupted
worker's watchdog marked its job failed. The restarted supervisor picked up the
queued job and produced a saved PyBaMM result. Synthetic delay was injected
into the interrupted worker to make the crash reproducible. No real user data
was used. Tests also cover cancellation, timeouts, owner isolation, orphan
quarantine and restore, damaged history, and failed storage writes.

Liveness and readiness are separate. Readiness becomes unavailable under a
held SQLite write lock, during a simulated full-volume write, or after the
supervisor stops. Lifecycle records distinguish worker preparation, simulation,
publication and recovery without writing prompts, credentials or payloads.
[Backup, restore and log locations](LOCAL_OPERATIONS.md)

## AI-triggered DFN runs

The live local check used llama.cpp build b13023 with
LFM2.5-8B-A1B-UD-Q4_K_M. The ordinary chat prompt requested CCCV charging
with default settings. A real provider
tool call submitted the captured cylindrical Graphite/NMC DFN configuration
and OpenBSA verified its terminal job record. The charge used 2.5 A and
reached 4.2 V with 1.832 Ah transferred. The existing two-hour CV limit
ended the phase before the 50 mA current cutoff. This produced the expected
completion warning. In the final installed-wheel run, the CPU-based AI
conversation took 123 s end to end, including about 6 s in the worker.
The final app-verified result and provider response arrived successfully.
[Live local AI evidence](benchmarks/stage4-workstation/live-llama-cpp.json)

Chrome rendered the voltage and Capacity plot from the live AI job. The
single Run button showed its amber running state and disabled terminal
state. Reload returned to the welcome screen with a ready button and
cleared chat. The saved solution and provider setting were still available.
[Chrome evidence](benchmarks/stage4-workstation/chrome.json)

The installed-wheel HTTP fixture exercises validation, authorized submission,
the worker, the Run button, plot data and history while keeping provider
responses deterministic. Provider-adapter tests cover all five supported
protocols. Live qualification is specific to the llama.cpp/model pair above.
Ollama and all three cloud providers still need live model/tool checks.

## Reproduce

```powershell
python -m pip wheel --no-deps --no-build-isolation --wheel-dir dist .
python -m pip wheel --wheel-dir wheelhouse -c constraints-tested.txt (Get-ChildItem dist -Filter '*.whl').FullName
py -3.12 -m venv cache/stage4-venv
$python = 'cache/stage4-venv/Scripts/python.exe'
& $python -m pip install --no-index --find-links wheelhouse -c constraints-tested.txt (Get-ChildItem dist -Filter '*.whl').FullName
& $python -m pip check
& $python -I scripts/verify_workstation_wheel.py cache/stage4-replay
```

Use an empty wheel output directory and a new replay directory for each run. To run live inference, add
`--llama-url http://127.0.0.1:8080/v1 --model YOUR_MODEL_ID` with a local
llama.cpp server already running. To exercise uninstall and rollback, use
`--wheel` and `--rollback-wheel` with a disposable virtual environment and
set `OPENBSA_DISPOSABLE_VENV=1`. The browser verifier uses Playwright and a
locally installed Chrome or Edge. It starts with an isolated browser context.
[Installed-wheel check](../scripts/verify_workstation_wheel.py) ·
[Browser check](../scripts/verify_workstation_browser.py)

The repository's CI matrix runs the installed-wheel drill on Windows, Linux
and macOS and includes a Linux Compose recreation check. A Docker engine
and a Linux distribution were unavailable for this local workstation run.
Cross-platform evidence and the untested live providers remain open for
workstation release sign-off.

The Windows full suite passed 609 tests. The 53 affected tests passed again
after the readiness and streaming follow-up changes, including the new
missing-store and null-stream coverage.
