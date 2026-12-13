"""Shared simulation use cases for UI, AI and workers; no framework imports."""
from collections.abc import Callable
from modules.core.ports import JobQueue, SimulationRequest, SimulationRunner


class SimulationService:
    def __init__(self, *, validate: Callable, preflight: Callable,
                 jobs: JobQueue | None = None, runner: SimulationRunner | None = None):
        self._validate = validate
        self._preflight = preflight
        self._jobs = jobs
        self._runner = runner

    def validate(self, config: SimulationRequest, *, physical=False):
        errors = self._validate(config)
        if errors:
            raise ValueError("; ".join(errors))
        if physical:
            self._preflight(config)
        return config

    def prepare(self, config: SimulationRequest):
        self.validate(config)
        return self._preflight(config)

    def submit(self, config: SimulationRequest, session: str, inputs_path=None):
        return self.enqueue_validated(self.validate(config), session, inputs_path)

    def enqueue_validated(self, config: SimulationRequest, session: str, inputs_path=None):
        """Internal continuation after preflight; never exposed as an AI tool."""
        if self._jobs is None:
            raise RuntimeError("No job queue was composed for this service")
        if inputs_path is None:
            return self._jobs.submit(config, session)
        return self._jobs.submit(config, session, inputs_path)

    def run(self, config: SimulationRequest, inputs_path=None, *, save_history=True):
        if self._runner is None:
            raise RuntimeError("No simulation runner was composed for this service")
        # Runner retains final scientific validation and result/history handling.
        if save_history:
            return self._runner.run_simulation(config, inputs_path)
        return self._runner.run_simulation(config, inputs_path, save_history=False)
