import pybamm
import numpy as np


## annode
def graphite_ocp_SDI30T(sto):

    u_eq = (
        0.7165 * pybamm.exp(-369.03 * sto)
        + 0.1219 * pybamm.exp(-35.648 * (sto - 0.053095))
        - 0.018919 * pybamm.tanh(21.197 * (sto - 0.19618))
        - 0.016964 * pybamm.tanh(27.137 * (sto - 0.31283))
        - 0.019931 * pybamm.tanh(28.57 * (sto - 0.61422))
        - 0.93115 * pybamm.exp(36.328 * (sto - 1.1074))
        + 0.14003
    )

    return u_eq

def graphite_diffusivity_SDI30T(sto, T):

    D_ref = 6.0e-14
    E_D_s = 3.03e4
    arrhenius = pybamm.exp(E_D_s / pybamm.constants.R * (1 / 298.15 - 1 / T))

    return D_ref * arrhenius

def graphite_electrolyte_exchange_current_density_SDI30T(
    c_e, c_s_surf, c_s_max, T):

    i_ref = 15  # (A/m2)
    alpha = 0.5
    E_r = 43600
    arrhenius = np.exp(E_r / pybamm.constants.R * (1 / 298.15 - 1 / T))

    c_e_ref = pybamm.Parameter("Initial concentration in electrolyte [mol.m-3]")

    return (
        i_ref
        * arrhenius
        * (c_e / c_e_ref) ** (1 - alpha)
        * (c_s_surf / c_s_max) ** alpha
        * (1 - c_s_surf / c_s_max) ** (1 - alpha)
    )

def graphite_volume_change_SDI30T(sto, c_s_max):
    
    p1       = 145.907
    p2       = -681.229
    p3       = 1334.442
    p4       = -1415.710
    p5       = 873.906
    p6       = -312.528
    p7       = 60.641
    p8       = -5.706
    p9       = 0.386
    p10      = -4.966e-05
    t_change = (
        p1 * sto**9
        + p2 * sto**8
        + p3 * sto**7
        + p4 * sto**6
        + p5 * sto**5
        + p6 * sto**4
        + p7 * sto**3
        + p8 * sto**2
        + p9 * sto
        + p10
    )
    return t_change

def graphite_cracking_rate_SDI30T(T_dim):

    k_cr      = 3.9e-20
    Eac_cr    = 0  # to be implemented
    arrhenius = pybamm.exp(Eac_cr / pybamm.constants.R * (1 / T_dim - 1 / 298.15))
    return k_cr * arrhenius

## cathode
def nca_ocp_SDI30T(sto):

    u_eq = (
        -1.30202 * sto 
        - 0.214712 * pybamm.tanh(23.01 * (sto + 0.00350287)) 
        + 2.45808 * pybamm.tanh(2.90232 * (sto - 0.215657)) 
        - 1.26644 * pybamm.tanh(4.30574 * (sto - 0.329193)) 
        - 0.40112 * pybamm.tanh(9.07273 * (sto - 0.148644)) 
        - 0.0532656 * pybamm.exp(47.0417 * (sto - 0.95703)) 
        + 4.17032
    )

    return u_eq

def nca_diffusivity_SDI30T(sto, T):

    D_ref     = 5e-16
    E_D_s     = 80600  
    arrhenius = pybamm.exp(E_D_s / pybamm.constants.R * (1 / 298.15 - 1 / T))

    return D_ref * arrhenius

def nca_electrolyte_exchange_current_density_SDI30T(c_e, c_s_surf, c_s_max, T):

    i_ref = 20  # (A/m2)
    alpha = 0.5
    E_r = 53400
    arrhenius = np.exp(E_r / pybamm.constants.R * (1 / 298.15 - 1 / T))

    c_e_ref = pybamm.Parameter("Initial concentration in electrolyte [mol.m-3]")

    return (
        i_ref
        * arrhenius
        * (c_e / c_e_ref) ** (1 - alpha)
        * (c_s_surf / c_s_max) ** alpha
        * (1 - c_s_surf / c_s_max) ** (1 - alpha)
    )

