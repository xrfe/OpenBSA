"""Narrow PyBaMM API/numerical compatibility fixes, without changing the environment."""
import pybamm


def allow_ecm_soc_boundary_initialization(model):
    """Keep exact 0/1 initial SOC while retaining both terminating guards.

    PyBaMM 26 rejects non-positive events at initialization, including a zero
    SOC guard while charging inward. A 1e-10 fraction margin is below solver
    state tolerances; it does not replace or remove either physical guard.
    """
    margin = 1e-10
    model.events = [pybamm.Event(event.name, event.expression + margin, event.event_type)
        if event.name in {"Minimum SoC", "Maximum SoC"} else event for event in model.events]
    return margin


def paris_rate(coefficient, stress, geometry_factor, length, exponent):
    """Paris law with a negligible stress-intensity regularization at K=0.

    Prevent fractional powers of signed zero/invalid Newton-trial crack lengths.
    K_regularization=1e-12 Pa.sqrt(m), far below a physically resolved stress.
    """
    intensity = pybamm.maximum(stress, 0)*geometry_factor*pybamm.sqrt(pybamm.maximum(length, 1e-30)*3.141592653589793)
    regularization = 1e-12
    growth = (intensity**2+regularization**2)**(exponent/2)-regularization**exponent
    return coefficient*pybamm.maximum(growth, 0)/3600


class StableCrackPropagation(pybamm.particle_mechanics.CrackPropagation):
    """Evaluate the particle cracking rate with a regularized stress intensity.

    The underlying mechanics and fatigue models are described by
    `Ai et al. <https://www.imperial.ac.uk/electrochem-sci-eng/publications/batteries-and-supercapacitors/?id=1107196&noscript=noscript&respub-t4-action=citation.html>`_
    and `Deshpande et al. <https://scholars.uky.edu/en/publications/battery-cycle-life-prediction-with-coupled-chemical-degradation-a/>`_.
    """

    def get_coupled_variables(self, variables):
        variables = super().get_coupled_variables(variables)
        if self.size_distribution:
            return variables
        domain, Domain = self.domain_Domain
        phase = self.phase_param.phase_name
        rate = paris_rate(self.phase_param.k_cr(variables[f"{Domain} electrode temperature [K]"]),
            variables[f"{Domain} {phase}particle surface tangential stress [Pa]"],
            self.phase_param.b_cr, variables[f"{Domain} {phase}particle crack length [m]"], self.phase_param.m_cr)
        variables.update({f"{Domain} {phase}particle cracking rate [m.s-1]": rate,
                          f"X-averaged {domain} {phase}particle cracking rate [m.s-1]": pybamm.x_average(rate)})
        return variables


class PhaseSEIOnCracks(pybamm.sei.SEIGrowth):
    """Qualify crack variables and roughness using this SEI submodel's phase."""
    def set_rhs(self, variables):
        domain, Domain = self.domain_Domain
        phase = self.phase_param.phase_name
        local = dict(variables)
        if phase:
            for stem in (f"{Domain} ", f"X-averaged {domain} "):
                for suffix in ("crack length [m]", "cracking rate [m.s-1]"):
                    local[stem+"particle "+suffix] = variables[stem+phase+"particle "+suffix]
            for stem in (f"{Domain} ", f"X-averaged {domain} "):
                name = stem+phase+"electrode roughness ratio"
                if name in variables:
                    local[stem+"electrode roughness ratio"] = variables[name]
        return super().set_rhs(local)


class PhaseSEIThickness(getattr(pybamm.sei, "SEIThickness", object)):
    """26.10 crack-film thickness uses the matching phase's crack area."""
    def get_coupled_variables(self, variables):
        domain, Domain = self.domain_Domain
        local = dict(variables)
        aliases = []
        for stem in (f"{Domain} ", f"X-averaged {domain} "):
            key = stem+"electrode roughness ratio"
            local[key] = variables[stem+self.phase_name+"electrode roughness ratio"]
            aliases.append(key)
        updated = super().get_coupled_variables(local)
        # Keep compatibility aliases local to this phase, never global aliases
        # that could make silicon consume graphite's crack-area inventory.
        for key in aliases:
            if key in variables:
                updated[key] = variables[key]
            else:
                updated.pop(key, None)
        return updated


def build(model):
    if pybamm.__version__ == "25.8.0":
        for key,submodel in list(model.submodels.items()):
            if isinstance(submodel, pybamm.particle_mechanics.CrackPropagation):
                model.submodels[key] = StableCrackPropagation(model.param, submodel.domain,
                    submodel.x_average, model.options, phase=submodel.phase)
            if isinstance(submodel, pybamm.sei.SEIGrowth) and submodel.reaction == "SEI on cracks" and submodel.phase_param.phase_name:
                model.submodels[key] = PhaseSEIOnCracks(model.param, submodel.domain,
                    submodel.reaction_loc, model.options, phase=submodel.phase, cracks=True)
    elif pybamm.__version__ == "26.10.1.1":
        for key, submodel in list(model.submodels.items()):
            if isinstance(submodel, pybamm.particle_mechanics.CrackPropagation):
                model.submodels[key] = StableCrackPropagation(model.param, submodel.domain,
                    submodel.x_average, model.options, phase=submodel.phase)
            if isinstance(submodel, pybamm.sei.SEIGrowth) and submodel.reaction == "SEI on cracks" and submodel.phase_name:
                model.submodels[key] = PhaseSEIOnCracks(model.param, submodel.domain,
                    model.options, phase=submodel.phase, cracks=True)
            elif isinstance(submodel, pybamm.sei.SEIThickness) and submodel.reaction == "SEI on cracks" and submodel.phase_name:
                model.submodels[key] = PhaseSEIThickness(model.param, submodel.domain,
                    model.options, phase=submodel.phase, cracks=True)
    model.build_model()
    return model
