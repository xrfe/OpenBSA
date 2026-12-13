# Coupled pack demo implementation

Preserve the existing controls, layouts, colours, and simulation-button lifecycle.

- [x] Inspect existing controls and test installed liionpack compatibility.
  liionpack 0.4.0's integrator fails against PyBaMM 25.8 (`len_rhs_sens`).
- [x] Use liionpack circuit construction/MNA with public PyBaMM cell stepping.
- [x] Bound the demo size, supported physics, timesteps, and solve iterations.
- [x] Wire existing series/parallel, cooling, and interconnect fields end to end.
- [x] Support CC/rest and implement a separate pack-terminal CV controller.
- [x] Preserve per-cell outputs, measured electrical losses, and scope provenance.
- [x] Integrate existing worker, cancellation, plots, summary, export and AI paths.
- [x] Validate conservation, cell equivalence, imbalance, CCCV and UI contracts.
- [x] Record measured scope, limitations and reproducible demo instructions.

Initial topology: series-connected parallel groups, left terminal connections.
Bounded to 8 cells, 8 hours, and 2000 accepted integration intervals (with a
10-second default / 30-second maximum interval). The existing worker wall-time
limit still applies. Worst-case requested durations are checked before building
cells, even when an earlier voltage/current event could shorten the run.
Protocol current fields remain pack amperes. Voltage fields remain per-series-cell
targets, multiplied by series count for pack-terminal control; cell safety limits
remain individual cell voltages. This convention preserves existing input ranges.
No random imbalance is silently introduced. Optional explicit per-cell SOC values
are an API/testing input until an existing UI location can accommodate them.

Release work beyond this demo: larger packs, degradation/half-cell validation,
hardware BMS validation, spatial thermal propagation and fault modes.

## Run the demo through the existing UI

1. Choose Cylindrical, Prismatic or Pouch; enable the existing pack checkbox.
2. Keep the 2 series / 2 parallel defaults for this demo. Choose SPM or SPMe,
   Graphite and NMC, and disable degradation.
3. For a quick run, use Custom and upload `examples/pack_cc_rest_demo.csv`.
   It discharges at 1 pack A, rests, then discharges at 2 pack A, for 90 seconds.
   An unspecified initial SOC starts at 100% for discharge-first protocols.
4. For charging, use the existing CCCV charging controls. A 4.2 V target becomes
   8.4 V at the 2S pack terminals; current and current cutoff are pack amperes.
   An unspecified initial SOC starts at 0% for charge-first protocols.
5. Use the original Run button. The original amber hourglass/pulse, double-click
   cancel and terminal input-change lock apply. Completed demo runs carry an
   explicit research warning and use the existing warning outcome presentation.
6. The original dashboard has pack voltage/capacity, hottest cell temperature,
   final cell voltage range/spread and interconnect loss. Existing plot and export
   controls remain. Export creates a ZIP containing selected series, all per-cell
   series and metadata. History restores the same full-resolution measured data.

There are no new navigation panels or replacement controls. Existing detailed
cell diagnostic selections may be unavailable for packs; spatial cell fields
are not retained by this bounded demo. Full per-cell voltage/current/SOC/thermal
traces are retained. Cell order is parallel-major, series index within each
parallel column, matching liionpack's generated voltage-source ordering.

## Opt-in passive balancing

Select a supported pack configuration with at least two series groups. To enable
balancing, add this object to a parameter JSON and use the existing **Import
Materials** action. This is a complete minimal parameter file for the default
Graphite/NMC material pair. Existing geometry, model and pack selections still
apply. **Export Config** saves the imported balancing settings. Importing a
file without the object or using the existing **Reset** action turns balancing
off. For direct simulation requests, put the same object under
`SimulationConfig.parameters`. These values are illustrative simulation inputs.

```json
{
  "schema_version": 1,
  "model_type": "SPM",
  "pack_balancing": {
    "version": 1,
    "resistance_ohm": 40,
    "min_group_voltage_v": 3.8,
    "start_delta_v": 0.003,
    "stop_delta_v": 0.001,
    "max_cell_temperature_c": 45
  }
}
```

One switched resistor spans each series group's busbars. In 2S2P this creates
two bleed branches. A branch can switch on during charge when the measured
group voltage is above its minimum and exceeds the lowest group's voltage by
the start delta. The lower stop delta provides hysteresis. The hottest cell in
a group gates balancing for that group. Switch choices use accepted samples
and stay fixed during a nonlinear circuit solve. At rest and during discharge
all shunts are open. During CV the controller opens the shunts for the final
taper, then checks the cutoff against the solved pack-terminal current. It also
opens the shunts if a CV trial would exceed the preceding CC current envelope.

The existing ZIP export adds a balancing CSV for enabled runs with series-group
voltage, bleed current and power, plus total bleed power and cumulative bleed
energy. Group indices run from the negative to the positive side of the pack.
Connection losses and shunt dissipation are reported separately. The optional
interconnect heating model described below can feed connection losses into cells.
Shunt dissipation stays in the balancing results.

## Opt-in cell-to-cell heat transfer

