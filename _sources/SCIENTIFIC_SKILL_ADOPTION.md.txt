# Scientific skill methods adopted without architectural changes

Source reviewed: K-Dense scientific-agent-skills, PyBaMM skill version 1.1:
https://github.com/K-Dense-AI/scientific-agent-skills/tree/main/skills/pybamm

The shared instructions in the existing `modules/ai_chat/skills.py` / AI runtime
now incorporate selected methods. Three optional Markdown workflows are bundled
under `modules/ai_chat/workflows/` and appear directly in the existing skills
dialog. Importable copies remain under `examples/ai_skills/`. No upstream
helper script, agent framework, new tools, UI controls, or shell execution were
introduced. Existing permission enforcement and worker submission remain intact.

## Adapted methods

- Establish chemistry, parameter source, initial state and cell/pack scope first.
- Preserve the app's two current conventions: protocol positive charge versus
  result positive discharge. Convert minutes/hours/Celsius explicitly when
  comparing seconds/Kelvin data. C-rate requires the applicable Ah capacity.
- Separate solver sensitivity, spatial-mesh sensitivity and pack-timestep
  sensitivity. Keep physical inputs fixed and compare corresponding phases and
  event times. One refinement cannot establish convergence.
- Check actual phase coverage and termination before claiming protocol completion
  or full charge. Keep input snapshots distinct from initialized parameter sets.
- Record the actually imported PyBaMM/NumPy versions in cell and pack result
  provenance, rather than inferring a running process's version from pip metadata.
- Interpret measured residuals with input-current, coverage, weighting and phase
  checks. Numerical agreement or synthetic-reference agreement is not experimental
  validation, nor proof of unique parameter identification.

The guidance explicitly recognizes capability boundaries: AI tools expose mesh
overrides but not solver tolerances or pack timesteps, and compact summaries do
not support arbitrary full-array residual computations. Such checks must be
reported as unperformed unless the application actually supplies the evidence.

## Environment compatibility

The user's installed environment was inspected: PyBaMM 26.10.1.1,
pybammsolvers 0.11.1, NumPy 2.4.6, SciPy 1.15.2, pandas 2.2.3, CasADi 3.8.1,
liionpack 0.4.0. Project dependency declarations now match the upgraded PyBaMM
and NumPy major version. CasADi remains an explicit optional pack dependency;
the existing public stepping implementation is preserved.

An initial regression found the ECM now rejects exact 0/1 SOC initial values
because its zero-valued terminating event fails the stricter startup check.
The existing compatibility module adds a disclosed 1e-10 SOC-fraction margin to
both SOC guards. Initial SOC remains exactly as requested; neither guard is
removed. Provenance records `ecm_soc_guard_margin_fraction`. Model structure,
thermal/degradation workflows and UI behaviour are unchanged.

Two further upgrade regressions were isolated in the existing compatibility
boundary. ECM OCV interpolation now uses the project's serializable callable
pattern so PyBaMM 26 histories can be saved. Composite SEI-on-cracks thickness
and rate equations receive phase-local roughness aliases; no global alias can
substitute graphite crack area for silicon crack area. The existing Paris-law
regularization is also enabled for this tested release to keep the zero-stress
initial Jacobian finite. No installed PyBaMM package files were patched.

Targeted verification completed on 2026-10-21:
- 41 ECM/history, scientific-skill, AI-provider and original UI checks passed
  (`test-results-skills-ecm-final.txt`).
- 34 modular degradation checks passed, including graphite/silicon combined
  SEI/plating/LAM/cracking and reduced models
  (`test-results-pybamm26-degradation-final.txt`).
- Final complete suite: **319 passed**, 243 warnings, 339.19 s on PyBaMM
  **26.10.1.1** (`test-results-pybamm26-release.txt`). Warnings include upstream
  deprecations and lookup extrapolation in the synthetic ECM boundary tests;
  they are not represented as experimental validation.
- The idle local preview was restarted on port 8051 to load the upgraded
  environment and shared scientific guidance. No UI layout/theme files changed.

Attribution, MIT licence and redistribution notice are retained in
`THIRD_PARTY_NOTICES.md`, included in source/package licence metadata.
