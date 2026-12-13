# OpenBSA module architecture

The existing folders remain the ownership boundaries. Presentation, domain
definitions and infrastructure implementations have separate entry points inside
those folders. This is a modular application, not a dynamically loaded plugin host.

## Dependency direction

```text
Dash callbacks / AI tool adapter / job worker
                    |
              composition.py
                    |
       application.simulation.SimulationService
                    |
          core.ports (injected interfaces)
                    |
     existing queue / PyBaMM preflight / simulation runner
```

`core` and `application` import neither Dash/Flask nor PyBaMM, SQLite or providers.
Only the composition root selects concrete adapters. The application service can
be tested with ordinary fake queues and runners, without a browser or solver.

## Ownership and entry points

| Folder | Owns | Domain/metadata entry points |
|---|---|---|
| `core` | Framework-independent interfaces and immutable feature descriptions | `ports.py`, `features.py` |
| `application` | Validation, submission and execution use cases | `simulation.py` |
| `geometry` | Geometry control identities and dimensions | `features.py`; existing `*_ui.py` remain presentation |
| `models` | Model capabilities and degradation feature declarations | `features.py` |
| `parameters` | Parameter identities, SI bindings, material compatibility and data classes | `features.py`, `material_policy.py`, `contracts.py` |
| `protocols` | Protocol data, generation and parsing | `contracts.py`, `manager.py`, `*_engine.py`, `features.py` |
| `simulations` | Simulation request/result contracts and physical-engine adapters | `contracts.py`, `preflight.py`, existing PyBaMM/pack/material implementations |
| `results` | Canonical measured-result contract, units and source variables | `contract.py`, `features.py`; history/export remain here |
| `callbacks` | Dash input/output wiring and lifecycle presentation | Existing callbacks consume catalog projections/application services |
| `ai_chat` | Provider adapters, permissions, turn lifecycle and tool interface | `context.py` uses catalog fields; `tools.py` calls shared use cases |
| `visualizations` | Rendering, display sampling and scientific plot presentation | Existing rendering modules |
| `validation` | Physical-input validation and its separate tooltip helpers | `validate.py` |
| `log` | Log presentation | Existing log UI |

`catalog.get_registry()` assembles **module-owned** metadata once. It imports no
Dash, NumPy, PyBaMM or provider clients and creates no cache files. It returns a
read-only snapshot. Do not add physics equations, network calls or UI builders to
the catalog. `composition.py` is the infrastructure composition root, outside the
inner layers.

## Sources of truth

* Model constructors/capabilities: `models/features.py`, consumed by the PyBaMM
  factory and simulation admission checks.
* Degradation parameter identities and base options: `models/features.py`.
  Coupled mechanics/SEI rules remain explicit in `simulations/degradation.py`.
* Material recipes, supported pairs, degradation eligibility and voltage
  windows: `parameters/material_policy.py`. The resolver identifies the
  canonical pair, topology, base bundle, overlays and recipe revision.
  `simulations/materials.py` is a compatibility re-export, not a second policy.
* Built-in material-to-bundle mapping, saved parameter fields and direct
  SI conversions: `parameters/features.py`.
* Geometry dimensions/coin defaults: `geometry/features.py`.
* Material UI property data/defaults: `parameters/material_defaults.py`.
  `constants.MATERIAL_PROPERTIES` and older UI/package imports remain aliases.
* Geometry arithmetic: `geometry/calculations.py`; UI volume uses mm3, while
  the physics envelope and concentric-disc overlap helpers use SI units.
  Solver adapters retain validation, parameter updates and audit records.
* Ordered degradation capture fields: `models/features.py` defines
  `DEGRADATION_CAPTURE_FIELDS` and `DEGRADATION_CONTROL_KEYS`, consumed by input
  collection, Run/parameter callbacks and catalog field projections.
* Structured configuration assembly: `simulations/configuration.py`, shared by
  UI and AI capture without loading PyBaMM. A null requested capacity asks the
  worker to resolve it. The legacy `sim_manager` entry point preserves the
  previous source-capacity lookup for direct Python callers.
* Physical preparation: `simulations/preparation.py` builds the model, applies
  the resolved recipe and overrides, initializes SOC and capacity, and selects
  the experiment, mesh and solver. AI physical preflight and the worker use the
  same path. Pack preflight shares the pack protocol and cell setup without
  running the coupled solve. ECM bindings are explicit in `ecm_parameters.py`.
* Result sources and units: `results/features.py`. Numerical definitions and
  integration remain in `results/contract.py`.
* Named field projections for saving, AI capture/overrides and Run reset are
  assembled by `catalog.py`. Their ordering is a compatibility contract.

The same configuration keys and schema version remain in use. Existing imports
from `sim_manager`, `result_contract`, `protocols_ui`, `parameters_ui` and package
facades remain valid through aliases. History files are not rewritten by this
refactor. Package facades load implementations only when requested.

## UI and AI guarantees

