# AI providers and Markdown simulation skills

The lower-right **AI Battery Expert** header now has a provider/model badge and
a gear button. The existing chat area and battery expert system prompt remain.
Connection and skill/tool settings are separate tabs in one dialog.

## Connection

Choose llama.cpp, OpenAI, Claude, Gemini, or the existing Ollama integration.
Each provider has its own saved profile. Opening the dialog or applying connection
settings discovers available models. Cloud discovery requires a saved API key
and the provider's sharing consent. Select an available model, then Apply settings
to use it; the manual model field remains available. **Test connection / list
models** refreshes the list. Listing models proves connectivity/authentication,
not tool competence. The header uses a compact display name; hover for the exact
provider/model identifier used in requests.

| Provider | Transport | Configuration |
| --- | --- | --- |
| llama.cpp | OpenAI-compatible `/v1/chat/completions` | Server base URL (default `http://127.0.0.1:8080/v1`), model, optional server key |
| OpenAI | Chat Completions | Model and API key; official endpoint |
| Claude | Native Messages API | Model and API key; official endpoint |
| Gemini | Native `generateContent` | Model and API key; official endpoint |
| Ollama | Existing `/api/chat` | Server URL, model, optional server key |

No automatic provider fallback occurs. Local servers must already be running;
the app does not install models or launch a model server. llama.cpp tool use
requires a suitable model/chat template, commonly with `--jinja`. Chat and tool
support can differ by model. Enter API keys only in the settings password field
or server environment, never in chat or skill Markdown.

