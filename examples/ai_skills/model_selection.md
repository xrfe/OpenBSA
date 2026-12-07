# Model selection and physical assumptions

Read get_configuration and, when available, get_current_result. Distinguish
current controls from the selected run's recorded configuration. Explain the
parameter source and any research assumptions; never claim material calibration.

DFN/P2D resolves porous-electrode and electrolyte transport. SPM neglects
electrolyte gradients, so high-rate numerical convergence alone cannot establish
its physical adequacy. SPMe includes electrolyte dynamics. ECM parameters and
OCP laws require suitable evidence for the operating range.

Keep the user's selected materials and half-cell orientation. Use validation to
check the app's implemented compatibility before requesting a run; installed
PyBaMM capabilities do not automatically make every app option executable.
Metal electrodes have no porous-particle LAM/cracking. Composite electrodes need
phase-specific OCPs and parameters. Respect the bounded pack demo's restrictions.

State SOC, geometry, temperature, current polarity and units. Convert C-rate using
the appropriate cell or pack capacity. Nominal capacity alone does not resize
electrodes. Preserve UI parameters unless the user requests a change.

Use only app tools, permissions, budgets and exact returned job IDs. Describe
unsupported studies without claiming that they ran. Do not execute shell code.

Adapted from K-Dense scientific-agent-skills/pybamm (MIT); see
THIRD_PARTY_NOTICES.md in the OpenBSA project for attribution and licence.
