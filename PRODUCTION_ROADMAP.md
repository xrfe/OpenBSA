# OpenBSA production readiness roadmap

This is the implementation checklist and evidence log. Work proceeds in order;
an unchecked item is not a claim of completion. Production release requires all
release gates, including numerical benchmarks and live provider checks.

Deployment target confirmed: **local workstation first**, bound to localhost.
Shared-server access controls remain future scope.

## 1. Trustworthy results and regression baseline
- [x] Eliminate automatic synthetic results on solver/import failures.
- [x] Document one result contract, preserve units through plots/reports/logs.
- [x] Correct SOC, integrated energy, temperature, and report calculations.
- [x] Preserve geometry, material choices, and configuration in history.
- [x] Replace invented dashboard metrics with measured values or unavailable states.
- [x] Add meaningful numerical/failure regressions; reconcile obsolete tests.

Acceptance: a known constant-current profile produces expected Ah/Wh; failure
never looks successful; the same run has consistent values everywhere; a real
SPM smoke run and the supported regression suite pass.

## 2. Responsive and cancellable simulation execution
- [x] Introduce bounded background jobs with per-job isolated worker processes.
- [ ] Return job IDs immediately; expose status, progress, results and errors.
- [x] Add explicit Cancel, timeout, retry and queue controls.
- [x] Terminate and reap workers on cancellation/timeouts; test cleanup.
- [x] Preserve UI access while solving; prevent duplicate submissions.

Acceptance: long work does not occupy the UI request; cancelled/timed-out workers
stop consuming resources; successful and failed jobs reach deterministic states.

## 3. Persistence and session isolation
- [x] Isolate chat and jobs by browser session/user.
- [x] Store jobs/configurations/results durably with atomic updates.
- [x] Handle concurrent workers, retention and restart recovery.
- [x] Version result/configuration schemas and migrate legacy data explicitly.

Acceptance: two sessions cannot read/cancel/overwrite each other's private state;
concurrent writes do not lose history and restart recovery is tested.

## 4. Complete scientific analysis
- [x] Implement statistical analysis and experimental-data alignment.
- [ ] Complete comparisons, reports and advertised export formats.
- [x] Define supported model/protocol/degradation combinations and validate them.
- [x] Establish cell/pack scope; do not advertise cell scaling as network simulation.
- [ ] Benchmark SPM/SPMe/DFN/ECM and supported protocols against reference runs.

Acceptance: numerical reference tolerances are documented; unsupported operations
fail clearly; exports reproduce measured results with units and provenance.

## 5. UI/UX and performance
- [x] Correct viewport heights and implement mobile/tablet navigation.
- [x] Add accessible progress/status/errors and keyboard-friendly controls.
- [x] Stop idle polling; update chat incrementally.
- [x] Keep full arrays server-side; downsample only display series.
- [x] Measure latency, payload size, memory and concurrency with representative runs.

Acceptance: desktop/tablet/phone checks pass; recorded workload budgets are met;
full-resolution analysis/export remains accurate.

Implemented and verified for the local-workstation reference workloads. See
`docs/UI_PERFORMANCE.md`, `performance-results.json` and
`browser-performance-results.json` for scope and limits. Real-device, broader
cross-browser/assistive-technology and large campaign profiling remain release
checks; these checkmarks do not imply universally lag-free behavior.

## 6. Local and cloud AI
- [x] Add provider adapters for Ollama, llama.cpp, OpenAI, Claude and Gemini.
- [x] Add lower-right header settings dialog, server-memory session credentials,
      per-provider profiles and explicit cloud-data sharing controls.
- [x] Implement allowlisted configuration, validation, job submission/status,
      cancellation and measured summary tools through the existing worker queue.
- [x] Add user Markdown skill import/edit/save/download and per-provider enabling.
- [ ] Add dedicated comparison/report tools beyond measured result inspection.
- [ ] Stream responses; handle timeouts, rate limits and unsupported tool capabilities.
- [x] Ground analysis in job IDs, computed metrics, units and parameter provenance;
      explicitly preserve unavailable values and scientific limitations.