Keys entered in the dialog are held in server memory for that browser session.
They are cleared on app restart and are never placed in browser stores, saved
simulation configurations, or log messages. Environment alternatives are
`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `LLAMA_CPP_API_KEY`, and
`OLLAMA_API_KEY`. Forgetting an entered key does not remove an environment key.
Settings fields briefly contain a newly entered key until Apply/provider switch/
dialog close clears the password field. Shared-server secret management is not
implemented; this remains a localhost, single-web-process workstation feature.

Cloud use requires an explicit sharing checkbox for that provider. Messages,
enabled skill text and, if enabled, the captured UI configuration and measured
selected-result summaries go to that provider. Turning off context sharing also
removes it from tool access. Raw result arrays are not sent. Custom protocol
content is part of a shared configuration. Endpoints cannot embed keys in URLs,
and cloud keys are sent only to the fixed official endpoints. Redirects and
implicit environment proxies are disabled.

Chat runs in a background thread. OpenAI and llama.cpp text streams incrementally;
Claude, Gemini and Ollama currently return a buffered response per provider round.
The UI remains accessible and polling stops when a turn finishes. Stop cancels
the turn and requests cancellation of unfinished jobs that turn created. An
in-flight provider connection may take up to its configured network timeout to
close; the app prevents overlapping requests for that session while it closes.

## Skills & tools

The shared scientific guidance now adopts selected K-Dense PyBaMM verification
methods: separate numerical sensitivities, phase/event coverage, explicit
current/capacity/unit conversions, initialized-parameter provenance and honest
measurement/residual interpretation. This extends the existing AI prompt; no
new agent framework, shell execution, tools or UI controls are introduced.

Three optional built-in workflows appear directly in the dialog: **Model selection
& physical assumptions**, **Numerical verification**, and **Measured-data
comparison**. Choose them under Enabled skills and Apply settings to use them.
Open a workflow in the editor to review or customize it; saving creates a
session-specific override and preserves the bundled original. Importable copies
remain in `examples/ai_skills/`. They explicitly identify unavailable AI
operations, including solver-tolerance overrides and full-array residual analysis.
The installed PyBaMM version alone does not grant those capabilities.
Attribution and the MIT licence are in `THIRD_PARTY_NOTICES.md`.

Write a simple Markdown file, import one, or edit a saved file. **Save skill**
stores it; choose it under **Enabled skills** and Apply to use it. Download .md
backs it up for use in another browser session. Skill files are limited to 32 KiB,
eight enabled files/64 KiB combined, and 32 saved files per browser session.
File names must be simple names such as `compare-radii.md`.

Skills are workflow instructions. They do not execute Python, shell commands or
arbitrary file access, and cannot grant permissions or raise limits. The existing
battery prompt is the base; selected skill instructions are added to each turn.
Examples are provided under `examples/skills/`.

Tool permissions:

- **Chat only:** no function tools.
- **Inspect and validate:** current configuration, current result summary,
  candidate validation, and session-owned job/result inspection.
- **Allow bounded simulation runs:** also submit candidates and cancel jobs
  created in that turn. Limits are 1–5 runs/message, 1–12 provider rounds,
  15–600 seconds/turn, and at most 20 cycles/candidate. Request/output limits
  apply separately. These are request/token limits, not a monetary-cost cap.

Tools use the same configuration collector, material/geometry validation,
protocol generator, parameter audit and isolated worker queue as manual runs.
Candidate changes **do not replace the controls in your UI**. They merge with the
UI snapshot captured at message submission; job configurations/provenance record
the resulting candidate. Each run returns a real job ID. The model can poll it
and obtain summaries computed by the result contract, including units and missing
values. The worker remains the final numerical validator. Errors are returned to
the model instead of invented results. Coin topology follows the existing
anode/cathode material selectors.

The main simulation button is a single Run/Cancel control. It discovers the
session's latest worker job regardless of whether the UI or AI submitted it,
shows the original animated hourglass while queued/running, and accepts a
double-click to cancel. Terminal outcomes disable the button until a relevant
configuration field changes, restoring the original blue ready state.
Completed AI results load through the same result pipeline automatically.
Recent exact session job IDs are available through `get_recent_jobs`; an invalid
ID returns recovery evidence rather than requiring a guessed replacement.

Expand **AI actions and jobs** to inspect tool names, arguments, outcomes and job
IDs. **Load completed AI result** loads the latest completed candidate from that
turn into the existing result view. Jobs/configurations/results use existing
durable storage; the chat turn and action panel itself are in memory. When a turn
receives an early final answer after submission, the app monitors the exact
submitted jobs within the same time budget and returns terminal summaries to
the model for interpretation. Stop, timeout, errors and exhausted round limits
still cancel unfinished jobs. This is bounded per-message automation, not resumable campaign
orchestration or an optimizer with independently verified rankings.

## Verification and remaining gates

The built-in workflow/model-selector update passed 52 focused AI, original-UI,
job-lifecycle and performance regression tests on 2026-10-21 (8 warnings;
`test-results-ai-settings-usability.txt`). Browser verification confirmed all
three built-ins are visible and load Markdown, live llama.cpp model discovery,
the compact model badge, and equal header control heights/vertical centers.
Cloud discovery was exercised with adapter fixtures; live cloud account checks
still require credentials.

Fixture tests exercise native tool request/result formats for all five adapters,
including streaming OpenAI-style tool arguments, Claude tool IDs and Gemini
thought signatures. Further tests cover credentials/session isolation, permission
and run limits, cancellation, real Dash settings callbacks, and a genuine
PyBaMM half-cell job submitted/read through the AI tools.

The final focused AI/session checks passed **29 tests**. Browser verification
covered provider switching, local/cloud-specific controls, saving Markdown,
applying settings, one-message-only chat submission and explicit offline-server
errors. Screenshots are `ui-ai-provider-options.png` and
`ui-ai-skills-and-tools.png`. See `PRODUCTION_ROADMAP.md` for full-suite evidence.

The initial implementation found both default localhost endpoints unavailable.
Subsequently, the user's llama.cpp server on port 8080 was tested live with
LFM2.5-8B-A1B-UD-Q4_K_M. Model listing and native tool/result round trips passed.
A one-run isolated test session called validate, submit, status and result-summary
tools and completed a genuine SPM graphite/Li half-cell solve: 0.1320887619605297 V
after 3.6 s. The final model reply matched those measured values. Evidence is in
`test-results-ai-live.txt` and `test-results-ai-live-simulation.txt`.

Live testing also exposed Windows-path model IDs, now supported as opaque local
identifiers, and weak open-ended interpretation by this model: it mixed up UI/run
geometry and units despite valid tool data. Summaries now include deterministic
identity comparisons, explicit units, and compact provenance rather than lengthy
parameter-audit dumps. Function execution success does not establish general
interpretation accuracy; check narrative claims against measured summaries and
the action trace. The final focused live-preflight suite passed 29 tests.

Cloud account/model checks remain pending; no cloud credentials were supplied.
Broader UI profiling, native
streaming for the buffered providers, persistent/resumable campaigns and complete
provider/tool evaluations remain release gates. Scientific model calibration
limits also continue to apply; AI interpretation does not validate a battery.

### P2D requests and simulation permission

DFN is PyBaMM's P2D (Doyle-Fuller-Newman) model. AI candidate tools accept
`P2D` as an alias and normalize it to `DFN`, including uppercase `CCCV` to `cccv`.
The runtime explains this equivalence and supplies the active permission and run
limits even when app-context sharing is disabled. Inspect mode permits reading
result summaries and validating candidates, but cannot submit a simulation.
To allow submission, open **AI Battery Expert gear > Skills & tools > Tool
permissions > Allow bounded simulation runs**, then **Apply settings**.
"Default parameters" uses the captured current UI inputs; it does not reset them.
Interpretation remains model-generated and should be checked against measured
metrics and the action trace. Regression validation: 28 AI tests passed, 4
dependency deprecation warnings (2026-10-20).

Official interface references:

- [OpenAI Chat Completions](https://developers.openai.com/api/reference/chat-completions/overview)
- [Claude tool use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)
- [Gemini function declarations](https://ai.google.dev/api/generate-content)
- [Gemini thought signatures](https://ai.google.dev/gemini-api/docs/generate-content/thought-signatures)
- [llama.cpp function calling](https://github.com/ggml-org/llama.cpp/blob/master/docs/function-calling.md)
- [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling)
