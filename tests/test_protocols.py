"""Protocol phase semantics and PyBaMM conversion use hours explicitly."""
import pytest
from modules.protocols import ProtocolManager, ProtocolStep, CyclingProtocol, validate_protocol_parameters
from modules.simulations.pybamm_protocols import PyBaMMProtocolConverter
from modules.cache_manager import collect_all_ui_inputs

@pytest.mark.parametrize("phases,types", [(["charging"], ["CC", "CV"]),
    (["discharging"], ["CC"]), (["charging", "rest", "discharging"], ["CC", "CV", "Rest", "CC", "Rest"])])
def test_cccv_phase_selection(phases, types):
    protocol = ProtocolManager().generate_protocol("cccv", phases=phases)
    assert [step.step_type for step in protocol.steps] == types
    if phases == ["discharging"]:
        assert protocol.steps[0].current < 0

def test_selection_survives_input_collection():
    data = collect_all_ui_inputs(protocol_type="cccv", cccv_phases=["charging"], cccv_charge_current=2.5)
    assert data["protocol"]["cccv"]["phases"] == ["charging"]

def test_cccv_bad_voltage_and_current_rejected():
    assert len(validate_protocol_parameters("cccv", i_max=-1, v_max=2, v_min=4, t_max=-1)) == 3

def test_unknown_protocol_rejected():
    with pytest.raises(ValueError):
        ProtocolManager().generate_protocol("unknown")

def test_charge_current_sign_and_duration_conversion():
    converted = PyBaMMProtocolConverter()._convert_step_to_pybamm(
        ProtocolStep(step_type="CC", current=2, duration=.5))
    assert converted == "Charge at 2 A for 0.5 hours"

def test_rest_conversion():
    converted = PyBaMMProtocolConverter()._convert_step_to_pybamm(ProtocolStep(step_type="Rest", duration=1))
    assert converted == "Rest for 1 hour"


def test_custom_preview_uses_uploaded_values_and_never_synthetic_data():
    from modules.protocols.custom_protocol import CustomProtocol
    from tests.test_scientific_scope import upload
    from modules.visualizations.protocols.current_profiles import create_custom_current_profile
    contents = upload("step_type,duration,current,voltage\nCC,0.01,1,\nRest,0.01,,\n")
    data = CustomProtocol.current_profile(contents, num_cycles=1)
    assert data["time"] == [0, .01, .01, .02]
    assert data["current"] == [1, 1, 0, 0]
    figure = create_custom_current_profile(data)
    assert list(figure.data[0].y) == [-1, -1, 0, 0]
    assert len(create_custom_current_profile().data[0].x) == 0


def test_drive_upload_status_shows_elapsed_time_and_held_currents():
    from app import create_app
    from tests.test_ai_providers import callback
    from tests.test_scientific_scope import upload
    app = create_app()
    client = app.server.test_client()
    client.get("/")
    contents = upload("time,current\n1,0.25\n1.005,0\n1.008,-0.1\n1.012,99\n")
    response = callback(app, client, "update_protocol_upload_filename", {"protocol_upload": contents},
                        "protocol_upload.contents")
    alert = response.get_json()["response"]["protocol_upload_filename"]["children"]
    summary = alert["props"]["children"][-1]["props"]["children"][0]
    assert "Duration: 43.2 s, Current: -0.1 to 0.25 A" in summary


@pytest.mark.parametrize("protocol_type, duration, step_count", [("pulse", 1., 72), ("gitt", .4, 40)])
def test_protocol_preview_uses_the_scheduled_default_pulses_and_rests(protocol_type, duration, step_count):
    from modules.visualizations.factory import create_professional_protocols_view
    figure, *_ = create_professional_protocols_view(
        protocol_type, {"selected_phases": ["charging", "rest"] if protocol_type == "gitt" else ["charging"]})
    trace = figure.data[0]
    assert trace.x[-1] == pytest.approx(duration)
    assert len(trace.x) == 2 * step_count
    assert set(trace.y) == {0, -1.0 if protocol_type == "pulse" else -0.5}
