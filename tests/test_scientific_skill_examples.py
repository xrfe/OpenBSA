"""Existing Markdown import accepts adapted examples without new execution rights."""
from pathlib import Path
import pytest
from modules.ai_chat.skills import save_skill, read_skill, enabled_instructions

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "ai_skills"


@pytest.mark.parametrize("name", ["model_selection.md", "numerical_verification.md", "measured_comparison.md"])
def test_adapted_workflow_round_trips_through_existing_skill_import(tmp_path, monkeypatch, name):
    monkeypatch.chdir(tmp_path)
    text = (EXAMPLES / name).read_text(encoding="utf-8")
    save_skill("reviewer", name, text)
    assert read_skill("reviewer", name) == text
    assert text in enabled_instructions("reviewer", [name])
    assert read_skill("other", name) == text  # Built-ins are available to every session.


@pytest.mark.parametrize("charge", [True, False])
def test_ecm_boundary_compatibility_retains_soc_termination(charge):
    from modules.sim_manager import SimulationConfig
    from modules.simulations.pybamm_simulation import PyBaMMSimulationEngine
    from tests.test_scientific_scope import upload
    config = SimulationConfig(model_type="ECM", protocol_type="custom", norminal_capacity=.005,
        parameters={"initial_soc": .5, "ecm_ocv": 4., "ecm_r0": .01},
        protocol_params={"file_contents": upload(
            f"step_type,duration,current\nCC,0.01,{1 if charge else -1}\n")})
    result = PyBaMMSimulationEngine().run_pybamm_simulation(config)
    assert "error" not in result, result.get("error")
    # Half of 0.005 Ah at 1 A reaches the SOC boundary after 9 seconds.
    assert result["time_seconds"][-1] == pytest.approx(9., abs=1e-4)
    assert result["soc"][-1] == pytest.approx(100. if charge else 0., abs=1e-5)
    assert result["_provenance"]["initial_soc_fraction"] == .5
    assert result["_provenance"]["ecm_soc_guard_margin_fraction"] == 1e-10