def nca_volume_change_SDI30T(sto, c_s_max):

    omega    = pybamm.Parameter("Positive electrode partial molar volume [m3.mol-1]")
    t_change = omega * c_s_max * sto
    return t_change

def nca_cracking_rate_SDI30T(T_dim):

    k_cr      = 3.9e-20
    Eac_cr    = 0  # to be implemented
    arrhenius = pybamm.exp(Eac_cr / pybamm.constants.R * (1 / T_dim - 1 / 298.15))
    return k_cr * arrhenius

## electrolyte
def electrolyte_diffusivity_SDI30T(c_e, T):

    D_c_e     = 2.646e-10 * (0.2667*(c_e / 1000) ** 3 
                               - 1.2983*(c_e / 1000) ** 2 
                               + 1.7919*(c_e / 1000) + 0.1726) / (c_e / 1000)
    E_D_c_e   = 16500
    arrhenius = pybamm.exp(E_D_c_e / pybamm.constants.R * (1 / 298.15 - 1 / T))

    return D_c_e * arrhenius

def electrolyte_conductivity_SDI30T(c_e, T):

    sigma_e   = (0.2667*(c_e / 1000)**3 
                     - 1.2983*(c_e / 1000)**2
                     + 1.7919*(c_e / 1000) + 0.1726)
    E_sigma_e = 16500
    arrhenius = pybamm.exp(E_sigma_e / pybamm.constants.R * (1 / 298.15 - 1 / T))

    return sigma_e * arrhenius

def double_layer_capacity(T):
    
    C_dl_ref = 0.2
    E_sigma_e = 16500
    arrhenius = pybamm.exp(E_sigma_e / pybamm.constants.R * (1 / 298.15 - 1 / T))
    return C_dl_ref * arrhenius

## degradations
def plating_exchange_current_density_SDI30T(c_e, c_Li, T):

    k_plating = pybamm.Parameter("Lithium plating kinetic rate constant [m.s-1]")

    return pybamm.constants.F * k_plating * c_e

def stripping_exchange_current_density_SDI30T(c_e, c_Li, T):

    k_plating = pybamm.Parameter("Lithium plating kinetic rate constant [m.s-1]")

    return pybamm.constants.F * k_plating * c_Li

def SEI_limited_dead_lithium_SDI30T(L_sei):

    gamma_0   = pybamm.Parameter("Dead lithium decay constant [s-1]")
    L_inner_0 = pybamm.Parameter("Initial inner SEI thickness [m]")
    L_outer_0 = pybamm.Parameter("Initial outer SEI thickness [m]")
    L_sei_0   = L_inner_0 + L_outer_0

    gamma     = gamma_0 * L_sei_0 / L_sei

    return gamma