- [ ] Test adapters with fixtures and live configured endpoints.

Acceptance: each supported provider completes a tool round trip and explains a
known result; no secrets reach browser stores/logs; no implicit cloud fallback.

## 7. Bounded automation
- [ ] Add resumable parameter sweeps and optimization workflows.
- [x] Enforce per-message run/round/time/output-token limits and Stop for AI turns
      and their unfinished jobs. No monetary API spending cap is claimed.
- [ ] Add campaign-level compute and API spending limits.
- [ ] Persist action traces, candidate rankings and reproducibility metadata.
- [ ] Test failed runs, provider outages, resumption and limit enforcement.

Acceptance: a bounded sweep runs unattended, ranks results using code, resumes
after interruption and stops reliably at configured limits.

## 8. Release engineering and production gates
- [x] Repair package metadata, dependency compatibility and installation paths.
- [ ] Add reproducible dependency constraints, CI, lint and supported tests.
- [ ] Fix container health checks and document supported deployment/worker topology.
- [ ] Add authentication/access controls for shared deployments, request/upload limits,
      secret management, structured logging and operational health checks.
- [ ] Run clean-install, browser, numerical, load and recovery checks.
- [ ] Publish supported features, known limitations, migration and operations guides.

Acceptance: clean deployment succeeds; automated gates pass; live AI integration
and numerical evidence are recorded. Scientific validation and API credentials
are external inputs, not conditions to silently waive.

## Evidence log

- Baseline: 52 passed, 72 failed, 5 collection errors with plugin autoload disabled;
  many tests target removed interfaces. Browser smoke findings are recorded in
  `ui-test-findings.md`.
- Foundation implementation: `modules/result_contract.py` defines minutes,
  Celsius, percent SOC and positive discharge current. Ah/Wh are integrated;
  unavailable SOC and mass-based metrics are not invented.
- Solver errors no longer fall back to synthetic data. Live/history extraction
  is shared. Material, geometry and selected protocol phases survive snapshots.
- SQLite job admission coordinates capacity across web processes. Each job runs
  in a subprocess with explicit cancellation, timeout and supervisor monitoring.
  UI polling stops at terminal state. A bounded durable waiting queue starts jobs
  when capacity is available and supports cancellation before execution.
- Session-scoped history, inputs, chat buffers and UI logs replace shared user
  state. Atomic history replacement is serialized across writers.
- Statistical analysis is implemented. Numerical reports generate JSON, HTML and
  Markdown without automatic AI calls or unsupported ratings. PDF/Excel export,
  wider comparison validation and reference datasets remain pending.
- Current supported suite: **198 passed, 16 warnings** (`test-results-current.txt`).
  Tests cover four real PyBaMM models, units, reports, concurrent history,
  sessions, queues, worker cancellation/timeouts and restart recovery.
- Historical foundation run: **77 passed, 70 failed, 5 collection errors**
  (`test-results-after-foundation.txt`). Original obsolete-interface tests are
  retained unchanged in `docs/legacy-tests/`; replacements exercise current
  public interfaces. Counts across the migration are not directly comparable.
- Browser: background completion and explicit cancellation verified; log duration
  is now minutes and dashboard final voltage is measured. Statistics, numerical
  reports and 390px mobile layout were verified. Screenshots are saved as
  `ui-foundation-mobile.png` and `ui-foundation-report.png`.
- Built and installed a wheel into an isolated project-local target. Installed
  page, logo and CSS return HTTP 200; version is 0.2.0.dev0. CLI/server use
  Waitress. CI/container definitions are repaired but not yet run in their target
  environments. `constraints-tested.txt` records tested direct dependencies;
  `docs/LOCAL_OPERATIONS.md` documents installation, recovery and limitations.
