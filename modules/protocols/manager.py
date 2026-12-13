"""Protocol domain API; no Dash dependencies."""
from typing import List
from .contracts import CyclingProtocol
from .features import GENERATORS
from importlib import import_module


def _implementations():
    return {key: getattr(import_module("." + module, __package__), name)
            for key, (module, name, method) in GENERATORS.items()}

class ProtocolManager:
    """Manages protocol creation and parsing"""

    def __init__(self):
        # Import protocol classes
        self.generators = {key: getattr(cls, GENERATORS[key][2]) for key, cls in _implementations().items()}

    def generate_protocol(self, protocol_type: str, **params) -> CyclingProtocol:
        """Generate a cycling protocol based on type and parameters"""
        if protocol_type not in self.generators:
            raise ValueError(f"Unknown protocol type: {protocol_type}")
        return self.generators[protocol_type](**params)


def validate_protocol_parameters(protocol_type: str, **params) -> List[str]:
    """Validate protocol parameters and return list of errors"""
    # Import protocol classes
    validators = {key: cls.validate_parameters for key, cls in _implementations().items()}
    
    errors = []
    if protocol_type in validators:
        errors.extend(validators[protocol_type](**params))
    
    # Common validations
    num_cycles = params.get("num_cycles")
    if num_cycles is not None and (num_cycles < 1 or num_cycles > 10000):
        errors.append("Number of cycles must be between 1 and 10000")

    return errors


def get_protocol_description(protocol_type: str, **params) -> str:
    """Get human-readable description of protocol"""
    # Import protocol classes
    describers = {key: cls.get_description for key, cls in _implementations().items()}
    
    if protocol_type in describers:
        return describers[protocol_type](**params)
    
    return f"Unknown protocol: {protocol_type}"
