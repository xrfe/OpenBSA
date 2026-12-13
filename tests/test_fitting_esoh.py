import base64
from types import SimpleNamespace

import pytest

from modules.simulations.fitting_esoh import resolve, validate_reference
from modules.simulations.fitting_inputs import read_dataset


def reference():
    rows = ["Time [s],Current [A],Voltage [V],Fit phase,CC [A],Limit [V],Rest OCV [V],"
            "Reference capacity [Ah],Reference high OCV [V],Reference low OCV [V]"]
    rows.extend(f"{i},1,{4-.3*i},discharge,1,2.5,4.17,4.83,4.18,2.92" for i in range(6))
    return read_dataset("data:;base64," + base64.b64encode("\n".join(rows).encode()).decode(),
                        "test.csv", 25, 0)


def prepare(dataset):
    import pybamm
    params = pybamm.ParameterValues("Chen2020")
    params["Electrode width [m]"] *= dataset["events"].get("area_scale", 1.)
    params.set_initial_state(dataset["initial_soc_percent"] / 100)
    from modules.simulations.p2d_parameters import physical_capacity
    return SimpleNamespace(parameters=params, capacity_ah=physical_capacity(params))


def test_equilibrium_from_independent_inputs():
    data = reference()
    assert data["initial_soc_percent"] is None
    del data["samples"]  # Characterization must work before accessing any scored samples.
    resolved, _, report = resolve(data, prepare)
    cell = report["resolved"]
    assert 90 < resolved["initial_soc_percent"] < 100
    assert "area_scale" not in data["events"]
    assert cell["capacity_ah"] * (report["reference_soc_high"] - report["reference_soc_low"]) == pytest.approx(4.83)
    assert cell["particle_lithium_ah"] == pytest.approx(
        cell["negative_ah"] * cell["x_100"] + cell["positive_ah"] * cell["y_100"])
    assert cell["x_0"] == pytest.approx(report["original"]["x_0"])


@pytest.mark.parametrize("changes, message", [
    (dict(reference_ah=7), "area scale"), (dict(reference_low_v=4), "80%"),
    (dict(reference_high_v=4.3), "outside"), ({}, "disagrees")])
def test_incompatible_reference(changes, message):
    data = reference()
    data["events"].update(changes)
    if not changes:
        data["initial_soc_percent"] = 10
    with pytest.raises(ValueError, match=message):
        resolve(data, prepare)


def test_partial_or_double_characterization():
    assert not validate_reference({"rest_ocv_v": 4.})
    with pytest.raises(ValueError, match="independent"):
        validate_reference({"reference_ah": 5.})
    with pytest.raises(ValueError, match="Area scale"):
        validate_reference(dict(reference()["events"], area_scale=1.))


def test_paired_dva_recovery_and_reference_isolation():
    import numpy as np
    import pybamm
    from modules.simulations.fitting_dva import read_curve
    from modules.simulations.fitting_esoh import inventory

    data = reference()
    params = prepare(dict(data, initial_soc_percent=50.0)).parameters
    cell, invert = inventory(params)
    high, low = invert(4.18), invert(2.92)
    grid = np.linspace(high, low, 401)
    x = pybamm.Vector(cell["x_0"] + grid*(cell["x_100"]-cell["x_0"]))
    y = pybamm.Vector(cell["y_0"] + grid*(cell["y_100"]-cell["y_0"]))
    voltage = params.evaluate(params["Positive electrode OCP [V]"](y)
                              - params["Negative electrode OCP [V]"](x)).ravel()
    rows = ["Discharged [Ah],Discharge [V],Charge [V]"]
    rows.extend(f"{q},{v-.02},{v+.02}" for q, v in zip(np.linspace(0, 4.83, 401), voltage))
    data["dva_curve"] = read_curve("\n".join(rows))
    data["events"]["dva_file"] = "test.dva.csv"
    del data["samples"]
    _, prepared, audit = resolve(data, prepare)
    assert audit["dva"]["voltage_rmse_v"] < .001
    assert audit["dva"]["dva_rmse_v_per_ah"] < .01
    assert prepared.capacity_ah == pytest.approx(4.83/(high-low), rel=.002)
    data["events"]["reference_ah"] = 4.6
    with pytest.raises(ValueError, match="endpoint"):
        resolve(data, prepare)


def test_invalid_dva_uploads():
    from modules.simulations.fitting_dva import read_curve
    from modules.simulations.fitting_inputs import read_uploads
    with pytest.raises(ValueError, match="increasing"):
        read_curve("Discharged [Ah],Discharge [V],Charge [V]\n" + "0,4,4.1\n"*120)
    with pytest.raises(ValueError, match="DVA requires"):
        read_uploads("data:;base64,YQ==", "test.dva.csv", 25, 50)
