"""Opt-in effective transport and cooling corrections for characterized DFN events."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Transport:
    original: object
    bulk: object
    edge: object
    side: str
    transition: float = .36
    local_scale: float = 1.

    def __call__(self, sto, T):
        import pybamm
        base = self.original(sto, T) if callable(self.original) else self.original
        # Blend to a separate limiting diffusivity near delithiated graphite / lithiated NMC.
        negative = self.side == "Negative"
        weight = (pybamm.sigmoid(sto, self.transition, 15) if negative else
                  pybamm.sigmoid(1-self.transition, sto, 15))
        value = base * (self.bulk + (self.edge-self.bulk)*weight)
        if self.local_scale != 1:
            # Local correction decays back to the bulk/edge blend on either side.
            center = .25 if negative else .78
            value *= 1 + (self.local_scale-1)*pybamm.exp(-((sto-center)/.1)**2)
        return value


@dataclass(frozen=True)
class EdgeKinetics:
    original: object
    side: str
    scale: float

    def __call__(self, c_e, c_s_surf, c_s_max, T):
        import pybamm
        sto = c_s_surf / c_s_max
        weight = pybamm.sigmoid(sto if self.side == "Negative" else 1-sto, .36, 15)
        return self.original(c_e, c_s_surf, c_s_max, T) * (1 + (self.scale-1)*weight)


def apply(params, initial_c, factors):
    from .parameter_functions import ScaledExchangeCurrent
    h, cp, dn, dn_end, dp, dp_end, kn, kp, *shape = factors
    tn, tp, ln, lp, en, ep = shape or (.36, .36, 1., 1., 1., 1.)
    updates = {"Initial temperature [K]": initial_c+273.15,
               "Ambient temperature [K]": initial_c+273.15,
               "Total heat transfer coefficient [W.m-2.K-1]": h}
    for side, bulk, edge, rate, transition, local, kinetics in (
            ("Negative", dn, dn_end, kn, tn, ln, en),
            ("Positive", dp, dp_end, kp, tp, lp, ep)):
        d = side+" particle diffusivity [m2.s-1]"
        k = side+" electrode exchange-current density [A.m-2]"
        updates[d] = Transport(params[d], bulk, edge, side, transition, local)
        updates[k] = ScaledExchangeCurrent(params[k], rate)
        if kinetics != 1:
            updates[k] = EdgeKinetics(updates[k], side, kinetics)
    for name in params.keys():
        if "specific heat capacity [J.kg-1.K-1]" in name:
            updates[name] = params[name]*cp
    params.update(updates)

# Effective coefficients for Kirkaldy experiment 5, BoL, base cooled.
# h, heat capacity multiplier, graphite D (bulk, end), NMC D (bulk, end),
# graphite and NMC exchange-current multipliers. Native temperature laws remain active.
FACTORS = {
    10: (18.176329, 1.502709, .382478, .651110, .791996, .222036, .972452, 1.930355),
    40: (20.179617, 1.581069, .734858, 1.360495, 1.769721, .571759, .473045, 3.213417),
}


# Separate replay version so previously exported studies retain their coefficients.
# Effective setpoint fits, not intrinsic material properties or an interpolation law.
TRANSPORT_V2 = {
    # Cold replay adds negative/positive transition points, local diffusivity
    # multipliers and low-SOC exchange multipliers, in that order.
    10: (13.574309, .934120, .100988, .550055, .902586, .237241, .862634, 6.985866,
         .266107, .404562, 2.013868, .826109, .800194, 2.019955),
    25: (18.991174, 1.748171, 1.122861, .925654, 1.719316, .602740, .776393, 1.386081),
    40: (18.795510, 1.613749, .479666, 1.445481, 1.938178, .465204, .497795, 3.004934),
}


def configure(events, ambient, curve):
    if "partial_precharge_s" in events:
        if (events.get("m50_thermal") != 2 or events["kind"] != "discharge"
                or events["cc_a"] != 5 or not 2.75 <= events.get("rest_ocv_v", 0) <= 2.95
                or "reference_ah" not in events or "pre_discharge_a" in events):
            raise ValueError("Partial precharge requires study 2, 5 A discharge, reference data "
                             "and pre-charge rested OCV between 2.75 and 2.95 V.")
    if "m50_thermal" not in events:
        if "rested_cell_c" in events:
            raise ValueError("Rested cell temperature requires M50 thermal study.")
        return
    version = events["m50_thermal"]
    if version not in (1, 2):
        raise ValueError("M50 thermal study must be 1 or 2.")
    factors = FACTORS if version == 1 else TRANSPORT_V2
    if (ambient not in factors or "rested_cell_c" not in events or not curve
            or abs(events["rested_cell_c"] - ambient) > 5):
        raise ValueError(f"M50 thermal replay requires DVA and rested cell temperature within 5 C "
                         f"of a supported setpoint {tuple(factors)} C.")
    charging = events["kind"] == "charge"
    if ((charging and (events.get("pre_discharge_a") != 5 or events["cc_a"] != 1.5
                       or events["limit_v"] != 4.2 or events["cutoff_a"] != .05))
            or (not charging and (events["cc_a"] not in ((2.5, 5) if ambient == 25 else (5,))
                                  or events["limit_v"] != 2.5))):
        raise ValueError("Use 5 A to 2.5 V, optionally followed by 1.5 A CCCV to 4.2 V and 50 mA. "
                         "Study 2 also supports standalone 2.5 A discharge at 25 C.")
    events["thermal_factors"] = list(factors[ambient])
    if "partial_precharge_s" in events:
        from .fitting_partial import REVERSAL
        events["reversal"] = dict(REVERSAL[ambient])