# Call dict via a function to avoid errors when editing in place
def get_parameter_values():

    return {
        # "chemistry": "lithium_ion",
        # lithium plating
        "Lithium metal partial molar volume [m3.mol-1]": 1.3e-05,
        "Lithium plating kinetic rate constant [m.s-1]": 5.0e-11,
        "Exchange-current density for plating [A.m-2]"
        "": plating_exchange_current_density_SDI30T,
        "Exchange-current density for stripping [A.m-2]"
        "": stripping_exchange_current_density_SDI30T,
        "Initial plated lithium concentration [mol.m-3]": 0.0,
        "Typical plated lithium concentration [mol.m-3]": 1000.0,
        "Lithium plating transfer coefficient": 0.7,
        "Dead lithium decay constant [s-1]": 1e-06,
        "Dead lithium decay rate [s-1]": SEI_limited_dead_lithium_SDI30T,
        # sei
        "Ratio of lithium moles to SEI moles": 2.0,
        "Inner SEI reaction proportion": 0.0,
        "Inner SEI partial molar volume [m3.mol-1]": 9.585e-05,
        "Outer SEI partial molar volume [m3.mol-1]": 9.585e-05,
        "SEI reaction exchange current density [A.m-2]": 2.25e-08,
        "SEI resistivity [Ohm.m]": 200000.0,
        "Outer SEI solvent diffusivity [m2.s-1]": 2.50e-22,
        "Bulk solvent concentration [mol.m-3]": 2636.0,
        "Inner SEI open-circuit potential [V]": 0.1,
        "Outer SEI open-circuit potential [V]": 0.8,
        "Inner SEI electron conductivity [S.m-1]": 8.95e-14,
        "Inner SEI lithium interstitial diffusivity [m2.s-1]": 1e-20,
        "Lithium interstitial reference concentration [mol.m-3]": 15.0,
        "Initial inner SEI thickness [m]": 0,
        "Initial outer SEI thickness [m]": 10.0e-09,
        "EC initial concentration in electrolyte [mol.m-3]": 4541.0,
        "EC diffusivity [m2.s-1]": 2.7e-17,
        "SEI kinetic rate constant [m.s-1]": 2.6e-15,
        "SEI open-circuit potential [V]": 0.4,
        "SEI growth activation energy [J.mol-1]": 38000.0,
        "Negative electrode reaction-driven LAM factor [m3.mol-1]": 0.0,
        "Positive electrode reaction-driven LAM factor [m3.mol-1]": 0.0,

        # cell
        "Negative current collector thickness [m]": 2.2e-05,
        "Negative electrode thickness [m]": 5.75e-05,
        "Separator thickness [m]": 2.886e-05,
        "Positive electrode thickness [m]": 3.3e-05,
        "Positive current collector thickness [m]": 1.4e-05,
        "Electrode height [m]": 0.065,
        "Electrode width [m]": 1.9 / 3.0 * pybamm.Parameter("Nominal cell capacity [A.h]"),
        "Cell cooling surface area [m2]": 0.00531,
        "Cell volume [m3]": 2.3279e-05,
        "Cell thermal expansion coefficient [m.K-1]": 1.1e-06,
        "Negative current collector conductivity [S.m-1]": 58411000.0,
        "Positive current collector conductivity [S.m-1]": 36914000.0,
        "Negative current collector density [kg.m-3]": 8960.0,
        "Positive current collector density [kg.m-3]": 2700.0,
        "Negative current collector specific heat capacity [J.kg-1.K-1]": 385.0,
        "Positive current collector specific heat capacity [J.kg-1.K-1]": 897.0,
        "Negative current collector thermal conductivity [W.m-1.K-1]": 401.0,
        "Positive current collector thermal conductivity [W.m-1.K-1]": 237.0,
        "Nominal cell capacity [A.h]": 3.0,
        "Current function [A]": 3.0,
        # negative electrode
        "Negative electrode conductivity [S.m-1]": 40.0,
        "Maximum concentration in negative electrode [mol.m-3]": 31360,
        "Effective negative electrode diffusivity [m2.s-1]": 6.0E-14,
        "Negative electrode diffusivity [m2.s-1]": graphite_diffusivity_SDI30T,
        "Negative electrode OCP [V]": graphite_ocp_SDI30T,
        "Negative electrode porosity": 0.32,
        "Negative electrode active material volume fraction": 0.65,
        "Negative particle radius [m]": 2.75e-06,
        "Negative electrode Bruggeman coefficient (electrolyte)": 1.5,
        "Negative electrode Bruggeman coefficient (electrode)": 1.5,
        "Negative electrode charge transfer coefficient": 0.5,
        "Negative electrode double-layer capacity [F.m-2]": double_layer_capacity,
        "Negative electrode exchange-current density [A.m-2]"
        "": graphite_electrolyte_exchange_current_density_SDI30T,
        "Negative electrode density [kg.m-3]": 2930.0,
        "Negative electrode specific heat capacity [J.kg-1.K-1]": 750.0,
        "Negative electrode thermal conductivity [W.m-1.K-1]": 1.2,
        "Negative electrode OCP entropic change [V.K-1]": 0.0,
        "Negative electrode Poisson's ratio": 0.3,
        "Negative electrode Young's modulus [Pa]": 15000000000.0,
        "Negative electrode reference concentration for free of deformation [mol.m-3]"
        "": 0.0,
        "Negative electrode partial molar volume [m3.mol-1]": 3.1e-06,
        "Negative electrode volume change": graphite_volume_change_SDI30T,
        "Negative electrode initial crack length [m]": 2e-08,
        "Negative electrode initial crack width [m]": 1.5e-08,
        "Negative electrode number of cracks per unit area [m-2]": 3180000000000000.0,
        "Negative electrode Paris' law constant b": 1.12,
        "Negative electrode Paris' law constant m": 2.2,     
        "Negative electrode cracking rate": graphite_cracking_rate_SDI30T,
        "Negative electrode LAM constant proportional term [s-1]": 2.7778e-07,
        "Negative electrode LAM constant exponential term": 2.0,
        "Negative electrode critical stress [Pa]": 60000000.0,
        # positive electrode
        "Positive electrode conductivity [S.m-1]": 20,
        "Maximum concentration in positive electrode [mol.m-3]": 47928,
        "Effective positive electrode diffusivity [m2.s-1]": 5e-16,
        "Positive electrode diffusivity [m2.s-1]": nca_diffusivity_SDI30T,
        "Positive electrode OCP [V]": nca_ocp_SDI30T,
        "Positive electrode porosity": 0.26,
        "Positive electrode active material volume fraction": 0.66,
        "Positive particle radius [m]": 0.37e-06,
        "Positive electrode Bruggeman coefficient (electrolyte)": 1.5,
        "Positive electrode Bruggeman coefficient (electrode)": 1.5,
        "Positive electrode charge transfer coefficient": 0.5,
        "Positive electrode double-layer capacity [F.m-2]": double_layer_capacity,
        "Positive electrode exchange-current density [A.m-2]"
        "": nca_electrolyte_exchange_current_density_SDI30T,
        "Positive electrode density [kg.m-3]": 3680.0,
        "Positive electrode specific heat capacity [J.kg-1.K-1]": 800.0,  
        "Positive electrode thermal conductivity [W.m-1.K-1]": 1.4,
        "Positive electrode OCP entropic change [V.K-1]": 0.0,
        "Positive electrode Poisson's ratio": 0.2,
        "Positive electrode Young's modulus [Pa]": 375000000000.0,
        "Positive electrode reference concentration for free of deformation [mol.m-3]"
        "": 0.0,
        "Positive electrode partial molar volume [m3.mol-1]": 1.25e-05,
        "Positive electrode volume change": nca_volume_change_SDI30T,
        "Positive electrode initial crack length [m]": 2e-08,
        "Positive electrode initial crack width [m]": 1.5e-08,
        "Positive electrode number of cracks per unit area [m-2]": 3180000000000000.0,
        "Positive electrode Paris' law constant b": 1.12,
        "Positive electrode Paris' law constant m": 2.2,
        "Positive electrode cracking rate": nca_cracking_rate_SDI30T,
        "Positive electrode LAM constant proportional term [s-1]": 2.7778e-07,
        "Positive electrode LAM constant exponential term": 2.0,
        "Positive electrode critical stress [Pa]": 375000000.0,
        # separator
        "Separator porosity": 0.33,
        "Separator Bruggeman coefficient (electrolyte)": 1.5,
        "Separator density [kg.m-3]": 940.0,
        "Separator specific heat capacity [J.kg-1.K-1]": 1080.2,  
        "Separator thermal conductivity [W.m-1.K-1]": 0.33,
        # electrolyte
        "Initial concentration in electrolyte [mol.m-3]": 1200.0,
        "Cation transference number": 0.26,
        "Thermodynamic factor": 1.0,  
        "Electrolyte diffusivity [m2.s-1]": electrolyte_diffusivity_SDI30T,
        "Electrolyte conductivity [S.m-1]": electrolyte_conductivity_SDI30T,
        # experiment
        "Reference temperature [K]": 298.15,
        "Ambient temperature [K]": 298.15,
        "Total heat transfer coefficient [W.m-2.K-1]": 3.0,
        "Number of electrodes connected in parallel to make a cell": 1.0,
        "Number of cells connected in series to make a battery": 1.0,
        "Lower voltage cut-off [V]": 2.50,
        "Upper voltage cut-off [V]": 4.20,
        "Open-circuit voltage at 0% SOC [V]": 2.5,
        "Open-circuit voltage at 100% SOC [V]": 4.2,
        "Initial concentration in negative electrode [mol.m-3]": 110,
        "Initial concentration in positive electrode [mol.m-3]": 42280,
        "Initial temperature [K]": 298.15,

    }
