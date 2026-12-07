# Coin half-cell contract

In OpenBSA, choosing **Coin** selects a half-cell. This is an application
convention: a coin casing can also contain a full cell in real experiments.

Use the existing Physical Parameters material selectors: Li-metal anode with a
cathode working material, or Li-metal cathode with an anode working material.
Both selectors remain editable under the existing mutual-exclusion rules.
Geometry selection preserves material choices. There is no separate role radio
control and no automatic material replacement. Before a coin solve, exactly one
selected electrode must be Li-metal; otherwise validation asks for that choice.
Legacy development snapshots containing a role field cannot override materials.

## Physical dimensions and mapping

- Working, lithium and separator disc diameters are independent, in mm.
- For concentric discs, projected reaction area is
  `A = pi * min(d_working, d_Li)^2 / 4`. This is one planar stack.
- A smaller effective-area override is allowed; an override larger than the
  overlap is rejected. Existing area overrides are preserved and validated.
- The separator must cover both electrode discs, and all discs must fit inside
  the casing. These are necessary geometric checks, not short-circuit predictions.
- Working-electrode, separator, lithium foil and current-collector thicknesses
  must fit within the separately entered available internal stack height.
- Casing diameter/thickness set the external volume and thermal envelope;
  casing volume is never converted into wound-electrode area.
- The original coin rendering is preserved as a schematic presentation. Its
  stylized internal layer proportions do not define solver layer thicknesses;
  the physical parameters and disc controls define the simulation dimensions.

PyBaMM represents the intercalating working material in its positive
half-cell domain, even when that material is graphite, silicon or LTO. The
lithium interface is the negative boundary, with its native main
plating/stripping reaction. Material labels in the UI describe the material's
usual full-cell role, not a second porous domain in this solver topology.
Reported voltage is working-electrode terminal voltage versus lithium metal,
including modeled transport/interface losses. Working-electrode SOC/capacity
comes from its accessible stoichiometry range, not a full-cell lithium balance.

Default 14 mm working and 15.6 mm lithium discs give approximately 1.539 cm²
reaction area. Currents must be chosen for the resulting small capacity;
full-size-cell ampere settings can produce extreme C-rates.

## Scientific limits

The model resolves through-thickness porous transport and radial diffusion
inside active particles. It assumes uniform projected current density and
concentric overlap. It does not resolve radial spreading across the discs,
edge effects, excess separator electrolyte, spring/contact pressure, dendrites,
or finite lithium-foil depletion. Foil thickness affects the modeled geometry
and interface transport; it does not implement an inventory-limited metal
moving boundary. Composite half-cells are explicitly isothermal because of
a PyBaMM 25.8 thermal discretization limitation. Coin pack simulation is disabled.

Collector properties follow their UI electrodes during domain conversion:
for an anode working material, its copper collector becomes the positive-domain
working collector and the opposite collector supports the negative lithium
interface. Both thickness controls remain independent in the stack fit check.

Material and ageing assumptions are recorded in
[MODULAR_DEGRADATION.md](MODULAR_DEGRADATION.md). LTO and silicon mechanical
extensions remain labelled research examples, requiring experimental calibration.

## Verification

`tests/test_coin_half_cell.py` covers topology enforcement, disc area, casing
volume, stack/disc validation, preservation of the original plot and existing
material selectors across geometry redraw, and actual DFN solves for graphite,
graphite/silicon, LTO and NMC working electrodes versus lithium.

The selector revision passed 37 focused tests spanning this module, parameter
save/load, visualizations and simulation regressions (`test-results-coin-selectors.txt`).
Browser checks confirmed editable Li-metal anode selection, followed by graphite
anode / Li-metal cathode selection, with no extra role controls. The original
renderer is used directly; physical disc-area calculations remain in the solver.
The full revised suite passed 254 tests with 21 warnings in 241.36 s
(`test-results-current.txt`, `test-results.xml`).
