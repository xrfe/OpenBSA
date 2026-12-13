"""OpenBSA spinel research inputs layered on PyBaMM's public parameter sets."""

import pybamm


class _SpinelValues(dict):
    """Support old direct lookups without sending duplicate keys to PyBaMM."""

    def __missing__(self, key):
        if key in ("Negative electrode diffusivity [m2.s-1]", "Positive electrode diffusivity [m2.s-1]"):
            return self[key.replace("electrode", "particle")]
        raise KeyError(key)


def thermal_factor(temperature, activation):
    """Arrhenius scaling relative to 25 degrees C, activation in J/mol."""
    inverse_delta = 1 / 298.15 - 1 / temperature
    return pybamm.exp((activation / pybamm.constants.R) * inverse_delta)


def diffusivity(sto, T):
    """OpenBSA spinel transport assumption independent of stoichiometry."""
    return 1e-14 * thermal_factor(T, 20000)


def source(ocp, capacitance):
    """Start with the Dualfoil graphite stack and substitute Nyman transport."""
    values = _SpinelValues(pybamm.parameter_sets["Marquis2019"])
    transport = pybamm.parameter_sets["OKane2022"]
    for key in ("Electrolyte conductivity [S.m-1]", "Electrolyte diffusivity [m2.s-1]"):
        values[key] = transport[key]

    # OpenBSA research inputs, SI units. The fresh recipe selects only the
    # fields owned by its declared components, excluding the source SEI model.
    values.update({
        "Positive electrode OCP [V]": ocp,
        "Positive particle diffusivity [m2.s-1]": diffusivity,
        "Positive electrode density [kg.m-3]": 4140.,
        "Positive electrode conductivity [S.m-1]": 3.8,
        "Maximum concentration in positive electrode [mol.m-3]": 22860.,
        "Maximum concentration in negative electrode [mol.m-3]": 24983.26,
        "Cation transference number": .2594,
        "Initial concentration in electrolyte [mol.m-3]": 1200.,
        "Separator porosity": .47,
        "Cell thermal expansion coefficient [m.K-1]": 1.1e-6,
        "Negative current collector density [kg.m-3]": 8960.,
        "Positive current collector density [kg.m-3]": 2700.,
        "Negative current collector conductivity [S.m-1]": 58411000.,
        "Positive current collector conductivity [S.m-1]": 36914000.,
        "Initial concentration in negative electrode [mol.m-3]": 19986.61,
        "Initial concentration in positive electrode [mol.m-3]": 19700.76,
    })
    for side in ("Negative", "Positive"):
        values[f"{side} electrode OCP entropic change [V.K-1]"] = 0.
        values[f"{side} electrode double-layer capacity [F.m-2]"] = capacitance
    values["citations"] = [*values["citations"], *transport["citations"]]
    return values


def resolve_saved_function(name, material):
    """Map old spinel pickle names to the laws actually used by these recipes."""
    aliases = {
        "graphite_LGM50_ocp_Chen2020": "Negative electrode OCP [V]",
        "graphite_LGM50_diffusivity_Chen2020": "Negative particle diffusivity [m2.s-1]",
        "graphite_LGM50_electrolyte_exchange_current_density_Chen2020":
            "Negative electrode exchange-current density [A.m-2]",
        f"{material}_electrolyte_exchange_current_density":
            "Positive electrode exchange-current density [A.m-2]",
    }
    if name in aliases:
        return pybamm.parameter_sets["Marquis2019"][aliases[name]]
    if name in ("electrolyte_diffusivity_Nyman2008_arrhenius", "electrolyte_conductivity_Nyman2008_arrhenius"):
        from .. import cell_level_params
        return getattr(cell_level_params, name)
    raise AttributeError(name)