- Persistence follow-up: history writes now propagate errors, failed solution
  saves do not create entries, and retention publishes the index before removing
  old files. Retention limits persist across restarts. History index schema 1
  backs up legacy indexes before upgrading and rejects corrupt/future documents.
  Referenced pickle files must stay inside the session simulations directory.
- Job expiry is opt-in via `OPENBSA_JOB_RETENTION_DAYS`; only old terminal records
  are removed. Tests cover preservation of running/queued jobs and recent records.
  Orphan recovery and persistence warnings are covered by the follow-up below.
- Input/configuration schema 1 now rejects unknown versions. Known legacy
  capacity spelling is normalized; conflicting fields are rejected. Explicit
  input migrations preserve originals and serialize concurrent upgrades.
- Legacy numerical conversion requires declared units and current sign; it
  recalculates capacity/energy without mutating source arrays. Canonical result
  consumers reject future versions and contradictory unit declarations.
- Input-cache cleanup defaults to preview and preserves referenced history/job
  inputs, unknown/corrupt documents and symlinks. Corrupt history aborts cleanup.
  Backend migration/cleanup APIs are documented in the local operations guide.
- Orphan recovery previews old unreferenced solution files and optionally moves
  them into quarantine with durable manifests. Current/backup references and
  recent files are preserved. Restore rejects occupied/out-of-session paths and
  does not unpickle data or invent a history entry. No automatic deletion occurs.
- Solved results survive history-save failures with warnings in the run button,
  status indicator and session log. A callback request test verifies delivery of
  the warning and numerical payload. Five callback/session tests passed after
  ensuring completion logging cannot hide the warning.
- Persistence gate applies to the documented local-workstation scope. Recovery
  maintenance remains a backend API; automatic UI recovery, cross-version pickle
  conversion and power-loss filesystem guarantees are not claimed.

- Scientific follow-up: `docs/SCIENTIFIC_SCOPE.md` defines executable models,
  protocols, chemistry sources, units, initial state, bounds and evidence limits.
  Pack solver mode and LAM are rejected explicitly; estimate calculators remain
  separate. ECM degradation capability flags and LAM mol labels are corrected.
- Custom upload and GITT current/phase settings now survive UI requests, cached
  snapshots and queued configurations. Unsupported custom steps, nonfinite drive
  profiles and duplicate/reversed times fail explicitly. Experiment construction
  is bounded to 10,000 steps; high-frequency pulse allocation is rejected early.
- Unverified chemistry mappings and automatic chemistry/capacity fallbacks were
  removed. Supported sources are Chen2020 (Graphite/NMC) and Marquis2019
  (Graphite/LCO); selected-set load failures remain failures.
- ECM scalar OCV overrides are honored. Independent one/two-RC charge/discharge
  references pass at 20 microvolt voltage tolerance and 1e-9 Ah throughput
  tolerance. All four models pass 36-second discharge-first smoke checks.
  Initial SOC is chosen from the first current direction when unspecified and
  recorded with software/parameter provenance. Cell-reference and degradation
  calibration remain open release gates.

## Current execution order

P2D priority requested by the user:
- [x] Trace active physical controls through UI snapshots and configuration.
- [x] Replace unused parameter names with consumed DFN constitutive bindings.
- [x] Wire diffusivity, kinetics, pore tortuosity, full-site capacity/density,
      electrode area, cooling, thermal density and external case geometry.
- [x] Preserve controls through redraw, save/load/reset and history; reject
      invalid imports and serialize constitutive adapters safely.
- [x] Record applied/derived/constraint/inactive control audit in provenance and
      numerical reports; preserve it with saved runs.
- [x] Wire SEI/plating controls to an explicit OKane2022 example bundle and
      execute separate/combined DFN cases. LAM/cracking remain unavailable.
- [x] Verify real sensitivities, lithium conservation, spatial electrolyte
      gradients, area/capacity scaling and mesh refinement.
- [ ] Calibrate the physical model against the user's measured cell datasets.