For an SPM or SPMe pack, use **Import Materials** to load the following 2S2P
example. Select the desired model and enable the pack with the existing controls.
The example links cells 1–2 and 3–4. In the pack's parallel-major ordering, cells
1 and 3 belong to the first series group, and cells 2 and 4 to the second. Each
link describes physical contact, independent of electrical wiring. Set its
conductance in W/K from the physical assembly. The example conductance is
illustrative.

```json
{
  "schema_version": 1,
  "model_type": "SPM",
  "anode_material": "Graphite",
  "cathode_material": "NMC",
  "pack_initial_temperature_c": [30, 20, 30, 20],
  "pack_heat_transfer": {
    "version": 1,
    "links": [
      {"cells": [1, 2], "conductance_w_per_k": 0.5},
      {"cells": [3, 4], "conductance_w_per_k": 0.5}
    ]
  }
}
```

With no `pack_heat_transfer` object, each cell exchanges heat with the existing
ambient cooling model independently. To compare runs, re-import the same file
with that object omitted. The optional `pack_initial_temperature_c` list works in
both cases. It specifies one value per cell in the same order and leaves the
common ambient temperature unchanged. Press **Reset** to clear the imported
options. **Export Config** saves them. To enable passive balancing in the same
run, include the `pack_balancing` object in that file.

Each link delivers `G * (T_b - T_a)` watts into cell `a` and the opposite
power into cell `b`. The existing pack controller solves for electrical
currents and end-of-step cell temperatures together. PyBaMM receives the
converged heat inputs over that interval in its lumped cell energy balances.
The exported ZIP includes cell temperatures in the existing cells CSV and a
`solution_1_pack_thermal.csv` with signed link powers and per-cell net exchange.
A positive `heat_from_cell_2_to_cell_1_w` value means heat flows into cell 1.
The ZIP metadata records the links, their conductances and the starting
cell temperatures.

## Opt-in interconnect heating

Add this top-level object to a parameter JSON and load it with **Import
Materials**. You can include `pack_balancing` and `pack_heat_transfer` in the
same file. To compare runs, import the same file with just
`pack_interconnect_heating` omitted. **Export Config** saves the imported
object and **Reset** clears it.

```json
{
  "pack_interconnect_heating": {
    "version": 1,
    "connection_fraction": 1.0,
    "busbar_fraction": 0.5,
    "terminal_fraction": 0.25
  }
}
```

Each fraction is between 0 and 1. It specifies how much of the corresponding
resistor loss enters the cells. These values are illustrative. The existing
**Interconnect Resistance** control still sets electrical resistance. At each
step the circuit computes each resistor's Joule loss from its voltage drop
and resistance, `P = (ΔV)^2 / R`. The lumped allocation is:

- **Cell connection (Rc).** The connected cell receives the assigned share.
- **Busbar segment (Rb).** Cells attached to either endpoint share the
  assigned heat equally. An interior busbar can serve two series groups.
- **Terminal lead (Rt).** Cells attached to the corresponding pack busbar
  node share the assigned heat equally.

The assigned power and the signed cell-to-cell heat flow enter the same
PyBaMM cell energy balance. The CC/CV controller solves for the currents and
heat inputs together at the end of each interval and applies those inputs
across the interval. Unassigned power leaves the modeled cell system. The
model has no separate interconnect temperatures, thermal masses or
temperature-dependent resistances. The numerical resistance floor at a
requested 0 mΩ, the numerical Ri elements and balancing shunts contribute no
interconnect heat to the cells.

The results ZIP adds `solution_1_pack_interconnect_heating.csv` with total
circuit interconnect loss, the share entering the cells and the heat entering
each cell in watts. Metadata records the per-resistor allocation in the same
cell order as the existing pack export.

## Numerical formulation

Each cell uses the existing physical parameter mapper and SPM/SPMe model with
lumped thermal behaviour. Root trials integrate a constant candidate cell
current over the interval from the **same accepted checkpoint** using public
`Simulation.step`, never from an earlier trial. Only the converged state is
accepted. Retaining last states bounds solver-history memory.

For discharge-positive current, each numerical cell source is
`E_k = V_k(I_k, t_next) + R_ref I_k`, with `R_ref=0.05 ohm`.
The circuit includes the matching Ri element. Solving
`I_trial - I_MNA = 0` therefore cancels R_ref at convergence: electrochemical
polarization already in V_k is not counted twice. Liionpack's public
`setup_circuit` supplies the topology. OpenBSA factors the modified nodal
analysis matrix once per shunt state and updates its current and voltage
source terms for each trial. Regression tests compare the circuit results
against liionpack's `solve_circuit`.

CC/rest prescribe pack current. CV adds pack current as an unknown and the
residual `V_pack - Ns V_target = 0`. Root solves have at most 100 evaluations
and require cell-current residuals <=2 microampere. Charging CV is accepted only
within the preceding CC charging-current magnitude; reverse/discharge CV is
outside this demo. A CC time limit before the target explicitly skips CV and
records a warning, rather than applying an unbounded charging current.
Each recorded step distinguishes voltage target, current cutoff, duration limit
and cell safety termination. Reaching the CV duration before current cutoff
also produces a warning; it does not establish full charge.

