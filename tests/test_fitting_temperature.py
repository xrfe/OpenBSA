import pytest

from modules.simulations.fitting_temperature import FACTORS, TRANSPORT_V2, apply, configure


def test_partial_replay_is_explicit_and_isolated():
    from modules.simulations.fitting_partial import REVERSAL
    base = dict(kind="discharge", cc_a=5, limit_v=2.5, m50_thermal=2,
                rested_cell_c=25, rest_ocv_v=2.85, reference_ah=4.85)
    configure(base, 25, "ref.dva.csv")
    assert "reversal" not in base
    event = dict(base, partial_precharge_s=3500.)
    for override in [dict(cc_a=2.5), dict(kind="charge"), dict(rest_ocv_v=4.1),
                     dict(m50_thermal=1), dict(pre_discharge_a=5)]:
        with pytest.raises(ValueError):
            configure(dict(event, **override), 25, "ref.dva.csv")
    configure(event, 25, "ref.dva.csv")
    assert event["reversal"] == REVERSAL[25]
    assert event["reversal"] is not REVERSAL[25]


def test_reversal_preserves_rested_ocp():
    import pybamm
    from modules.simulations.fitting_partial import Branch
    ocp = pybamm.ParameterValues("Chen2020")["Negative electrode OCP [V]"]
    lith, delith = Branch(ocp, .04), Branch(ocp, -.01)
    start = pybamm.Scalar(.045)
    assert lith(start).evaluate() == delith(start).evaluate() == ocp(start).evaluate()
    mid = pybamm.Scalar(.2)
    assert lith(mid).evaluate() < ocp(mid).evaluate() < delith(mid).evaluate()


@pytest.mark.parametrize("temp", [10, 25, 40])
def test_versioned_cycle(temp):
    discharge = dict(kind="discharge", m50_thermal=2, rested_cell_c=temp, cc_a=5, limit_v=2.5)
    charge = dict(discharge, kind="charge", cc_a=1.5, limit_v=4.2, cutoff_a=.05, pre_discharge_a=5)
    for event in (discharge, charge):
        configure(event, temp, "x.dva.csv")
        assert tuple(event["thermal_factors"]) == TRANSPORT_V2[temp]
    with pytest.raises(ValueError):
        configure(dict(charge, cutoff_a=.1), temp, "x.dva.csv")
    with pytest.raises(ValueError):
        configure(dict(charge, m50_thermal=1.5), temp, "x.dva.csv")
    with pytest.raises(ValueError):
        configure(dict(discharge, rested_cell_c=temp+6), temp, "x.dva.csv")


def test_slower_discharge_only_at_25():
    for temp in (10, 25, 30, 40):
        event = dict(kind="discharge", m50_thermal=2, rested_cell_c=temp, cc_a=2.5, limit_v=2.5)
        if temp == 25:
            configure(event, temp, "x.dva.csv")
            assert tuple(event["thermal_factors"]) == TRANSPORT_V2[temp]
        else:
            with pytest.raises(ValueError):
                configure(event, temp, "x.dva.csv")


def test_default_and_uncharacterized():
    event = {"kind": "discharge"}
    configure(event, 10, None)
    assert "thermal_factors" not in event
    event.update(m50_thermal=1, rested_cell_c=12, cc_a=5, limit_v=2.5)
    with pytest.raises(ValueError):
        configure(event, 10, None)
    with pytest.raises(ValueError):
        configure(event, 25, "x.dva.csv")
    configure(event, 10, "x.dva.csv")
    assert tuple(event["thermal_factors"]) == FACTORS[10]


def test_charge_requires_pre_discharge():
    event = dict(kind="charge", m50_thermal=1, rested_cell_c=38, cc_a=1.5, limit_v=4.2, cutoff_a=.05)
    with pytest.raises(ValueError):
        configure(event, 40, "x.dva.csv")
    configure(dict(event, pre_discharge_a=5), 40, "x.dva.csv")


def test_cold_corrections_preserve_native_kinetics_and_positive_transport():
    import pybamm
    source = pybamm.ParameterValues("Chen2020")
    params = source.copy()
    apply(params, 12, TRANSPORT_V2[10])
    for side in ("Negative", "Positive"):
        d = params[side+" particle diffusivity [m2.s-1]"]
        key = side+" electrode exchange-current density [A.m-2]"
        for s in (.01, .25, .5, .78, .99):
            assert params.evaluate(d(s, 285)) > 0
            def current(temp):
                return params.evaluate(params[key](1000., s*30000, 30000., temp))
            assert 0 < current(285) < current(298)
            original = source[key]
            assert current(285)/current(298) == pytest.approx(
                source.evaluate(original(1000., s*30000, 30000., 285)) /
                source.evaluate(original(1000., s*30000, 30000., 298)))


@pytest.mark.parametrize("temp", [10, 40])
def test_effective_transport_and_temperature(temp):
    import pybamm
    source = pybamm.ParameterValues("Chen2020")
    params = source.copy()
    apply(params, temp+1, FACTORS[temp])
    assert params["Initial temperature [K]"] == temp+274.15
    assert params["Total heat transfer coefficient [W.m-2.K-1]"] == FACTORS[temp][0]
    for side in ("Negative", "Positive"):
        key = side+" particle diffusivity [m2.s-1]"
        assert not callable(source[key])
        d = params[key]
        assert 0 < params.evaluate(d(.1, 298.15)) != params.evaluate(d(.9, 298.15))