Details and limitations: `docs/P2D_PARAMETER_MAP.md`. Unknown physical controls
now fail instead of disappearing. Characterization-only viscosity/solvent inputs
are disabled; unimplemented silicon-composite/LAM/cracking models are not claimed.
The refined DFN default is 40 through-thickness / 80 radial points with IDAKLU
rtol=1e-7, atol=1e-8. Maximum voltage difference versus 80/100 points is 0.5114 mV
in the documented 180-second verification case. Broader numerical/experimental
validation remains open. Browser verification uses isolated port 8051, leaving
the user's existing 8050 process intact.

Final P2D browser evidence: the complete UI-driven DFN CCCV run completed in
10.3 seconds, saved successfully and reloaded from history. Its stored record
contains the 40/80 mesh, solver tolerances, derived 2.246 Ah usable capacity and
49 audited configuration entries. Screenshots: `ui-p2d-run.png` and
`ui-p2d-advanced.png`. Browser-discovered CSV summary and synthetic-preview bugs
were fixed and covered by regressions. The rebuilt wheel was independently
installed, its DFN parameters processed/serialized, and page/CSS requests returned
HTTP 200.

1. Add measured-cell reference data and expand protocol/convergence benchmarks.
2. Finish scientific exports/comparisons and preserve provenance through them.
3. Measure UI performance and reduce browser payloads before provider automation.
4. Continue phases 4 through 8 in dependency order. No production release is claimed.

## Material, modular degradation and coin half-cell extension — 2026-10-19

- [x] Separate degradation options/physical parameter wiring into `degradation.py`.
- [x] Implement two-phase graphite/silicon wiring and separate initialization module.
- [x] Add graphite stress-LAM/cracking controls with correct physical units.
- [x] Wire controls through snapshot, configuration, save/load and audit.
- [x] Add solver tests for each/new coupled mechanisms and composite/SEI.
- [x] Execute material/degradation solver tests and fix phase-name, initialization
  and crack-growth numerical failures in PyBaMM 25.8.
- [x] Supply separate graphite/silicon OCPs and Primary/Secondary controls.
- [x] Add labelled LTO research material and native lithium-metal half-cell paths.
- [x] Share material/mechanism compatibility between UI and backend validation.
- [x] Derive the coin half-cell topology from the existing anode/cathode material
  selectors. Preserve choices and editability; require exactly one Li-metal
  selection before solving. Keep disc-overlap area and casing/stack checks.
- [x] Remove the redundant role radio controls and restore the original coin plot.
- [x] Verify a real browser coin run: 1 mA plus rest, 7.2 s simulated, 6.3 s wall
  time, final voltage 0.101 V versus Li and peak rate 0.246 C.
- [ ] Verify rate sensitivities, SOC endpoints, phase lithium conservation and convergence.
- [x] Full suite before selector-workflow revision: 255 passed, 20 warnings.
- [x] Verify the selector-workflow revision: 254 tests passed, 21 warnings in
  241.36 s; 37 focused checks passed separately; both selector paths checked
  in the isolated browser preview. See `test-results-current.txt` and XML.
- [ ] Rebuild the release artifact after remaining scientific release gates.
- [ ] Replace legacy parameter-dashboard estimates for half-cells: it still
  displays generic full-cell voltage, N/P and material estimates for Li-metal.
  These dashboard estimates are not simulation outputs and must not be used
  as half-cell predictions.
- [ ] Add calibrated silicon mechanical/plating parameterization and hysteresis model.

The material/coin extension passed 255 tests before the user's selector-workflow
correction. That correction removes the added role controls, material replacement
and locking, restoring the existing material-selector workflow and original
coin renderer. Fresh revision-specific evidence is recorded below. Prior wheel
evidence above predates this extension; no rebuilt release artifact is claimed.

