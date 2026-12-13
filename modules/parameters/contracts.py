"""Domain contracts/behavior, separate from presentation adapters."""
from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from constants import DEFAULT_PARAMS

@dataclass(frozen=True)
class ElectrodeParams:
    """Electrode parameter data class"""
    thickness: float = 90  # μm
    particle_radius: float = 10  # μm
    active_material_vf: float = 60  # %
    porosity: float = 35  # %
    binder_vf: float = 5  # %
    conductivity: float = 100  # S/m
    tortuosity: float = 1.5
    specific_capacity: float = 350  # mAh/g
    material: str = "Graphite"
    silicon_fraction: Optional[float] = None  # % for Graphite/Silicon
    silicon_particle_radius: Optional[float] = None  # μm for Graphite/Silicon
    solid_diffusivity: Optional[float] = None
    reference_exchange_current: Optional[float] = None
    active_material_density: Optional[float] = None


@dataclass(frozen=True)
class SeparatorParams:
    """Separator parameter data class"""
    thickness: float = 20  # μm
    porosity: float = 45  # %
    density: float = 1000  # kg/m³
    tortuosity: float = 1.5


@dataclass(frozen=True)
class ElectrolyteParams:
    """Electrolyte parameter data class"""
    concentration: float = 1.2  # mol/L
    conductivity: float = 1.1  # S/m
    diffusivity: float = 2e-10  # m²/s
    viscosity: float = 1.3  # mPa·s
    solvent_ratio: float = 30  # % EC


@dataclass(frozen=True)
class CurrentCollectorParams:
    """Current collector parameter data class"""
    copper_thickness: float = 10  # μm
    aluminum_thickness: float = 15  # μm
    heat_transfer_coefficient: Optional[float] = None
    electrode_area_cm2: Optional[float] = None


@dataclass(frozen=True)
class ECMParams:
    """ECM parameter data class"""
    ecm_open_circuit_voltage: float =3.7     # Open circuit voltage [V]
    ecm_internal_resistance_r0: float =0.1      # Internal resistance [Ohm]
    ecm_polarization_resistance_r1: float =0.05     # Polarization resistance [Ohm] 
    ecm_polarization_capacitance_c1: float =1000     # Polarization capacitance [F]
    ecm_polarization_resistance_r2: float =0.02     # Polarization resistance [Ohm] 
    ecm_polarization_capacitance_c2: float =5000     # Polarization capacitance [F]


@dataclass(frozen=True)
class OperatingParams:
    """Operating condition parameter data class"""
    max_voltage: float = 4.2  # V
    min_voltage: float = 2.5  # V
    max_current: float = 2.5  # A
    max_time: float = 2.0  # h


@dataclass(frozen=True)
class PackParams:
    """Battery pack parameter data class"""
    enabled: bool = False
    num_series: int = DEFAULT_PARAMS["num_series"]
    num_parallel: int = DEFAULT_PARAMS["num_parallel"]
    cooling_coefficient: float = 5.0  # W/K
    interconnect_resistance: float = 1.5  # mΩ


@dataclass(frozen=True)
class DegradationParams:
    """Degradation parameter data class"""
    sei_enabled: bool = False
    sei_rate: float = 2e-13  # m/s
    sei_diffusivity: float = 1e-14  # m²/s

    plating_enabled: bool = False
    plating_rate: float = 1e-14  # m/s
    dead_li_growth: float = 1e-8  # 1/s

    lam_enabled: bool = False
    lam_rate: float = 2e-5  # 1/cycle


@dataclass(frozen=True)
class BatteryParameters:
    """Complete battery parameter set"""
    anode: ElectrodeParams
    cathode: ElectrodeParams
    separator: SeparatorParams
    electrolyte: ElectrolyteParams
    collectors: CurrentCollectorParams
    ecm: ECMParams
    operating: OperatingParams
    pack: PackParams
    degradation: DegradationParams
