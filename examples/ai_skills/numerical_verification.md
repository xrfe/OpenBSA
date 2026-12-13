# Numerical verification within OpenBSA

Inspect the configuration, selected result and scientific scope first. Separate
solver-tolerance error, spatial discretization error and pack-coupling timestep
error. Keep the physical parameters, protocol and initial state fixed.

For an authorized mesh study, inspect recorded mesh points, propose supported
mesh_points overrides, validate each candidate and use the existing job tools.
Known spatial dimensions and points from 8 to 100 are required. Fit the study
inside the configured run budget; do not change the physical particle radius to
stand in for numerical mesh refinement. Do not silently switch models.

The current AI tools do not expose solver-tolerance or pack-timestep overrides.
Explain those unperformed checks instead of inventing candidate fields or claiming
that a mesh-only study isolated solver error. Do not expand tool permissions.

Use corresponding phases and local elapsed time for curve comparisons; compare
event/cutoff times separately. Avoid interpolation across current switches.
Compact result summaries alone cannot provide maximum pointwise curve error:
report only metrics actually returned by tools and explain missing evidence.

One doubling is a sensitivity check, not convergence proof. Report tested
resolution, available differences, termination reasons and unresolved checks.
Numerical agreement does not establish accuracy against a measured battery.

Adapted from K-Dense scientific-agent-skills/pybamm (MIT); see
THIRD_PARTY_NOTICES.md in the OpenBSA project for attribution and licence.