All four mechanisms are wired for graphite/silicon with independent phases.
Silicon mechanical coefficients and the LTO bundle are explicitly assumed research
examples, requiring calibration. Li metal exposes SEI and its native main
plating/stripping reaction; porous plating loss, particle LAM and cracking are
unavailable. LTO plating is outside the supplied example's scope. Composite
half-cells remain isothermal; finite-foil depletion and radial coin current
spreading are not implemented. See `docs/MODULAR_DEGRADATION.md` and
`docs/COIN_HALF_CELL.md` for the exact equations, mapping and remaining gates.

## AI provider settings, skills and bounded tools — 2026-10-19

- [x] Add the settings gear and active provider/model badge beside AI Battery Expert.
- [x] Implement provider-specific connection profiles and preserve existing Ollama.
- [x] Hold entered keys in server memory; prevent key persistence/echo/URL leakage.
- [x] Add Markdown skill editing, import, save, download and per-provider selection.
- [x] Reuse the battery prompt with captured configuration and measured summaries.
- [x] Add native provider tool round trips, session-owned job access, preflight
  validation, bounded submission, cancellation and completed result loading.
- [x] Keep AI/network work and physical configuration initialization off Dash requests.
- [x] Fix browser-discovered duplicate user-message handling and test fast replies.
- [x] Full regression suite: **280 passed, 21 warnings in 262.72 s**;
  final focused AI/session suite: **29 passed, 4 warnings in 6.33 s**.
- [x] Browser checks: provider choices and local/cloud fields, Markdown save and
  selection, Apply settings, one user message per submission and explicit server errors.
- [ ] Live tool/analysis round trips with configured local servers and cloud accounts.
- [ ] Native streaming for Claude, Gemini and Ollama (currently buffered per round).
- [ ] Durable/resumable campaign orchestration, verified optimization and cost budgets.

The initial AI tests included an actual PyBaMM half-cell worker job. Provider protocol tests
used fixtures; live model testing was pending at that stage. Default localhost model endpoints
8080 and 11434 were initially unavailable, and no cloud credentials were supplied. The
preview at 8051 serves the final source. See `docs/AI_PROVIDERS_AND_SKILLS.md`,
`examples/skills/`, `ui-ai-provider-options.png` and `ui-ai-skills-and-tools.png`.

## Live llama.cpp validation — 2026-10-20

- [x] Connect the browser profile to `http://127.0.0.1:8080/v1` and the model
  advertised by the server (LFM2.5-8B-A1B-UD-Q4_K_M).
- [x] Accept opaque Windows GGUF-path IDs for local providers; retain cloud-ID
  restrictions and reject control characters. Add a regression check.
- [x] Verify native `get_configuration` tool/result round trip and browser model listing.
- [x] Verify one bounded real-model-controlled worker run in an isolated test session:
  `validate_simulation`, `submit_simulation`, `get_job_status`, `get_result_summary`.
  Job `958ffbeceb024fb9bda48158bdced405` independently verified completed;
  model reported the measured 0.1320887619605297 V and 3.6 s correctly.
- [x] Reduce model context/audit noise and supply deterministic UI-versus-selected-run
  identity differences and explicit capacity units after live narrative errors.
- [x] Focused AI/session regressions after these changes: 29 passed, 4 warnings.
- [x] Final constrained browser answer correctly reported the selected run's coin
  geometry, 0.10063307730412392 V and 7.2 s from supplied result context. It did
  not issue the requested fresh tool call; instruction compliance remains limited.
  Screenshot: `ui-ai-llama-live.png`.
- [ ] Broader local-model interpretation evaluation: the first open-ended browser
  answer confused UI/run geometry and units. Successful tools do not validate prose.
- [ ] Live OpenAI/Claude/Gemini checks with configured credentials.

Evidence: `test-results-ai-live.txt`, `test-results-ai-live-simulation.txt`,
`test-results-ai-live-preflight.txt`. The previous full-suite result (280 passed)
predates these live-compatibility refinements. The browser remains in inspect mode;
the test's run permission was scoped to its separate one-run session.

## P2D terminology and AI permission guidance — 2026-10-20

- [x] Explain that DFN is the P2D model; normalize AI candidate P2D/CCCV aliases.
- [x] Supply active tool permissions and budgets explicitly to the model and
  provide the exact settings path when runs are disabled.
