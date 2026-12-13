# OpenBSA

**Open Battery Simulation Agent** is an open-source desktop-workstation tool for simulating lithium-ion cells in a web browser. Configure a cell and cycling protocol, run a PyBaMM-based simulation, then inspect the voltage, current, capacity, temperature, or ageing results in interactive plots. The optional AI assistant can interpret results and submit bounded simulation jobs with your permission.

<img width="2050" height="1488" alt="image" src="https://github.com/user-attachments/assets/6a0008ce-371e-4e4e-a4bd-8683e8f957ae" />

> **Project status:** OpenBSA is under active development. A successful numerical solve does not establish accuracy for a particular physical cell. Review [scientific scope and limitations](docs/SCIENTIFIC_SCOPE.md) before using results for engineering decisions.
<img width="2050" height="1488" alt="image" src="https://github.com/user-attachments/assets/a73fd392-3f1f-4fcb-83a7-b60c841fa7e5" />

## Result dashboard

![OpenBSA interface with the cell and protocol controls on the left and the results dashboard and optional AI panel on the right](https://github.com/xrfe/OpenBSA/blob/main/screenshots/pack-demo-dashboard.png)

*Example results dashboard after a composite-cell demo run.*

The measured Windows engineering qualification covers the opt-in **LG M50 DFN v2** profile at **25 °C** for **5 A discharge** and **1.5 A CCCV charging**. The factory example and other research workflows have their own verification scope. [Windows qualification and measured evidence](docs/LG_M50_WINDOWS_PRODUCTION_RELEASE.md) · [Scientific scope and limitations](docs/SCIENTIFIC_SCOPE.md)

## Contents

- [Install and run](#install-and-run)
- [Run your first simulation](#run-your-first-simulation)
- [Using the application](#using-the-application)
- [Features](#features)
- [AI providers and local models](#ai-providers-and-local-models)
- [Architecture](#architecture)
- [Data, privacy, and security](#data-privacy-and-security)
- [Configuration](#configuration)
- [Development and tests](#development-and-tests)
- [Documentation](#documentation)
- [Troubleshooting](#troubleshooting)
- [License](#license)

## Install and run

Use **64-bit Python 3.12** for the steps below. The package metadata permits Python 3.10–3.12. The documented engineering release was verified on Windows 11 x64 with Python 3.12. For a source install, clone the repository or use **Code → Download ZIP** on GitHub and extract it. Run the commands from the folder containing `pyproject.toml`. Package installation needs access to a Python package index or a populated wheel cache. Manual simulation needs no AI service or API key.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c constraints-tested.txt .
.\.venv\Scripts\python.exe -m pip check
$env:PYBAMM_DISABLE_TELEMETRY = 'true'
.\.venv\Scripts\openbsa.exe --server --host 127.0.0.1 --port 8050
```

### macOS or Linux

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -c constraints-tested.txt .
.venv/bin/python -m pip check
export PYBAMM_DISABLE_TELEMETRY=true
.venv/bin/openbsa --server --host 127.0.0.1 --port 8050
```

Open [http://127.0.0.1:8050](http://127.0.0.1:8050) in a browser. Stop the server with `Ctrl+C`. The installed command supports `--version`. The environment setting in both examples opts out of PyBaMM telemetry. If you have the Windows engineering bundle, follow its checksum verification and locked dependency instructions. [Windows bundle installation](docs/LG_M50_WINDOWS_PRODUCTION_RELEASE.md#install-the-windows-verified-wheel)

### Optional pack dependencies

Stop the app and rerun the install command with `".[pack]"` in place of the final `.`. On Windows PowerShell, use the following commands.

```powershell
.\.venv\Scripts\python.exe -m pip install -c constraints-tested.txt ".[pack]"
.\.venv\Scripts\python.exe -m pip check
```

Restart OpenBSA to use the pack controls. Keep the server bound to localhost for single-user use. [Pack setup and limitations](docs/PACK_IMPLEMENTATION.md)

## Run your first simulation

1. Start with a fresh workspace. In **Cell Geometry**, keep **Cylindrical** (21 × 70 mm) and leave **Pack Simulation** off. In **Battery Model**, keep **DFN** (Doyle–Fuller–Newman). In **Physical Parameters**, keep the default graphite anode and NMC cathode.
2. In **Cycling Protocols**, keep the **CCCV** charging example and one cycle. The default charges at **2.5 A** to **4.2 V**, then holds the voltage while the current tapers toward **0.05 A**. Each charging step has a **2 h** simulated time limit.
3. Select **Run Simulation** and wait for the job to finish. Double-click the running button if you need to cancel your job. If the job completes with a warning, read the termination details in **Log Info**. For this example, the CV step can hit its time limit before reaching the 50 mA cutoff.
4. Open **Results → Cell Performance**, select **Voltage**, **Current**, and **Capacity**, then click **Plot**. Use **Export** to download the selected data. Result current is positive during discharge. The **Capacity** curve shows the absolute value of PyBaMM’s signed capacity state in ampere-hours, so it can rise on charge and fall on discharge.
5. Use **History Solutions** to reselect saved runs. Refreshing the page starts a fresh workspace, with saved solutions and provider settings still available in the same browser session.

## Using the application

| To run | Setup in the app |
| --- | --- |
| Charge and discharge cycling | Under **Cycling Protocols → CCCV**, select Charging and Discharging and optionally Rest. Set the currents, voltage limits, current cutoff, and **Number of Cycles**. Review phase termination in the results to see whether each requested cutoff was reached. |
| Pulse, GITT, or a custom load | Choose the protocol in **Cycling Protocols**. Custom CSV supports CC, CV and Rest steps or a piecewise-constant current profile. The CSV uses hours, amperes, and volts, with positive input current for charging. [CSV formats and examples](docs/SCIENTIFIC_SCOPE.md#protocol-units-and-bounds) |
| A different material recipe or coin half-cell | Select the model and geometry required by the recipe, then choose materials or use **Physical Parameters → Import Materials**. The supplied demos specify their expected geometry and model. [Demo presets](examples/demo_presets/README.md) · [Coin half-cells](docs/COIN_HALF_CELL.md) |
| Ageing over multiple cycles | Start with a compatible preset such as [Gr/Si–NMC ageing](examples/demo_presets/composite_nmc_ageing.json). Follow its geometry and model requirements and set **Number of Cycles** after importing it. Enable the mechanisms supported by that recipe and select degradation outputs under **Results**. [Ageing mechanisms and assumptions](docs/MODULAR_DEGRADATION.md) |
| Nyquist or Bode impedance | Run a supported fresh full-cell DFN configuration. In **Results → EIS settings**, enter one or more SOC values as percentages (for example, `20, 50, 80`) and frequency limits in Hz. The defaults are 50% SOC and 0.01 Hz–10 kHz. Select **EIS Nyquist** or **EIS Bode**, then **Export** to save SOC, frequency, and real and signed imaginary impedance for every plotted sweep. [EIS scope](docs/SCIENTIFIC_SCOPE.md#differential-dfn-and-impedance) |
| A small cell pack | Install the pack extra, turn on **Pack Simulation**, and use a supported SPM or SPMe Graphite/NMC configuration of up to eight cells. The CCCV current and cutoff fields use pack amperes, and the voltage target is per series group. Passive balancing, cell-to-cell heat transfer, and interconnect heating are opt-in. [Pack setup and limits](docs/PACK_IMPLEMENTATION.md) |
| The characterized LG M50 example | Select **Cylindrical**, **21 × 70 mm**, **DFN**, and **CCCV**, then use **Import Materials** to open the [Stanford K3 example](examples/cell_profiles/lg_m50_dfn_v2_stanford_k3.json). Follow the qualification record for the precise charge and discharge conditions and per-cell characterization inputs. [Qualified conditions](docs/LG_M50_WINDOWS_PRODUCTION_RELEASE.md) |

With the initial SOC unspecified, a charge-first protocol starts from 0% and a discharge-first protocol starts from 100%. Record the effective initial SOC and material recipe when comparing runs. [Chemistry and initial state](docs/SCIENTIFIC_SCOPE.md#chemistry-and-initial-state)

## Features

### Battery setup and simulation

- Select cylindrical, prismatic, pouch, or coin geometry and configure cell dimensions and parameters.
- Choose supported electrochemical models: DFN, SPMe, SPM, or ECM. The default model is DFN.
- Full-cell DFN uses differential surface form for double-layer physics. Use **EIS Nyquist** or **EIS Bode** in **Results** to inspect the modeled impedance of a fresh full cell. [EIS scope](docs/SCIENTIFIC_SCOPE.md#differential-dfn-and-impedance)
- Select supported anode/cathode material combinations and configure supported degradation features.
- Configure CCCV charging, pulse, GITT, or custom protocols. Custom step and drive-cycle CSV formats are documented in [scientific scope](docs/SCIENTIFIC_SCOPE.md).
- Run simulations in isolated worker processes with job status, cancellation, timeout handling, and session ownership.
- Use interactive plots, measured result summaries, model capability comparison, and result exports.
- Run one-at-a-time cathode sensitivity from a completed single-cycle electrochemical full-cell run. Compare voltage, capacity, and temperature across the PyBaMM reruns.
- Open **Battery Model → Parameter Sensitivity → Batch Studies** to sweep ambient temperature, charge or discharge current, and starting SOC. A study captures the current workspace and runs up to 12 combinations. Pause takes effect after the active case, and **Resume Study** continues saved cases after a refresh or server interruption. Compare completed runs and export the summary CSV or configuration manifest from the study dialog.
- Compare a completed result with measured CSV data in **Model Validation**. The selected test shows its required column names and units. Use matching test conditions and a one-SOC sweep for impedance.
- Open **Battery Model → Model Validation → Parameter Fitting** to fit one bounded parameter from an editable fresh full-cell model. Upload independent calibration and validation CSVs with `Time [s]`, `Current [A]` (positive discharge) and `Voltage [V]`, and specify ambient temperature and initial SOC for each trace. Use piecewise-constant current tests within the model's voltage range. The report shows baseline and fitted voltage errors on each dataset and includes the fitted override. Applying that override is a separate configuration change.
  - For an LG M50 research fit, select cylindrical DFN and use **Physical Parameters → Import Materials** to load [the editable Chen2020 starting point](examples/parameter_fitting/lg_m50_chen2020.json). Blank fields retain the recipe's electrode inventories, separator density and electrolyte functions. Check the resolved capacity in the report before interpreting a fit. The generic Graphite/NMC controls describe a different cell.
  - For a delayed first sample, add an optional `Step Time [s]` column giving elapsed time since the applied current began. Use a continuous clock over the whole segment. Otherwise, the first timestamp defines time zero. The fitter replays time-weighted current within each hold and scores only the measured interval.
  - For a joint fit, put [parameters.csv](examples/parameter_fitting/parameters.csv) beside your calibration CSVs. Select them together using **Choose Calibration CSV** and leave the single-parameter controls blank. Use the exact header `field,lower,upper` and one row per parameter. Supported fields are `an_i_ref`, `ca_i_ref` (A/m²), `an_D_eff`, `ca_D_eff` (m²/s) or, for ECM, `ecm_r0`, `ecm_r1` (Ω) and `ecm_c1` (F). The example bounds are for research and do not alter the qualified profile.
  - Select one to four measured traces per group in a single selection. Choose separate experiments for **Validation holdout**. For different conditions across files, add constant columns `Temperature [C]` (ambient) and `SOC [%]` (initial) to each file. These override the corresponding group inputs. Duplicate numeric traces are rejected. Keep overlapping windows of the same recording out of validation.
  - One parameter uses a bounded scalar search. Multiple parameters use bounded trust-region least squares in log space starting from the cell values clipped to bounds. Every calibration trace contributes equally to the mean of time-weighted squared voltage errors. Validation runs after fitting. Download the JSON for individual errors, predictions, bounds, trials and fitted overrides. This local search can reach a bound or a local minimum. Large studies may exceed the configured worker timeout.
  - To try another optimizer, add a fourth column named `method` to `parameters.csv`. Use the same value on every row. Omit the column or use `default` for the original search. Choose [multistart](examples/parameter_fitting/multistart/parameters.csv) for three bounded least-squares searches or [differential_evolution](examples/parameter_fitting/differential_evolution/parameters.csv) for a population search. Both work with one to four parameters and use seed 42. Check the downloaded report for the method and any budget warnings.
  - Multistart runs the original starting point with up to 12 objective evaluations and two reflected starts in log space with up to five each, plus numerical derivative evaluations. Differential evolution includes the original starting point, uses a population of at least five (three times the parameter count) and runs up to six generations without polishing. Both return the best feasible calibration trial. A budget warning means convergence was not established. Compare individual validation traces before applying any overrides.
  - For [hybrid fitting](examples/parameter_fitting/hybrid/parameters.csv), use `hybrid` on every row. It starts with the same seeded differential evolution search, then refines the best feasible trial using bounded least squares for up to seven objective evaluations plus derivative probes. The best calibration trial across both stages is retained. The downloaded JSON lists each stage's convergence, cumulative best values, calibration error and count of new unique trials under `stages`.
  - Hybrid reports include `identifiability` computed before validation using only calibration traces. The worker perturbs each frozen log parameter by ±0.005 within bounds. These diagnostic evaluations add runtime and do not compete for the best fit. Sensitivity norms describe the weighted RMS voltage response per unit change in log parameter. Multiply by about 0.01 for a local estimate of the voltage change from a 1% parameter increase.
  - The report includes singular values, numerical rank and the condition number of the weighted residual Jacobian. Local parameter correlations use the normalized inverse of its Gram matrix, with rows and columns ordered by `fields`. Rank deficiency makes the inverse unavailable. A condition number ≥100 or absolute correlation ≥0.95 triggers a screening warning. These are heuristics. Local full rank alone cannot establish global uniqueness or physical accuracy. Independent experiments remain essential.
  - For complete discharge and CCCV fitting, follow the [multi-objective CSV guide](examples/parameter_fitting/events.md). The existing calibration and holdout buttons accept up to four independent experiments per group.
- Use **Export Config** to save the model, geometry, material controls, and protocol for reimport through **Import Materials**. Qualified cell profiles save their calibration reference and supported measurements.
- Export nominal cell or pack envelopes using **Export CAD**. Curved STEP and STL surfaces are faceted. The geometry and pack calculators provide screening estimates.
- Configure supported battery pack simulations when the optional pack dependencies are installed.

Supported combinations depend on the model, chemistry, geometry, and protocol. Unsupported combinations are intended to fail validation instead of silently substituting a different physical model. See [scientific scope](docs/SCIENTIFIC_SCOPE.md), [coin half-cell behavior](docs/COIN_HALF_CELL.md), and [degradation assumptions](docs/MODULAR_DEGRADATION.md).

### AI assistant

- Use local **Ollama** or **llama.cpp** servers, or the cloud **OpenAI**, **Claude**, and **Gemini** APIs.
- Discover provider models from the AI settings dialog; connection settings are saved as provider-specific profiles.
- Use the assistant for battery questions, configuration review, validation, and measured-result summaries.
- Select chat-only, inspect-and-validate, or bounded-run permissions in the assistant's skills/tools settings.
- Enable optional scientific workflow instructions for model selection, numerical verification, and measured-data comparison.
- View streamed responses where supported and render inline/display math with MathJax.

AI simulation execution is subject to explicit tool mode, run count, provider-round, time, and cycle limits. The AI uses the same validation, job queue, worker, and result pipeline as UI-submitted runs. It cannot execute arbitrary Python or shell commands. Details and provider-specific caveats are in [AI providers and skills](docs/AI_PROVIDERS_AND_SKILLS.md).

## AI providers and local models

Open **AI Battery Expert → Settings** (gear icon) and choose a provider. Enter its endpoint or API key, click **Test connection / list models**, choose a model, and click **Apply settings**. You can also enter the exact model ID.

### Ollama (local)

1. Install Ollama and start it. If it is installed as a CLI and the service is stopped, run `ollama serve` in a separate terminal. The default endpoint is `http://127.0.0.1:11434`. [Ollama installers](https://ollama.com/download)
2. Download a model. For example:

   ```bash
   ollama pull qwen3:1.7b
   ```

3. In OpenBSA’s AI settings, select **Ollama** and enter that endpoint. List the models, choose `qwen3:1.7b` or another installed model’s exact tag, and apply. [Example model details](https://ollama.com/library/qwen3:1.7b)

### llama.cpp (local GGUF model)

Install a llama.cpp build with `llama-server` and download a compatible instruct/chat GGUF from its publisher. Check the model’s license and tool-calling support. Replace the sample model path before running the command. [llama.cpp installation and server options](https://github.com/ggml-org/llama.cpp/tree/master/tools/server)

```bash
llama-server --model "/path/to/model.gguf" --host 127.0.0.1 --port 8080 --ctx-size 8192 --jinja
```

On Windows PowerShell, run the executable from its directory.

```powershell
.\llama-server.exe --model "D:\Models\model.gguf" --host 127.0.0.1 --port 8080 --ctx-size 8192 --jinja
```

In AI settings choose **llama.cpp**, enter `http://127.0.0.1:8080/v1`, and select the model ID advertised by the server. If the server requires a key, enter it in its provider key field. For simulation tools, use a model and chat template that support structured tool calls.

### Run a simulation from chat

In AI settings, open **Skills & tools → Tool permissions**, select **Allow bounded simulation runs**, and click **Apply settings**. Ask “Run the current CCCV configuration and summarize the verified result.” Follow the action trace and the main **Run Simulation** button, then plot the result the same way as a manual run. Use **Inspect and validate** permissions when you only want configuration review or result analysis. [AI permissions and limits](docs/AI_PROVIDERS_AND_SKILLS.md)

### Cloud providers

OpenAI, Claude, and Gemini require an account/API key with access to a compatible model. Enter the key in the AI settings dialog, select a model, and explicitly enable the cloud sharing consent before using that provider. Keys entered in the dialog are held in server memory for the browser session; environment variables are also supported:

| Provider | Environment variable |
| --- | --- |
| OpenAI | `OPENAI_API_KEY` |
| Claude | `ANTHROPIC_API_KEY` |
| Gemini | `GEMINI_API_KEY` |

Cloud providers receive messages and enabled skill instructions. If context sharing is enabled, they can also receive the captured configuration and measured selected-result summaries. Review [AI provider data handling](docs/AI_PROVIDERS_AND_SKILLS.md) before enabling cloud use. Never put API keys in chat, source files, or skill Markdown.

### Provider summary

| Provider | Where inference runs | Default endpoint |
| --- | --- | --- |
| Ollama | Local Ollama service | `http://127.0.0.1:11434` |
| llama.cpp | Local llama.cpp server | `http://127.0.0.1:8080/v1` |
| OpenAI | OpenAI API | Official endpoint configured by the app |
| Claude | Anthropic API | Official endpoint configured by the app |
| Gemini | Google API | Official endpoint configured by the app |

## Architecture

OpenBSA uses module folders as ownership boundaries. The metadata registry describes controls, model capabilities, compatibility, parameters, and result sources; it does not dynamically load arbitrary third-party plugins. The application service depends on interfaces, while a composition root wires concrete Dash, queue, persistence, and PyBaMM adapters.

```text
Dash callbacks ─┐
AI tool adapter ─┼─> composition root ─> application use cases ─> core ports
job worker ─────┘                                            └─> PyBaMM/queue adapters
```

Key directories:

| Path | Responsibility |
| --- | --- |
| `modules/core/` | Framework-independent interfaces and immutable feature descriptions |
| `modules/application/` | Simulation validation, submission, and execution use cases |
| `modules/geometry/` | Geometry feature declarations and calculations |
| `modules/models/` | Model capabilities and degradation feature declarations |
| `modules/parameters/` | Parameter contracts, material policies, defaults, and mappings |
| `modules/protocols/` | Protocol contracts, generation, and parsing |
| `modules/simulations/` | Simulation contracts, preflight, PyBaMM, pack, and degradation adapters |
| `modules/results/` | Canonical result contract, units, summaries, history, and exports |
| `modules/callbacks/` | Dash event wiring and UI job lifecycle |
| `modules/ai_chat/` | Provider adapters, permissions, chat lifecycle, and tools |
| `modules/visualizations/` | Plot and dashboard presentation |
| `modules/catalog.py`, `modules/composition.py` | Metadata assembly and infrastructure wiring |

For module contracts, dependency direction, extension guidance, and sources of truth, see [modules/README.md](modules/README.md). UI layout/theme and AI permission enforcement are kept outside the feature metadata registry.

## Data, privacy, and security

- The default server listens on localhost for a single trusted user on a local workstation.
- Simulation jobs, session data, history, and logs are written under the working directory, primarily `cache/` and `logs/`. Keep a stable `SECRET_KEY` if signed browser sessions must persist across restarts; secure the cache directory accordingly.
- Local provider requests go to the configured local model server. Cloud providers receive data as described above and in [AI providers and skills](docs/AI_PROVIDERS_AND_SKILLS.md).
- Provider secrets entered in the UI are held in server memory for that browser session and are not stored in browser storage or simulation configurations. Restarting the app clears UI-entered keys. Environment-provided keys remain available to the process.
- AI skills are bounded instruction files, not executable plugins. They cannot run shell/Python code or grant tool permissions.
- When sharing a reproducible example or contributing to the repository, use a sanitized preset and keep API keys, `cache/`, and `logs/` private.

## Configuration

Pass `--host` and `--port` to the `openbsa` command for listener settings. Set the following environment variables in the shell before starting OpenBSA. Configure AI endpoints and models in the AI settings dialog.

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Optional private signing key. The app generates a key in the local data directory if this is unset. |
| `OPENBSA_MAX_JOBS` | Concurrent simulation worker limit (default 2) |
| `OPENBSA_MAX_QUEUED_JOBS` | Maximum queued jobs (default 10) |
| `OPENBSA_JOB_TIMEOUT` | Job timeout in seconds (default 300) |
| `OPENBSA_JOB_RETENTION_DAYS` | Optional terminal job retention. Unset or zero disables expiry. |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` | Optional cloud provider credentials |
| `LLAMA_CPP_API_KEY`, `OLLAMA_API_KEY` | Optional local server credentials |

[Local operations, backup, and recovery](docs/LOCAL_OPERATIONS.md)

## Development and tests

Use the Python executable from your virtual environment. From the project directory, install the editable development package and run the suite.

```bash
python -m pip install -c constraints-tested.txt -e ".[dev,pack]"
python -m pip check
python -m pytest --tb=short -p no:cacheprovider
```

Solver and integration checks run real PyBaMM simulations and take longer than unit tests. For a focused UI and AI check, run `python -m pytest tests/test_original_ui_contract.py tests/test_ai_job_lifecycle.py`. Report issues with the app version, operating system, Python version, geometry, model, material recipe, protocol, and relevant log excerpt. Keep API keys and private data out of shared screenshots and logs. [CI workflow](.github/workflows/tests.yml)

When adding a feature, declare its metadata in the owning module, implement it behind the appropriate domain/engine interface, and update only the relevant projections and explicit AI permissions. New physics or chemistry also needs independent scientific verification; registration alone is not validation. See [modules/README.md](modules/README.md#extending-a-feature).

## Documentation

- [Examples and demo presets](examples/demo_presets/README.md)
- [Module architecture and extension guide](modules/README.md)
- [AI providers, permissions, and skills](docs/AI_PROVIDERS_AND_SKILLS.md)
- [Local operations, jobs, storage, and recovery](docs/LOCAL_OPERATIONS.md)
- [Scientific scope and verification status](docs/SCIENTIFIC_SCOPE.md)
- [Workstation release qualification](docs/WORKSTATION_RELEASE_SCOPE.md)
- [LG M50 DFN v2 Stanford validation and runtime](docs/LG_M50_DFN_V2_PROFILE.md)
- [LG M50 DFN v1 Chen validation](docs/LG_M50_DFN_PROFILE.md)
- [Coin half-cell model and limitations](docs/COIN_HALF_CELL.md)
- [Degradation assumptions](docs/MODULAR_DEGRADATION.md)
- [PyBaMM parameter map](docs/P2D_PARAMETER_MAP.md)
- [UI performance notes](docs/UI_PERFORMANCE.md)
- [Changelog](CHANGELOG.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)

## Troubleshooting

**The web page does not open.** Confirm the server is running and use the host and port printed at startup. If 8050 is in use, pass a different `--port`. For a running server, open `/health/ready` on the same host and port to check readiness.

**Python or PyBaMM installation fails.** Check the virtual environment’s Python version with `--version`, then retry with 64-bit Python 3.12 and the tested constraints file. For solver or backend errors, use the error output alongside the platform instructions. [PyBaMM installation guide](https://docs.pybamm.org/en/stable/source/user_guide/installation/index.html)

**AI cannot connect.** Start the selected local provider, verify its URL and model in AI settings, then use **Test connection / list models**. Run the local model server in a separate process.

**AI responds but cannot run a simulation.** Verify **Allow bounded simulation runs** is applied, then check the action trace for a validation or tool error and check the job status. Simulation submission requires a model and server that support tool calling.

**A result or history entry is missing.** Check the in-app job status and logs. Saving a solution to history is a separate operation and can report a warning after a solve. [Local storage and recovery](docs/LOCAL_OPERATIONS.md)

## License

OpenBSA is licensed under the [BSD 3-Clause License](LICENSE). Third-party code and scientific workflow attributions are listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
