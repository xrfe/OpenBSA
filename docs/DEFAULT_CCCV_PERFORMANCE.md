# Default CCCV latency and warning investigation — 2026-10-21

This is a historical profile of the former finer mesh. See the [current
numerical settings and comparison](P2D_PARAMETER_MAP.md#numerical-verification).

Latest observed job: `dc672d6c40b143f082b33ae1a145d647`, DFN Graphite/NMC,
default cylindrical UI fields, charging only, no degradation. Queue wait was
0.0137 s and worker wall time 10.9263 s. These are computation timings, not a
claim of browser frame-rate measurement.

The profiling script reruns that saved configuration in isolated history storage
under `cache/default-cccv-profile`, leaving the app's UI, defaults, jobs and saved
History Solutions unchanged. Evidence: `default-cccv-profile.json`,
`test-results-default-cccv-profile.txt`, `scripts/profile_default_cccv.py`.

## Latency

| Component | Measured time |
| --- | ---: |
| Cold scientific/application imports | 3.53 s |
| Main PyBaMM Simulation.solve, including setup and stepping | 2.83 s |
| Native integration within that solve (not additive) | 0.77 s |
| Extracting result fields and diagnostics | 2.07 s |
| Saving PyBaMM solution history | 0.80 s |
| JSON serialization after the simulation pipeline | 0.37 s |

The profiled post-import simulation pipeline was 6.16 s. Each UI job launches a
fresh isolated Python process, so cold imports recur. The remaining pipeline time
includes model/parameter initialization, checks and thread-monitor granularity.
The stage timings are nested; do not add native integration to Simulation.solve.
Scheduling, serialization and monitor delay explain why job wall time exceeds
the isolated pipeline measurement.

Current DFN defaults use 40 through-thickness points and 80 particle-radius
points, with rtol=1e-7 and atol=1e-8. Extracted results serialize to about 20 MB,
including spatial diagnostic arrays. Those arrays stay server-side via the result
reference transport; 20 MB is not a measured browser response payload.

Controlled post-import comparisons:

- Current DFN: 6.16 s, approximately 20 MB of extracted result JSON.
- DFN with 20 through-thickness / 40 radial points: 2.68 s, approximately 10 MB,
  but the maximum sampled/interpolated voltage difference from the finer run was
  **19.5 mV**. This does not satisfy a 2 mV requirement and is not a recommendation
  to reduce the global mesh. One mesh comparison is not a convergence study.
- SPM: 0.94 s, approximately 8.7 MB. It is an approximate model, not an identical
  replacement for DFN. A fresh worker still incurs import/launch overhead.

## Why the run completes with a warning

CC reached 4.2 V after 951.20 simulated seconds. CV then ran for its maximum
7200 simulated seconds. Current was still -0.23220 A (positive-discharge result
convention), exceeding the requested 0.05 A magnitude cutoff. The solve completed
successfully and the protocol ended on its time limit. The app reports that
termination explicitly rather than claiming that the current cutoff/full charge
was reached.

The current UI cathode defaults have radius 8 micrometres and solid diffusivity
1e-15 m2/s. Installed Chen2020 uses radius 5.22 micrometres and diffusivity 4e-15
m2/s. The characteristic diffusion scale R^2/D is about 17.8 h for the UI pair
versus 1.89 h for the source pair. These are characteristic scales, not predictions
of required charging duration. The app's UI-default cell is a modified parameter
recipe, not the original Chen2020 cell.

A controlled change of **only ca_D_eff from 1e-15 to 4e-15 m2/s** reached 0.05 A
after 5690.73 CV seconds, inside the two-hour limit, with no warnings. It retained
all other UI inputs and took 6.18 s post-import. The unmodified source bundle also
reached the cutoff with no warnings. The single-parameter control establishes
that the low selected cathode diffusivity is sufficient to explain the long CV
tail in this particular configuration. It does not validate a physical cell or
justify replacing a user's measured diffusivity.

## Recommended implementation order

1. Avoid eager extraction/serialization of unused spatial diagnostics. Keep the
   full PyBaMM solution/history and obtain additional fields when requested.
2. Evaluate reusable worker initialization or bounded process reuse while retaining
   isolation, cancellation and failure recovery. This changes worker lifecycle and
   needs dedicated tests; it has not been applied in this investigation.
3. Supply a coherent, labelled default material recipe and expose the existing
   CV duration budget clearly. Do not suppress the warning, loosen the current
   cutoff silently or alter measured physical inputs to make a run look completed.
4. Offer explicit accuracy/performance presets only after mesh verification over
   representative chemistry, protocol and degradation cases. SPM is already the
   appropriate existing fast demonstration option where its assumptions apply.

No application physics, UI layout, numerical settings or default fields were
changed by this investigation.