- [x] Clarify inspect-versus-run behavior in the settings dialog.
- [x] Verify alias preflight preserves the captured physical/protocol inputs and
  inspect permission still blocks submission. AI suite: 28 passed, 4 warnings.
- [x] Restart preview and verify the live local model now identifies DFN/P2D
  equivalence and the permission restriction. Screenshot: `ui-ai-p2d-permissions.png`.
- [ ] Broader answer reliability remains unresolved: this response also suggested
  unsupported `parameter_set` and an incorrect custom-protocol alternative.
  The tool boundary validates structured candidates; model prose needs review.

## Shared AI/UI simulation lifecycle — 2026-10-20

- [x] Restore a single enabled Run/Cancel simulation button; remove the separate
  cancel button. Use authoritative session jobs for cancellation rather than
  interpreting potentially stale button text.
- [x] Discover AI-created jobs through lightweight session metadata polling;
  automatically load completed results once and return the control to Run.
- [x] Keep AI-submitted jobs under app supervision after a model's early final
  answer, within the same cancellation/time/round limits, then return terminal
  summaries to the model. Stop and budget exhaustion still cancel pending jobs.
- [x] Recover exact persisted session job IDs with `get_recent_jobs`, including
  recovery evidence for a mistyped ID; preserve cross-session isolation.
- [x] Supply default CCCV charging parameters on a custom-to-CCCV switch without
  changing physical UI inputs or carrying an old CSV into the new protocol.
- [x] Targeted lifecycle/provider/queue/callback/session tests: 50 passed,
  4 dependency deprecation warnings.
- [x] Live local-model browser request submitted DFN CCCV job
  `a8624ec6503441a58a320fd0a8987af0`. Button switched to Cancel while running,
  then Run at completion; dashboard updated automatically. Measured final voltage
  4.200000000000002 V, charged capacity 1.8330688914267352 Ah, charge energy
  7.404221522599621 Wh, protocol duration 8151.190371015277 s, wall time 10.7 s.
  Runtime followed through despite the model asking whether to retrieve results.
  Evidence: `ui-ai-job-running.png`, `ui-ai-job-completed.png`.
- [x] Live click-to-cancel verification: job shown as `987fca86` in the UI
  was cancelled through the same main button, which
  returned to Run. Screenshot: `ui-job-cancelled.png`. The automated test also
  verifies cancellation through this button for an AI-created session job.
- [ ] Narrative interpretation is still imperfect: live prose confused charge
  energy with delivered energy, mentioned unselected rest phases and misstated
  a capacity percentage. Dashboard/tool metrics remain the authoritative values.

## Restore original UI contract — 2026-10-20

Reference: the original `OpenBSA_10_09` checkout (read only).

- [x] Restore the original spinning hourglass, amber/pulsing running button,
  green completion, gray cancellation and terminal disabled state.
- [x] Restore double-click cancellation; signal the actual session worker rather
  than the original ineffective attempt to cancel a newly constructed manager.
- [x] Keep the existing input-hash reset logic; include previously omitted
  advanced/material/protocol-upload fields so configuration changes unlock it.
- [x] Restore original four-column results markup, colors, panels, metric bars
  and action-button styles. Keep measured-result semantics and charge metrics.
  Deliberate corrections: no fake default KPIs, fixed 3.35 Ah denominator,
  unsupported industry scores or invented efficiency/engineering ratings;
  SOC uses the result contract's percent units without multiplying by 100 again.
- [x] Record the user's UI-preservation preference in project `AGENTS.md`.
- [x] Initial restoration checks: 24 passed, 4 dependency warnings. Live browser
  confirms animated running state, double-click cancellation, disabled terminal
  button and re-enable after a parameter edit (test parameter restored).
- [x] Final integration/result/UI regressions: 64 passed, 4 dependency warnings;
  log `test-results-original-ui-restoration.txt`. Live completed run `f26d3b9e`
  remained disabled during continued polling. Screenshot `ui-restored-dashboard.png`.
