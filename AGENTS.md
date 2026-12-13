# Project UI compatibility

Preserve the existing UI, interactions, layouts and theme unless the user requests
a change or a specific bug has been established. Do not simplify/redesign working
UI while changing physics, workers or AI integration.

If the original `OpenBSA_10_09` checkout is available next to this repository,
treat it as a read-only reference.

Simulation control contract:
- One Run Simulation button; no separate cancel button.
- Running: original spinning hourglass, amber background and pulse animation.
- Double-click the running button to cancel its session-owned job.
- Terminal outcomes show their original icon/color and disable the button.
- A relevant configuration-field change restores the blue ready state.
- AI jobs use the same presentation and lifecycle as UI-submitted jobs.
- Browser refresh starts a fresh workspace/welcome screen, with no automatic
  restoration of previous jobs (including running jobs), results or AI turns.
  Preserve saved History Solutions and provider settings. Jobs created by the
  current page must still synchronize normally with the single Run button.

Results dashboard: preserve the original four-column layout, colored values,
panels, progress indicators and analysis-tool buttons. Feed it measured values;
do not restore example KPIs, fabricated efficiency/quality ratings or unsupported
benchmark claims. Missing measurements must be explicitly unavailable.

Capacity plotting contract: one Capacity curve showing abs(PyBaMM's signed
"Discharge capacity [A.h]"). It rises on charge and falls on discharge while
the signed state returns toward zero. Do not replace it with discharge-only
throughput or separate charge/discharge plots. Keep directional throughput
internally for summary and efficiency calculations; capacity is not absolute SOC.

UI contract regressions are in `tests/test_original_ui_contract.py`; job/UI
integration regressions are in `tests/test_ai_job_lifecycle.py`.
