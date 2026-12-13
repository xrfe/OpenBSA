"""Domain contracts/behavior, separate from presentation adapters."""
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Any, List, Optional
from modules.models.features import DEFAULT_MODEL

@dataclass
class SimulationConfig:
    """Configuration for a simulation run"""
    model_type: str = DEFAULT_MODEL
    # None requests recipe capacity. Numeric values retain legacy ECM behavior.
    norminal_capacity: Optional[float] = 1
    protocol_type: str = "cccv"
    parameters: Dict[str, Any] = None
    protocol_params: Dict[str, Any] = None
    degradation_modes: List[str] = None
    num_cycles: int = 1
    schema_version: int = 1
    mesh_points: Dict[str, int] = None

    def __post_init__(self):
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError(f"Unsupported configuration schema: {self.schema_version}")
        if self.parameters is None:
            self.parameters = {}
        from modules.simulations.coin_geometry import normalize_parameters
        self.parameters = normalize_parameters(self.parameters)
        if self.protocol_params is None:
            self.protocol_params = {}
        if self.degradation_modes is None:
            self.degradation_modes = []
        if self.mesh_points is None:
            self.mesh_points = {}

    @property
    def profile_id(self):
        return self.parameters.get("cell_profile")


@dataclass
class SimulationResult:
    """Result of a simulation run"""
    config: SimulationConfig
    data: Dict[str, List[float]]
    metadata: Dict[str, Any]
    timestamp: datetime
    duration: float  # seconds
    success: bool
    error_message: Optional[str] = None