- [x] Correct the confirmed CSS conflict masking original state colors: global
  `.btn-primary` applied an important blue gradient over inline state colors.
  The override is scoped solely to `#run_btn`; the shared theme is unchanged.
- [x] After the CSS correction, 3 UI-contract checks passed; live computed style
  confirms running background `rgb(245, 158, 11)` and `pulse` animation.

## UI/UX and performance implementation — 2026-10-20

- [x] Preserve desktop four-column summaries and styling; dynamic viewport
  sizing and compact Configure/View/AI navigation at <=1024px. View retains the
  current section summary rather than selecting another section. Browser checks:
  1655x1188 desktop, 820x1180 tablet (two columns), 390x844 phone (one column),
  no horizontal document overflow; phone chat controls remain inside the viewport.
- [x] Transition-only live simulation announcements, result recovery alerts,
  labelled chat input, focus indicators/heading navigation and reduced motion.
  Real keyboard Enter start and Escape cancellation verified; original
  double-click cancellation and terminal input-change lock retained.
- [x] Stop job polling when idle/terminal; active AI streaming notifies the
  shared controls when a new exact job ID is available. Live AI job
  `8ed6c067db0b4466a2ee0aa628e4ddf8` completed and updated the dashboard.
- [x] Patch the current streaming bubble; streaming requests do not repost the
  conversation; unchanged action traces are not repeatedly transferred.
- [x] Session-owned result references for simulation/experimental stores;
  callbacks, analysis and exports resolve full-resolution originals. Display
  lines capped at 1600 extrema-preserving samples; field grids at 256x256 with
  disclosure and original color-range limits. Cross-session references rejected.
- [x] Reproducible four-model/two-worker benchmark and opt-in local browser
  profiler. DFN full JSON 25.34 MB vs 687 B completion callback; two workers
  completed. Browser idle observation: 24.0 seconds, zero callbacks/bytes.
  Seven handler-to-next-frame samples 7.1–11.7 ms; longest observed long task
  116 ms. See `docs/UI_PERFORMANCE.md` for memory/timing scope and limitations.
- [x] Full suite: 294 passed, 20 warnings in 267.41 s. Final sampling/compatibility
  follow-up: 8 passed. Logs: `test-results-ui-performance-full.txt` and
  `test-results-ui-performance-preflight.txt`.
- [x] Final history/reference/UI/result-contract checks: 20 passed. Correct a
  discovered summary inconsistency: a single history wrapper must use the
  contained run's recorded nominal capacity, not the empty outer wrapper.
  Layout/theme remain unchanged. Log: `test-results-ui-performance-final.txt`.

Remaining broader release checks include real devices, Firefox/Safari,
assistive-technology audit and large multi-cycle/shared-server profiling.

## Coupled pack demo — 2026-10-20

- [x] Preserve existing UI and original simulation-button lifecycle.
- [x] Add modular checkpointed SPM/SPMe cells, liionpack MNA network and a
  separate pack-terminal CC/CV controller. No installed dependency patches.
- [x] Wire existing pack cooling/interconnect controls into UI, snapshots, AI,
  validation and simulation; retain per-cell measurements and physical losses.
- [x] Integrate history, full-resolution ZIP/CSV exports, AI summaries and
  measured pack indices in the original four-column dashboard.
- [x] Bound the initial demo to <=8 full Graphite/NMC cells, no ageing/BMS,
  with explicit thermal, safety and current/voltage conventions.
- [x] Full suite 311 passed; final follow-up 56 passed. Live 2S2P CCCV job
  reached 8.4 V; the CV duration ended before current cutoff and is documented
  as such. See `docs/PACK_IMPLEMENTATION.md` and `pack-demo-results.json`.

Pack production release still requires wider chemistry/degradation, larger-pack
performance, balancing/faults, thermal propagation and experimental validation.

