# Physical P2D / DFN parameter audit

This build uses PyBaMM's actual Doyle–Fuller–Newman equations: through-thickness
solid/electrolyte charge conservation, electrolyte mass conservation and radial
solid-particle diffusion, coupled to a lumped thermal balance. It is a single-cell
model with uniform current collectors. The graphite baseline has one active phase;
the later graphite/silicon extension has two negative phases with independent
OCPs and parameters. LTO research and lithium-metal half-cell paths are described
in [modular degradation/material scope](MODULAR_DEGRADATION.md). Composite half-cell
thermal evolution is explicitly disabled for the installed PyBaMM version. It does
not infer a jelly-roll or electrode area from the external can dimensions.

## Wiring contract

The complete path is UI → structured input snapshot → `SimulationConfig` →
strict physical parameter adapter → processed PyBaMM model → solution → history.
`modules/simulations/p2d_parameters.py` supplies the constitutive closures and
rejects unrecognized physical controls. Updating arbitrary, unused PyBaMM names
with `check_already_exists=False` is no longer accepted as evidence of wiring.

Every supplied control receives a status in the run's
`_provenance.parameter_audit`: applied, derived, constraint, configuration,
parameter source, characterization or inactive. Saved histories retain this audit;
numerical reports include configuration and provenance. Legacy runs without an
audit remain legacy runs; their displayed UI settings do not prove application.

| UI controls | PyBaMM parameter / physical role | Conversion / closure |
| --- | --- | --- |
| `an_thk`, `ca_thk`, `sep_thk` | Negative/positive electrode and separator thickness | µm → m |
| `an_part`, `ca_part` | Negative/positive particle radius | µm → m |
| `an_amvf`, `ca_amvf` | Active-material volume fractions | % → fraction |
| `an_por`, `ca_por`, `sep_por` | Porosity | % → fraction |
| `an_bvf`, `ca_bvf` | Binder/additive residual volume | Constraint: active + pores + binder/additives = 100%, within 0.5 percentage points; not an independent fourth phase |
| `an_sigma`, `ca_sigma` | Electrode electronic conductivity | S/m; bundle solid-transport closure retained |
| `an_D_eff`, `ca_D_eff` | Negative/positive particle diffusivity | m²/s, normalized at particle stoichiometry 0.5 and bundle reference temperature |
| `an_i_ref`, `ca_i_ref` | Electrode exchange-current density functions | A/m², normalized at stoichiometry 0.5, supplied initial electrolyte concentration and reference temperature |
| `an_tau`, `ca_tau`, `sep_tau` | Electrolyte tortuosity factors | Dimensionless factor ≥1; transport efficiency is porosity / factor |
| `an_qs`, `ca_qs` | Maximum solid concentrations | Full-site specific capacity; mAh/g is numerically Ah/kg |
| `an_rho_active`, `ca_rho_active` | Active-phase density used with specific capacity | kg/m³; not the porous electrode's bulk thermal density |
| `sep_rho` | Separator thermal density | kg/m³ |
| `elyt_conc` | Initial electrolyte concentration | mol/L → mol/m³ |
| `elyt_cond`, `elyt_diff` | Bulk electrolyte conductivity and diffusivity | S/m and m²/s, constant overrides; pore transport efficiency is applied separately |
| `cu_thk`, `al_thk` | Current-collector thickness | µm → m; stack geometry and thermal inertia |
| `kappa_eff_cc` | Total heat transfer coefficient | W/(m² K); despite its legacy ID, this is a cooling coefficient, not collector electrical conductivity |
| `ambient_temperature` | Ambient and initial cell temperature | °C → K |
| `electrode_area_cm2` | Electrode width × bundle electrode height | cm² → m²; blank retains bundle area; no assumed can-to-active-area conversion |
| `cell_d`, `cell_h` | Cylindrical case volume and complete external cooling surface | mm → m; cylinder formulas |
| `pris_L/W/T`, `pouch_L/W/T` | Rectangular case volume and external cooling surface | mm → m; rectangular-prism formulas |
| `coin_d`, `coin_h` | Coin case volume and external cooling surface | mm → m; projected disk overlap sets half-cell reaction area. See [Coin half-cell](COIN_HALF_CELL.md). |
| Material selections | Parameter source | Graphite/NMC starts from Chen2020; Graphite/LCO uses Marquis2019. See [Scientific scope](SCIENTIFIC_SCOPE.md) for other recipes. |
| Phase selection, currents, voltage cutoffs, times, cycles, custom CSV | PyBaMM experiment | Protocol hours and charge-positive input current converted to PyBaMM; output current is discharge-positive |

The specific-capacity relation is

`c_max [mol/m³] = 3600 * rho_active [kg/m³] * q_specific [Ah/kg] / F [C/mol]`.

This is **full-site** capacity for the OCP curve's stoichiometric interval 0–1,
not a measured usable capacity over a restricted voltage window. Do not enter
practical mAh/g data as full-site data without calibration. Initial solid
concentrations are rescaled to preserve the reference stoichiometries when c_max
changes. The electrode SOH solver then initializes the requested SOC and computes
usable cell capacity from electrode inventories, OCP curves and voltage cutoffs.
It replaces the former unrelated nominal-capacity value for C-rate reporting.

