# Modular composite and degradation implementation

Status: research implementation, 2026-10-19. Fresh and degraded paths have been
tested with actual PyBaMM 25.8 solves. The material extension passed 234 tests
before the coin changes. The isolated 8051 browser preview also completed a real
graphite/Li coin run (7.2 s simulated, 6.3 s wall time). See the roadmap and current
test artifacts for final regression results; scientific calibration remains a
release gate. The earlier 198-test result predates this extension.

Coin now explicitly means a half-cell in this application. See
[COIN_HALF_CELL.md](COIN_HALF_CELL.md) for working-electrode selection, projected
disc area, stack/casing dimensions and the through-thickness model's limits.

## Modules

- `modules/simulations/degradation.py`: mechanism registry, compatibility policy,
  model options, dimensional parameter overrides and audits for SEI, plating,
  stress-driven LAM and Paris-law cracking. PyBaMM owns their governing equations.
- `modules/simulations/composite.py`: two negative phases, physical parameter
  mapping and lithium-inventory-conserving initialization/capacity calculation.
- `modules/simulations/parameter_functions.py`: serializable constitutive adapters.
- `materials.py`: canonical material names, topology and UI/backend capability policy.
- `half_cell.py`: explicit working-electrode domain conversion and SOC/capacity.
- `research_materials.py`: clearly assumed LTO and silicon mechanics extensions.
- `equilibrium.py`: bounded OCP inversion, including depleted/saturated phases.
- `pybamm_compat.py`: narrow phase-name fix for SEI-on-cracks in PyBaMM 25.8.0.
- `p2d_parameters.py`: shared porous-electrode and thermal parameter wiring.
- `pybamm_simulation.py`: orchestration, solver execution and result extraction.

## Material and degradation matrix

| Electrode pair | Base bundle | Mechanisms |
|---|---|---|
| Graphite/NMC | Chen2020 when fresh; OKane2022 with ageing | SEI, plating, graphite LAM, graphite cracking, combinations |
| Graphite/silicon–NMC | Chen2020_composite + research ageing extension | SEI, plating, LAM and cracking, separate active phases |
| Graphite/LCO | Marquis2019 | Fresh only |
| LTO/NMC | Labelled OpenBSA research example + OKane2022 | SEI, stress-LAM and cracking; plating excluded |
| Li metal/NMC | Chen2020 or OKane2022 working electrode + Xu2019 metal | Main plating/stripping reaction; SEI; no particle LAM/cracking or separate plating loss |
| Graphite, graphite/silicon or LTO versus Li | Working material mapped to positive solver domain + Xu2019 metal | Same working-material mechanisms; composite half-cell isothermal |

The same policy disables UI checkboxes, clears stale selections when switching
materials, validates imported parameter files and rejects incompatible backend
requests. LTO plating is excluded because this normal-insertion research example
does not model over-lithiation and has no validated LTO plating kinetics; this is
not a statement that plating can never occur in an abused LTO electrode.

The composite uses separate graphite/silicon diffusion, kinetics, particle radii
and active fractions, with shared electronic potential and electrolyte. Silicon
fraction means the share of total negative active material volume, not a mass
fraction or a fraction of the entire electrode. Total active fraction remains a
separate control. The negative capacity/density, diffusivity and exchange-current
controls apply to primary graphite. Secondary controls independently override
silicon radius, cmax, diffusivity, reference exchange current, LAM coefficient,
critical stress and Paris-law coefficient. Blank overrides use the declared
source/research values. The dynamic model uses graphite's OCP and silicon's
separate lithiation/delithiation OCPs with PyBaMM's current-sigmoid selection.
This direction-dependent model does not have persistent path-memory hysteresis.

PyBaMM's single-phase eSOH initialization is not used for the composite. The new
initializer solves common negative equilibrium potential, specified cell voltage,
and total particle lithium conservation at each endpoint. Initial SOC is the
fraction of transferable charge between these voltage endpoints. It checks
nonlinear residuals, bounded stoichiometries and positive capacity, and fails
inconsistent inventories rather than substituting a nominal capacity. This new
closure includes a bounded complementarity approximation: depleted/saturated
phases stay at a stoichiometry bound while other phases continue responding.
Initialization follows the first active current's silicon OCP branch; capacity
and SOC are consequently branch-dependent. Broader sensitivity/refinement and
measured endpoint validation remain release gates.

## Degradation controls

- `sei_rate`: EC-reaction-limited kinetic coefficient, m/s.
- `sei_diff`: EC diffusivity through SEI, m²/s.
- `plating_rate`: partially reversible lithium plating coefficient, m/s.
- `dead_li_growth`: constant first-order plated-to-dead lithium conversion, 1/s.
- `lam_coefficient`: graphite stress-LAM proportional coefficient, 1/s.
- `lam_critical_stress`: graphite critical stress, Pa.
- `crack_length_m`: initial graphite crack length, metres, below particle radius.
- `cracking_multiplier`: dimensionless multiplier on the source temperature-
  dependent graphite Paris-law coefficient. Other crack geometry and mechanical
  constants remain explicitly those of OKane2022.

LAM uses tensile hydrostatic particle stress and the source exponent. Cracking
uses tensile tangential stress. Selecting SEI and cracking also enables SEI on
cracks. Cathode mechanics/LAM are disabled in full cells. In a negative-material
half-cell, working material and its mechanics are explicitly moved to the
positive solver domain; result names/provenance identify that convention.
Inactive saved degradation controls are audited and do not alter a fresh model.
The old per-cycle rates/fractional crack depth are not dimensionally equivalent;
imports selecting those legacy controls are rejected rather than reinterpreted.

## Research assumptions and limits

### Equation coupling

