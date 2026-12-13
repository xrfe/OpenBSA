# Scientific scope and verification

## Differential DFN and impedance

Ordinary full-cell DFN enables PyBaMM's `surface form: differential` with the
resolved parameter bundle's electrode double-layer capacitances. Lithium-metal
half-cell cycling and the versioned LG M50 cycling presets retain their
established surface formulations. Existing calibration and measured-accuracy
claims apply to the model formulation recorded with those results.

In **Results**, choose **EIS Nyquist** or **EIS Bode** after a full-cell DFN run with ageing off,
or select one such saved solution. Expand **EIS settings** to enter up to five
comma-separated SOC percentages and change the minimum and maximum frequency
in Hz. For example, enter `20, 50, 80` to overlay three curves. The defaults
are 50% SOC and 0.01 Hz to 10 kHz. Each curve uses 61 logarithmically spaced
frequencies over the selected range. The plot uses PyBaMM's frequency-domain
EIS solver at zero DC current and the recorded ambient temperature.
It uses the recorded configuration's parameter recipe and evaluates a fresh
equilibrium state. The preceding cycling endpoint and its degradation state
are outside this calculation.
Nyquist shows `Re(Z)` and `−Im(Z)` in mΩ with frequency in the hover label.
Bode shows `|Z|` in mΩ and signed phase in degrees on a shared logarithmic
frequency axis. The magnitude axis is logarithmic.
While either plot is displayed, **Export** downloads one CSV containing
all plotted SOCs. The CSV records SOC in percent, frequency in Hz, and real
and signed imaginary impedance in ohms. It uses the last successful sweep.
The model spectrum is a prediction. Experimental impedance qualification
requires a measured spectrum at a matching operating point.

This is an execution-support statement for the current development build. A
successful solve or numerical regression does not establish accuracy for a
particular physical cell, degradation mechanism or safety decision.

| Area | Current scope | Evidence / limitation |
| --- | --- | --- |
| SPM, SPMe, DFN | Single-cell electrochemical solves with lumped thermal option | Charging/discharging smoke tests; DFN conservation, sensitivity and mesh checks; experimental cell-reference validation pending |
| ECM | One or two RC branches; complete R2/C2 pair required | Independent constant-OCV RC transient checks, charging and discharging |
| CCCV | Selected charging/rest/discharging phases | Phase construction and real four-model charging tests |
| Pulse | One-hour charging pulse train at 0.01 Hz by default; optional constant-current discharge and rests | Frequencies and cycle counts are checked against the experiment step budget before queuing |
| GITT | 20 current steps per selected direction; default charge and relaxation intervals are 36 seconds each | Full timed pulses are recorded as completed, with voltage limits still active; diffusion fitting is not implemented |
| Custom CSV | CC, CV, Rest rows, or piecewise-constant current profile | Upload/config round trip and real ECM execution verified |
| Degradation | Material-dependent SEI, plating, stress-LAM and cracking | Graphite uses OKane2022 examples; silicon and LTO mechanics contain declared research assumptions; calibration pending |
| Lithium metal / half-cells | Metal counter-electrode Butler–Volmer reaction with working electrode on PyBaMM positive domain | No particle LAM/cracking on metal; SEI allowed. Composite half-cells are explicitly isothermal in PyBaMM 25.8 |
| Pack | Bounded coupled SPM/SPMe Graphite/NMC demo, up to 8 cells | Cached modified nodal analysis on a liionpack netlist and checkpointed PyBaMM cells with CC/rest, pack-terminal charging CV, and opt-in passive group balancing, cell-to-cell conduction and interconnect heating. The heating model assigns a specified share of circuit resistor losses to lumped cell heat balances. Ageing, faults and shunt heat feedback remain outside scope. See [pack scope](PACK_IMPLEMENTATION.md) |

The solver's UI and internal capability flags now reject ECM electrochemical
degradation and unsupported pack configurations. Unsupported protocol steps fail rather than
being dropped. Empty preset phases fail rather than becoming a default cycle.
LAM lithium loss is labeled in mol, matching the extracted PyBaMM variable.

## Chemistry and initial state

The executable native chemistry mappings are Graphite/NMC → Chen2020,
Graphite/LCO → Marquis2019, Graphite/LFP → Prada2013 and Graphite/Silicon–NMC → Chen2020_composite.

Graphite/LFP uses the 2.0–3.6 V Prada2013 reference window. The porous-electrode
models use isothermal operation because the source contains no complete thermal
parameterization. Ageing and pack simulation are unavailable for this pairing.
The built-in 2.3 Ah source describes the reference parameter set. In OpenBSA,
the editable electrode loadings and total active area determine porous-electrode
capacity. For named case geometries the starting active area is 1,200 cm²
when the electrode area field is blank. A supplied area must fit the case.
ECM uses the existing generic circuit with a chemistry-derived OCV by default.
This pairing has numerical verification against the upstream parameter set.

