"""Structural interfaces implemented by infrastructure adapters, not the UI."""
from typing import Any, Protocol


class SimulationRequest(Protocol):
    model_type: str
    parameters: dict
    protocol_params: dict
    degradation_modes: list[str]
    num_cycles: int


class JobQueue(Protocol):
    def submit(self, config: SimulationRequest, session: str, inputs_path: str | None = None) -> str: ...


class SimulationRunner(Protocol):
    def run_simulation(self, config: SimulationRequest, cache_filepath: str | None = None,
                       *, save_history: bool = True) -> Any: ...