SEI growth uses `dL_SEI/dt = -Vbar_SEI*j_SEI/(z_SEI*F)` and removes the
corresponding lithium from the cyclable inventory. Film resistance and particle
surface area feed back into the electrochemical reactions. With cracking, new
area has its own SEI state and the spreading term `(dl_cr/dt)/l_cr*(L_initial-L)`.

Porous-electrode plating is a separate bidirectional side reaction. Plated
lithium accumulates from its Faradaic current, can strip back, and converts to
dead lithium with the selected first-order rate. Both composite phases have
independent states and phase-specific kinetic parameter references; the same
UI coefficient may intentionally set both. It is not added to the metal main
reaction, which already represents metal deposition/dissolution.

Stress-LAM uses `d(eps_active)/dt = -beta*(max(sigma_h,0)/sigma_critical)^m`,
where `sigma_h=(sigma_r+2*sigma_t)/3`. Changing active volume changes reaction
area and available capacity; lithium in disconnected active material is tracked
as lost lithium. Each composite phase has its own mechanics and active fraction.

Cracking uses `K=b*max(sigma_t,0)*sqrt(pi*l_cr)` and
`dl_cr/dt=k_cr*K^m/3600`, retaining PyBaMM's hour normalization. Crack growth
increases exposed area, enabling additional SEI when both modes are selected.
The phase-name compatibility fix changes key lookup, not these equations.

Graphite, silicon and LTO share porous intercalation conservation equations but
have different OCP, site capacity, transport and strain laws. Lithium metal is
a planar interface with `U_Li=0 V` and Butler–Volmer main plating/stripping; it has
no spherical intercalation concentration or particle active-fraction state, so
these particle LAM/cracking models cannot be attached to it.

LTO uses `U=1.55 + 0.02*ln((1-x)/x)` V: an ideal lattice-gas plateau approximation,
not a fitted LTO OCP. Insertable-site cmax is derived from 175 Ah/kg and active
density 3510 kg/m³. Example radius is 1 µm, diffusivity 1e-14 m²/s, total volume
change 0.002, Young's modulus 100 GPa and Poisson ratio 0.3. Its partial molar
volume is 0.002/cmax. The research Paris law uses exponent 2 and coefficient
1e-20 in PyBaMM's exponent-2/hour convention; this explicitly assumed quadratic
law avoids fractional-power derivatives near LTO's essentially zero initial
stress. It is not a measured LTO fracture law. Other transport, thermal, SEI and stress-LAM coefficients
remain explicitly assumed OKane2022 example infrastructure. These are not a
measured LTO parameter set. The user requested this labelled research example.

The silicon ageing extension assumes E=50 GPa, nu=0.22, linear full-lithiation
volume change 3.0 and partial molar volume 3/cmax, critical stress 1 GPa,
stress-LAM coefficient 1e-9/s and a constant Paris-law coefficient 1e-28 in the
source m=2.2 convention. Other crack geometry and ageing coefficients are example
values carried from OKane2022. These assumptions are for sensitivity exploration,
not lifetime prediction. A small-strain elastic particle model cannot reproduce
large-strain silicon plasticity, stress relaxation, amorphization or contact
percolation. Independent phase OCP/diffusion is much better founded than this
assumed mechanics extension. Calibration and a suitable constitutive model are
required before interpreting predicted silicon damage quantitatively.

Metal is a lithium reservoir with fixed zero equilibrium potential and a main
Butler–Volmer plating/stripping reaction. It does not simulate finite-foil
depletion, dendrite morphology, short circuits, metal fracture or metal-specific
dead-lithium morphology. Negative-material half-cell voltage is always working
electrode potential versus Li, regardless of its position in the app's full-cell
anode/cathode selectors. Positive measured current lithiates the working material;
protocol input retains positive-charge/negative-discharge convention.

PyBaMM 25.8 has two relevant implementation limitations. Its SEI-on-cracks RHS
omits phase names; a narrow application subclass repairs those two key lookups.
Its surface-form composite half-cell thermal gradients have incompatible edge
shapes; those half-cells explicitly use an isothermal model. No thermal evolution
is claimed for that path, and provenance/audit records the restriction. Native
half-cell total-lithium diagnostics also need independent spatial-integral
verification before conservation claims; metal exchanges lithium with the working
electrode and full-cell closed-inventory assumptions do not apply.

Crack-growth kinetics are regularized at an unresolvably small stress intensity:
`K^m` is evaluated as `max((K^2+Kreg^2)^(m/2)-Kreg^m,0)` with
`Kreg=1e-12 Pa.sqrt(m)`. Crack lengths are protected against nonphysical negative
Newton trial values. This avoids PyBaMM 25.8's fractional-power initialization
failures around signed zero. Tests verify zero growth in compression/at zero
stress, a finite zero-stress derivative, and agreement with the unregularized
Paris law to 1e-12 relative accuracy at resolved tensile stresses.

## Validation gate before release

1. Material solver tests execute in the existing Python environment; keep them
   passing alongside the full regression suite.
2. Verify actual mechanism growth and rate sensitivities, including cycle tests.
3. Verify composite SOC endpoints, inventory conservation, phase redistribution,
   voltage/SOC sensitivity, and mesh convergence across UI ranges.
4. Run the full regression suite; verify history serialization and UI save/load.
5. Browser verification covers coin working-role switching, material gating and
   one completed run; broader browser/interaction and performance checks remain.
6. Calibrate against measured cell ageing and composite hysteresis data.

References: installed PyBaMM 25.8.0 source; [LAM/composite examples](https://docs.pybamm.org/en/v25.8.0/source/examples/notebooks/models/loss_of_active_materials.html)
and [coupled degradation](https://docs.pybamm.org/en/v25.4.1/source/examples/notebooks/models/coupled-degradation.html).
