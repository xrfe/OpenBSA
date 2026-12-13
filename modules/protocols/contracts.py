"""Domain contracts/behavior, separate from presentation adapters."""
from dataclasses import dataclass
from typing import Optional, Dict, Any, List

@dataclass
class ProtocolStep:
    """Individual protocol step"""
    step_type: str  # "CC", "CV", "Rest", "CCCV"
    duration: Optional[float] = None  # hours
    current: Optional[float] = None   # Amperes (positive = charge, negative = discharge)
    voltage: Optional[float] = None   # Volts
    termination_condition: Optional[Dict[str, Any]] = None


@dataclass
class CyclingProtocol:
    """Complete cycling protocol"""
    name: str
    steps: List[ProtocolStep]
    num_cycles: int = 1
    description: Optional[str] = None