The default active-material densities (2260 and 4800 kg/m³) are editable example
values. Bulk electrode thermal densities and heat capacities remain separate
bundle properties. The default cathode active fraction is now 60%, correcting
the previous 65% + 35% pores + 5% binder = 105% inconsistency.

Area is total across the bundle's parallel electrode count, not the external
case footprint. A minimum consistency check rejects electrode/separator stack
volume greater than the case volume. It does not reserve space for casing,
collectors, tabs or a winding core. The cylindrical example now uses 21×70 mm;
the former 18.6×65 mm envelope was too small for the default bundle's stack.
Small coin cells require an explicit, consistent electrode area and current.

Diffusivity/exchange-current reference overrides scale the bundle functions;
their concentration, stoichiometry and temperature dependence is retained when
the bundle provides it. Constant bundle diffusivities remain constant. These
overrides do not invent activation energies, OCP curves or electrolyte chemistry.

## Degradation controls

Selecting SEI or plating for Graphite/NMC explicitly selects the **OKane2022**
example degradation bundle. The chosen source is recorded in provenance; it is
not an error fallback. Those options are not enabled for Graphite/LCO or ECM.

| Control | Executed closure |
| --- | --- |
| `sei_rate` | SEI kinetic rate constant [m/s], EC reaction-limited SEI model |
| `sei_diff` | EC diffusivity [m²/s] through SEI in the same model |
| `plating_rate` | Lithium plating kinetic rate constant [m/s], native plating/stripping exchange functions |
| `dead_li_growth` | Constant first-order plated-to-dead-lithium conversion rate [1/s], partially reversible plating |

The constant dead-lithium conversion is an explicit UI-selected closure, not the
bundle's original SEI-thickness-dependent decay law. All coefficients require
cell-specific calibration; passing numerical tests does not validate ageing.

Compatible recipes support stress-driven LAM and cracking. The composite
Graphite/Silicon model uses separate phase parameters, including secondary radius
and fraction controls. See [modular degradation](MODULAR_DEGRADATION.md) for
model, chemistry, and calibration limits.

Viscosity and solvent ratio are disabled as solver controls and explicitly stored
as characterization metadata. DFN uses measured electrolyte conductivity,
diffusivity and the bundle's thermodynamic/transport functions; viscosity or EC
percentage alone cannot uniquely determine those functions. Hidden ECM controls
are similarly labeled inactive in the physical-model audit. The [pack demo](PACK_IMPLEMENTATION.md)
has its own restricted solver path.

## Numerical verification

- Full populated UI defaults solve the actual DFN equations.
- Real sensitivity solves verify voltage changes for solid diffusivity,
  exchange-current reference, three pore tortuosities, electrolyte conductivity
  and diffusivity, electronic conductivities and electrode area.
- Cooling, separator density and both collector thicknesses change solved
  temperature. Doubling electrode area doubles derived usable capacity.
- A 2 A, 180 s discharge transfers 0.1 Ah from negative-electrode lithium within
  1e-6 Ah. Relative total-lithium drift is below 1e-6 with side reactions off;
  positive electrolyte concentrations and nonuniform spatial gradients are checked.
- The current defaults use PyBaMM's model mesh and the default IDAKLU tolerances.
  With PyBaMM 26.10.1.1 the main DFN spatial and radial grids use 20 points,
  with rtol=1e-4 and atol=1e-6. Backend `mesh_points` overrides accept known
  spatial variables with 8–100 points. Mesh and tolerances are recorded.
- On the 180 s audit case, the default mesh differed from an 80/100 comparison
  by 9.85 mV. An explicit 40/80 mesh differed by 0.51 mV on the same case.
  The case-specific 2 mV comparison is checked for the explicit finer profile.
  See [the readiness audit](PRODUCTION_READINESS_AUDIT.md#findings).
- SEI, plating and their combined DFN cases execute with their supplied controls.
- Serializable constitutive adapters allow save/reload of physical and ECM runs;
  parameter JSON round trips preserve new fields and invalid imports do not
  overwrite a working configuration. Geometry/model redraws preserve values.

Tests: `tests/test_p2d_wiring.py`, `tests/test_parameter_io.py`, the complete
regression suite, and a browser run in the isolated preview. Experimental cell
validation, calibrated ageing, composite electrodes and coupled pack physics
remain outside this verified scope. External case dimensions, electrode area
and material inventories must describe the same actual cell; the UI does not
derive winding, tab, packing or casing mass from a shape selection.

Historical foundation evidence: **198 passed, 16 warnings** before the material
extension. Latest results are recorded in `test-results-current.txt`. The custom CSV preview uses uploaded values,
including zero-current rests; it does not substitute a generated waveform.
The final browser CCCV run completed in 10.3 seconds, saved and reloaded from
history, with 49 audited configuration entries and a derived usable capacity of
2.246 Ah for the example inputs. This timing is one measured run, not a general
performance guarantee. The rebuilt wheel also passed isolated parameter
processing/serialization and HTTP page/CSS smoke checks.

Primary implementation references: the pinned PyBaMM 26.10.1.1 source,
[DFN model](https://docs.pybamm.org/en/stable/source/api/models/lithium_ion/dfn.html),
[tortuosity-factor convention](https://docs.pybamm.org/en/v25.6.0/source/api/models/submodels/transport_efficiency/tortuosity_factor.html),
and the bundle definitions shipped with PyBaMM. Future library upgrades require
re-running the wiring and numerical checks.