UI builders, component IDs, CSS, theme and layout are not generated by the
registry. Existing callback interfaces and the single Run button remain intact.
Registered metadata does not grant AI permission: the AI parameter projection,
tool modes, cycle/run/time limits and session ownership remain enforced. AI
submission still passes through candidate validation and the isolated job queue;
it cannot execute Python, load arbitrary plugins, or mutate UI controls.
`ai_chat/feature_access.py` is the explicit write allowlist. Adding a saved control
does not automatically extend that allowlist; capture and execution permission
are different contracts.

The worker retains final validation, scientific execution, result provenance and
history handling. The registry revision identifies metadata; it is not a claim
that a changed scientific parameterization can reproduce an older result.

The existing selectors project the recipe policy. Material transitions replace
unmodified starting values, carry numerical overrides forward, and keep
imported electrode overrides explicit. With no import marker, a value equal to
the previous recipe default follows that default on a material change. Coin
still allows working-electrode selection before the lithium counter electrode
is set. Admission requires the final pair to be valid. If a retained edit makes
the new configuration physically infeasible, preflight or the worker reports
the error with the existing error path.

Results preserve submitted configuration beside the effective result
configuration, the recipe revision, actual model options, capacity source,
voltage guards, and parameter audit. Audit entries identify mapped model
symbols and effective scalars where applicable. A parameter with no direct
symbol may act through geometry, another derived parameter, or initialization.
Model symbol presence alone does not establish scientific sensitivity.

Cell DFN runs use the installed PyBaMM model's default spatial mesh and
`IDAKLUSolver()` tolerances. Explicit `SimulationConfig.mesh_points` overrides
remain available; result provenance records the actual mesh and tolerances.
The finer-mesh accuracy regression opts into its own mesh. Numerical
convergence remains specific to the chosen case. Ordinary full-cell DFN uses
differential surface form, which resolves capacitive interfacial current.
Lithium-metal half cells retain their established formulation. The versioned
LG M50 profiles retain their validated cycling equations.

## Adding a parameter set

A PyBaMM bundle is a named collection of values and constitutive functions.
An OpenBSA material recipe selects that source and defines the topology,
voltage window, ageing eligibility and any parameter overlays. The supported
full cells and lithium-metal half-cells use explicit component recipes in
`simulations/parameters/recipes/`. The component modules declare ownership
of the solver keys and retain the pinned PyBaMM values and functions. The
composite recipe keeps primary graphite and secondary silicon separate,
including silicon's two OCP branches. The LTO/NMC recipe combines the
LTO research assumptions with the existing O’Kane full-cell source.
The ageing overlays reuse explicit SEI, plating and mechanics key groups.
Graphite/LCO and the LCO half-cell share the Marquis2019 stack assembly.
The half-cell recipe assembles the existing working-electrode stack and
supplies the Xu2019 lithium-metal counter electrode as a separate component.
The worker loads the recipe through `simulations/pybamm_parameters.py` and
applies the UI-to-SI bindings and closures in `simulations/p2d_parameters.py`.
UI and AI share this preparation path.

1. Use a bundle shipped with the pinned PyBaMM version or register a
   trusted application package under PyBaMM's `pybamm_parameter_sets`
   entry-point group. Its factory returns the PyBaMM parameter dictionary.
2. Add its chemistry mapping to `MATERIAL_PARAMETER_SETS` in
   `parameters/features.py`. Add material selector metadata, control defaults
   and voltage/ageing rules when introducing a new chemistry.
3. Verify the parameters consumed by each advertised model. Ordinary
   full-cell DFN requires both electrode double-layer capacitances
   in F/m², alongside the transport and kinetic properties.
4. Test UI, AI, solver and history provenance for the new recipe. For a
   second calibration of an existing chemistry, add a versioned opt-in
   profile in `parameters/cell_profiles.py` and wire its physical overlay
   into preparation while retaining the original recipe.

Opening a Parameters JSON file loads supported UI fields or a registered
profile reference. This import does not register a new PyBaMM bundle.

## Extending a feature

1. Add its declaration to the owning folder's `features.py`, including controls,
   consumed parameter names/units, model capabilities or result sources.
2. Add a trusted implementation in the appropriate domain/engine module.
3. Update compatibility policy and explicit coupled-option rules. Conflicting
   declared options fail rather than being silently overwritten.
4. Add the field to the intended catalog projections only. Backend fields are not
   automatically AI-accessible or persisted. Keep existing field order stable.
5. Add UI controls only if requested, using existing layout/style conventions.
6. Test supported/unsupported combinations, UI/AI configuration parity, numerical
   behavior, ownership and serialization. Run architecture and UI contract tests.
   When metadata changes intentionally, bump the catalog revision and add an
   explicit compatibility test; do not silently rewrite an old contract fixture.

New physics still requires scientific validation and its own parameter recipe.
Registering a model does not establish calibration, accuracy or pack support.

## Verification

`tests/test_architecture.py` checks dependency direction, lightweight imports,
immutable registration, injected use cases and pre-refactor metadata equivalence.
`tests/fixtures/architecture_contract_v1.json` records the previous field order,
source names, capabilities and SI scales, so migrations cannot silently drop or
reinterpret controls. Existing solver, history, UI and AI lifecycle regressions
remain authoritative.