Graphite/LMO uses OpenBSA's `OpenBSA_LMO_v1` research recipe. It combines an
analytical LMO potential (Fors and Nilsson, 2018, Eq. 5.2) with the
existing transport and thermal inputs. The
reference stack assumes 1,000 cm² of active area and graphite/LMO lithium
inventory anchors of 0.80/0.65 before the equilibrium SOC solve. The 3.5–4.0 V
window can probe beyond the thesis simulation interval of 0.175–0.95.
Predictions there are extrapolations. The recipe is numerically verified. Its thermal inputs
and capacity have no measured cell qualification. Ageing and pack simulation
are unavailable for this pairing.
LTO/NMC uses an explicitly labelled ideal-plateau research example based on
OKane2022 infrastructure; Ecker2015 is not labelled as LTO. Lithium-metal
half-cells combine the selected working material with the Xu2019 metal interface.
Unsupported working materials fail explicitly. A selected bundle load error also
fails instead of switching chemistry. See [anode and half-cell implementation](MODULAR_DEGRADATION.md)
for exact assumptions, compatibility and limits.

These mappings identify the parameter source, not a calibration for arbitrary
electrode geometry. User changes require independent experimental validation.
For Graphite/NMC with SEI/plating selected, OKane2022 is the explicit degradation
source. See [P2D parameter audit](P2D_PARAMETER_MAP.md) for every physical control,
constitutive assumptions, geometry constraints and numerical verification.
Run provenance records PyBaMM/NumPy/app versions, parameter source, step count
and initial SOC. ECM OCV input now applies a constant OCV override; leaving it
unset uses the chemistry-derived curve. A constant OCV does not reproduce a
cell's full SOC-dependent voltage response.

The backend accepts `parameters.initial_soc` as a fraction from 0 to 1. When it
is omitted, a first CC discharge starts at SOC 1 and a first charge starts at SOC
0. Leading rests are ignored for this choice; a first CV-only experiment defaults
to SOC 0. The chosen value is recorded in provenance. Initial-SOC UI editing is
not yet available. ECM uses the configured nominal capacity for SOC evolution.

## Protocol units and bounds

Custom step CSV columns are `step_type,duration,current,voltage`. Duration is in
hours, current in A, voltage in V. Only fields relevant to a row's step type are
required. For example:

```text
step_type,duration,current,voltage
CC,0.01,1,
Rest,0.01,,
```

For protocol inputs, **positive current means charging**. The converter maps
this to PyBaMM's convention. Measured result current is **positive discharge**.
A zero-current CC row becomes a rest. Duration must be finite and positive;
unknown step types and nonfinite currents/voltages are rejected.

Custom charging and discharging current steps end early at their respective
material voltage limits. The protocol report identifies an early endpoint.
Charging pulses also stop at the upper voltage limit, with subsequent pulses
and rests still evaluated. CCCV runs its CV step after CC reaches the requested
voltage. If CC times out or is infeasible, the paired CV step is skipped.

Drive CSV columns are `time,current`; time is hours, strictly increasing and
nonnegative. Each current is held until the next row's time. The last row marks
the end boundary; its current is not another segment. Time offsets are rebased
to simulation elapsed time. Input rows are not silently reordered or skipped.

Encoded uploads are limited to 2,000,000 characters. A complete repeated
experiment is limited to 10,000 steps. Pulse allocation is checked before
creating the list. Nominal output periods are 10 seconds for step protocols and
5 seconds for drive profiles; short step endpoints are also solver boundaries.
High-frequency fidelity requires further benchmarking.

Cell results track each requested protocol step by its cycle and step number.
The recorded outcome distinguishes a target event, an intentional timed hold,
a missed target at the time limit, a model event, a skipped step, and a step
never reached. History preserves these identities for new runs. For older
solutions with missing steps and no trace, the results remain readable and
phase attribution is marked unavailable.

## Independent circuit reference

The regression uses OCV 4 V, R0=0.01 Ω, R1=0.02 Ω, C1=500 F and optional
R2=0.03 Ω, C2=1000 F, with relaxed branches and a 1 A, 36 s current step.

For discharge-positive measured current I:

`V(t) = OCV - I*R0 - Σ[I*Rk*(1-exp(-t/(Rk*Ck)))]`.

Charging uses I=-1 A and discharging I=+1 A. The expected values are calculated
directly from this equation, independently of PyBaMM's circuit state equations.
The acceptance limit is 20 µV maximum voltage error and 1e-9 Ah absolute error
against the known 0.01 Ah throughput. Both RC counts and both current directions
are exercised in `tests/test_scientific_scope.py`.

This verifies circuit implementation, sign handling and extraction. SPM/SPMe/DFN
reference datasets, mesh/solver convergence, pulse/GITT accuracy and calibrated
degradation remain release gates. The build is not scientifically production-ready.

Graphite/NCA uses the pinned PyBaMM NCA_Kim2011 source and its 2.7-4.2 V
reference window. The component recipe preserves the source's effective
graphite/NCA transport, thermal, and SEI auxiliary parameters. Ageing remains
unavailable until a compatible OpenBSA ageing overlay is qualified.