## Scientific skill methods / PyBaMM upgrade — 2026-10-21

- [x] Adapt selected K-Dense verification methods into existing AI instructions;
  add three optional Markdown workflows using the existing skill-import dialog.
  Preserve UI, architecture, execution tools, user skills and permission limits.
- [x] Retain MIT attribution/license; do not import the upstream shell/helper
  workflow or automatically upgrade the user's environment.
- [x] Align project declarations with the user's installed PyBaMM 26.10.1.1 /
  NumPy 2; retain the existing optional pack implementation.
- [x] Fix verified upgrade regressions in existing adapters: ECM SOC startup
  guards and OCV history serialization, phase-local SEI-on-cracks variables,
  and the existing crack-growth regularization. Record runtime versions in results.
- [x] Full release suite: 319 passed, 243 warnings in 339.19 s. See
  `test-results-pybamm26-release.txt` and `docs/SCIENTIFIC_SKILL_ADOPTION.md`.

## Exhibit protocol verification — 2026-10-21

- [x] Reproduce and correct the exact composite DFN CCCV/all-degradation failure.
  Bound equilibrium root solving by admissible lithium inventory, preserve
  conservation and reject genuinely unreachable cutoffs.
- [x] Share material voltage defaults between UI and configuration collection,
  including hidden half-cell fields and pulse/GITT limits.
- [x] Report actual step execution/termination and time-limited or skipped stages
  in live/history results and AI summaries. Reject later solver-error partial
  solutions instead of reporting success.
- [x] Provide 16 JSON presets using existing parameter import controls; preserve
  geometry/model/protocol selectors, theme, layout and original Run lifecycle.
  Reject unsupported recipes explicitly and preserve fields on invalid imports.
- [x] Final complete protocol matrix: 82 passed (48 CCCV combinations, 27 other
  protocols, six complete cycles and the exact reported failure). Broader
  regression checks: 133 passed. Final import/history/UI: 42 passed; final
  validation/UI: 33 passed. Counts overlap. See `docs/EXHIBIT_READINESS.md`.
- [x] Live browser preset import, all-four-mode SPM solve and warning/history
  verification. Composite default CV reached its time cap before current cutoff;
  this is shown explicitly, not claimed as full charge.
- [ ] Unattended exhibit release: long-session resource/restart testing on the
  exhibit workstation, repeated multi-visitor interaction and remaining scientific
  presentation/calibration review. Start with supervised, prepared SPM recipes.

## Fresh workspace on refresh — 2026-10-21

- [x] Refresh creates a new page boundary and memory-only job/result view state.
  Previous-page jobs and AI turns do not reopen results or completion status;
  existing History Solutions and provider settings are retained.
- [x] Current-page manual/AI job synchronization and original Run lifecycle stay
  active; idle polling remains disabled. Refresh does not delete or cancel workers.
- [x] 54 focused refresh, callback, AI/job lifecycle, UI and provider checks passed
  (8 warnings, 8.49 s), `test-results-fresh-workspace.txt`. Browser verification
  confirmed the welcome/Ready screen after refresh and retained history entries.

## Original absolute capacity curve — 2026-10-21

- [x] Restore one Capacity selector/plot: abs(native PyBaMM signed discharge
  capacity), increasing on charge and decreasing as discharge returns toward zero.
  Preserve the native solver state in live and historical extraction; use signed
  current integration only where no native state is available (e.g. pack data).
- [x] Keep independent charge/discharge throughput internally for correct summary
  and efficiency metrics. A balanced cycle's zero net capacity does not imply
  zero discharged throughput. Restore the original single energy selector too.
- [x] 46 focused integration/model/history/export/UI checks passed; six real
  full-cycle native PyBaMM curve comparisons also passed, including Graphite,
  Graphite/Silicon and LTO with/without allowed ageing. Evidence:
  `test-results-absolute-capacity.txt`, `test-results-absolute-capacity-cycles.txt`.
  Live browser verification was blocked by the browser tool's URL policy.

