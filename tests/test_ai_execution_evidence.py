"""AI prose cannot serve as evidence of an executed simulation."""
import pytest
from modules.ai_chat.execution_evidence import unsupported_execution_claim
from modules.ai_chat.tools import application_defaults
from modules.models.features import DEFAULT_MODEL
from modules.simulations.contracts import SimulationConfig


@pytest.mark.parametrize("text",[
    "Battery Simulation Complete: CCCV Charging",
    "The simulation has completed.",
    "Status: completed successfully",
    "I ran the simulation.",
])
def test_completion_requires_actual_tool_evidence(text):
    assert unsupported_execution_claim(text,[],[])
    trace = [{"tool":"get_result_summary","result":{"job_id":"real-job","available":True}}]
    assert unsupported_execution_claim(text,["real-job"],trace) is None


def test_invented_id_is_rejected_even_when_another_job_completed():
    trace = [{"tool":"get_result_summary","result":{"job_id":"real-job","available":True}}]
    assert unsupported_execution_claim("Job ID: 76325b24021a4be283e6f8e1a86ac964",["real-job"],trace)
    assert unsupported_execution_claim("Job ID: "+"a"*32,["a"*32],[]) is None


def test_validation_and_failed_jobs_do_not_prove_completion():
    for result in ({"valid":True},{"status":"failed"},{"available":False,"status":"running"}):
        assert unsupported_execution_claim("Simulation completed.",[],[
            {"tool":"get_result_summary","result":result}])


def test_normal_explanation_and_pending_status_are_allowed():
    assert unsupported_execution_claim("CCCV uses constant current followed by constant voltage.",[],[]) is None
    assert unsupported_execution_claim("The submitted simulation is running.",["real-job"],[]) is None


def test_ai_factory_default_matches_simulation_contract():
    assert application_defaults()["model_type"] == SimulationConfig().model_type == DEFAULT_MODEL == "DFN"