Current changes have duplicate boundary timestamps, preserving exact pack CC
throughput integration. Cell SOC is coulomb-counted using each physical cell
capacity; the headline SOC is their mean. Output temperature is the hottest
cell, not a pack average. Integration uses piecewise constant converged currents;
the coupling timestep influences current-sharing transients. The 30-to-10-to-5 s
imbalance regression checks refinement, and 10 s is the default.

## Electrical and thermal input meaning

- `interconnect_res` is milliohm **per element**, used for each cell connection
  Rc, busbar segment Rb and terminal lead Rt. It is not total pack resistance.
  Zero uses a disclosed 1 nanoohm MNA floor. External loss is the sum of
  `deltaV^2/R` over these elements; numerical Ri elements are excluded.
- `pack_cooling` is total pack-to-ambient W/K. Every cell receives `H_pack/N`;
  PyBaMM's heat-transfer coefficient is `(H_pack/N)/A_cooling`. This overrides
  the single-cell heat-transfer setting in pack mode and is recorded in audit.
- Opt-in cell-to-cell conduction and interconnect heating add to PyBaMM's
  electrochemical heat sources. Enclosure thermal mass and shunt heat
  feedback remain outside the model.
- Individual cell limits default to 2.5–4.2 V and 60 degrees C. Protocol v_min/
  v_max override voltage limits. End-of-interval guard checks localize approaching
  limits to <=0.1 s intervals, with a 2 mV voltage tolerance. These numerical
  guards are not a validated BMS or a guarantee about within-step extrema.
- Pack capacity is Np times physical cell capacity. Gravimetric metrics remain
  unavailable without a measured pack mass including connections and enclosure.

## Dependency boundary

Install the optional backend with `pip install -e '.[pack]'` in the project
environment. The tested combination is PyBaMM 25.8.0 and liionpack 0.4.0. The
ordinary cell engine does not import liionpack. Upstream's manager integration
is not used or monkey-patched; no installed package files were changed.

Update 2026-10-21: the existing pack backend also passed its regressions on
PyBaMM 26.10.1.1, NumPy 2.4.6 and CasADi 3.8.1 as part of the 319-test release
suite. The public CasADi solver is deprecated upstream but remains supported
in this pinned environment; it was not replaced during the skill-guidance update.

Reference: [liionpack source](https://github.com/pybamm-team/liionpack),
[circuit implementation](https://github.com/pybamm-team/liionpack/blob/develop/liionpack/netlist_utils.py).
The project declares maintenance mode. This backend is deliberately a small
research/demo capability, not an experimentally calibrated pack product.

## Verification recorded 2026-10-20

- Full regression suite: **311 passed**, 22 dependency warnings, 325.71 s.
  Log: `test-results-pack-full.txt`. Final follow-up after controller caching,
  cutoff/termination reporting and labelling: **56 passed**, 6 warnings, 42.81 s;
  log `test-results-pack-release.txt`.
  Final history time-axis/result/UI checks: **15 passed**, 4 warnings, 4.77 s;
  log `test-results-pack-history-final.txt`.
- Tests cover 1S1P SPM/SPMe versus the existing cell engine, real 2S2P and 4S2P
  runs, KCL/power conservation, nonzero contact losses, unequal SOC/current
  sharing and rest circulation, timestep refinement, CV voltage/taper/current
  cutoff, skipped CV, worker completion, cancellation, history restore, export,
  AI summaries and original UI/button contracts.
- Live browser job `393429aa7d0046b8a729f2c96c67c2d7`: existing SPM/Graphite/NMC
  UI, 2S2P, 2.5 pack A, 4.2 V per-cell target, 5 W/K cooling and 1.5 milliohm
  interconnect elements. Finished in **150.5 s wall time**, while the regression
  suite was also running; this is an observed workload, not an isolated benchmark.
  It simulated 10297.5 seconds, reached **8.400 V**, charged **3.811 Ah** and
  reached at most **4.19914 V** / **25.023 degrees C** in a cell.
- The live CV stage ended at its 2-hour duration, at **0.381 A**, above the
  requested 0.05 A cutoff. This is not evidence of full charge. The final backend
  explicitly records/warns on this condition, with a regression for both CV
  duration and current-cutoff termination. Summary: `pack-demo-results.json`.
- Browser verified original amber/pulse/hourglass during running, disabled
  terminal button, four dashboard columns, unchanged palette, and measured
  pack indices. The project now opens the pack controls at 2S2P. Larger pack
  layouts remain available for geometry estimates within the existing controls.
- Final live history restore successfully plotted voltage/current using the
  original controls, with `Time [min]`, `Pack terminal voltage [V]` and
  `Pack current [A]` axes.

The screenshots below show a repeat of the same 2S2P CCCV configuration from a
fresh browser session.

![2S2P CCCV pack results dashboard](../pack-demo-dashboard.png)

![Pack terminal voltage and pack current versus time](../pack-demo-plot.png)
