#!/usr/bin/env python3
"""
Protocol Safety Checker for OpenBSA App
Implements comprehensive safety validation algorithms for battery protocols
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Tuple
from enum import Enum


class SafetyLevel(Enum):
    """Safety levels for protocol validation"""
    CRITICAL = "critical"    # Unsafe - may cause damage or hazards
    WARNING = "warning"      # Suboptimal - may reduce performance/life
    CAUTION = "caution"      # Borderline - monitor closely
    GOOD = "good"           # Within safe operating limits
    OPTIMAL = "optimal"     # Best practice parameters


@dataclass
class SafetyCheck:
    """Individual safety check result"""
    parameter: str
    level: SafetyLevel
    message: str
    value: Any
    limit: Any
    recommendation: Optional[str] = None


class ProtocolSafetyChecker:
    """Comprehensive protocol safety validation"""
    
    # Industry standard safety limits for Li-ion batteries
    TEMPERATURE_LIMITS = {
        'min_critical': -20.0,    # Below this: electrolyte may freeze
        'min_warning': -10.0,     # Cold temperature effects
        'min_optimal': 15.0,      # Lower bound of optimal range
        'max_optimal': 25.0,      # Upper bound of optimal range  
        'max_warning': 45.0,      # Accelerated aging begins
        'max_critical': 60.0      # Thermal runaway risk
    }
    
    VOLTAGE_LIMITS = {
        'discharge_critical': 2.0,    # Copper dissolution risk
        'discharge_warning': 2.5,     # Deep discharge effects
        'discharge_optimal_min': 2.8, # Optimal lower bound
        'charge_optimal_max': 4.1,    # Optimal upper bound  
        'charge_warning': 4.2,        # Standard maximum
        'charge_critical': 4.3        # Electrolyte decomposition
    }
    
    CURRENT_LIMITS = {
        'charge_optimal': 1.0,        # 1C optimal charging
        'charge_warning': 1.5,        # Fast charging territory
        'charge_critical': 3.0,       # Lithium plating risk
        'discharge_optimal': 1.0,     # 1C optimal discharge
        'discharge_warning': 2.0,     # High rate discharge
        'discharge_critical': 5.0     # Overheating risk
    }
    
    @classmethod
    def check_protocol_safety(cls, **parameters) -> List[SafetyCheck]:
        """
        Perform comprehensive safety check on protocol parameters
        
        Args:
            **parameters: Protocol parameters (temperature, voltage, current, etc.)
            
        Returns:
            List of SafetyCheck results
        """
        checks = []
        
        # Extract parameters
        temperature = parameters.get('ambient_temperature')
        charge_voltage = parameters.get('max_voltage') or parameters.get('charge_voltage')
        discharge_voltage = parameters.get('min_voltage') or parameters.get('discharge_voltage')
        charge_current = parameters.get('charge_current')
        discharge_current = parameters.get('discharge_current')
        num_cycles = parameters.get('num_cycles')
        
        # Temperature safety checks
        if temperature is not None:
            checks.extend(cls._check_temperature_safety(temperature))
        
        # Voltage safety checks
        if charge_voltage is not None:
            checks.extend(cls._check_charge_voltage_safety(charge_voltage))
            
        if discharge_voltage is not None:
            checks.extend(cls._check_discharge_voltage_safety(discharge_voltage))
            
        # Voltage window check
        if charge_voltage is not None and discharge_voltage is not None:
            checks.extend(cls._check_voltage_window_safety(charge_voltage, discharge_voltage))
        
        # Current safety checks
        if charge_current is not None:
            checks.extend(cls._check_charge_current_safety(charge_current))
            
        if discharge_current is not None:
            checks.extend(cls._check_discharge_current_safety(discharge_current))
        
        # Cycling safety checks
        if num_cycles is not None:
            checks.extend(cls._check_cycling_safety(num_cycles))
        
        # Cross-parameter safety checks
        checks.extend(cls._check_combined_safety(temperature, charge_voltage, charge_current))
        
        return checks
    
    @classmethod
    def _check_temperature_safety(cls, temperature: float) -> List[SafetyCheck]:
        """Check temperature safety"""
        checks = []
        limits = cls.TEMPERATURE_LIMITS
        
        if temperature < limits['min_critical']:
            checks.append(SafetyCheck(
                parameter="Temperature",
                level=SafetyLevel.CRITICAL,
                message=f"Temperature {temperature}°C is critically low",
                value=temperature,
                limit=limits['min_critical'],
                recommendation="Risk of electrolyte freezing and permanent damage. Increase temperature above -10°C."
            ))
        elif temperature < limits['min_warning']:
            checks.append(SafetyCheck(
                parameter="Temperature",
                level=SafetyLevel.WARNING,
                message=f"Temperature {temperature}°C is very low",
                value=temperature,
                limit=limits['min_warning'],
                recommendation="Low temperature reduces ion mobility and capacity. Consider 15-25°C for optimal performance."
            ))
        elif temperature > limits['max_critical']:
            checks.append(SafetyCheck(
                parameter="Temperature",
                level=SafetyLevel.CRITICAL,
                message=f"Temperature {temperature}°C is critically high",
                value=temperature,
                limit=limits['max_critical'],
                recommendation="Risk of thermal runaway and fire hazard. Reduce temperature below 45°C immediately."
            ))
        elif temperature > limits['max_warning']:
            checks.append(SafetyCheck(
                parameter="Temperature",
                level=SafetyLevel.WARNING,
                message=f"Temperature {temperature}°C accelerates aging",
                value=temperature,
                limit=limits['max_warning'],
                recommendation="High temperature reduces cycle life. Consider 15-25°C for optimal longevity."
            ))
        elif limits['min_optimal'] <= temperature <= limits['max_optimal']:
            checks.append(SafetyCheck(
                parameter="Temperature",
                level=SafetyLevel.OPTIMAL,
                message=f"Temperature {temperature}°C is optimal",
                value=temperature,
                limit="15-25°C",
                recommendation="Excellent temperature range for battery performance and longevity."
            ))
        else:
            checks.append(SafetyCheck(
                parameter="Temperature",
                level=SafetyLevel.GOOD,
                message=f"Temperature {temperature}°C is acceptable",
                value=temperature,
                limit="15-25°C",
                recommendation="Consider 15-25°C for optimal performance."
            ))
        
        return checks
    
    @classmethod
    def _check_charge_voltage_safety(cls, voltage: float) -> List[SafetyCheck]:
        """Check charge voltage safety"""
        checks = []
        limits = cls.VOLTAGE_LIMITS
        
        if voltage > limits['charge_critical']:
            checks.append(SafetyCheck(
                parameter="Charge Voltage",
                level=SafetyLevel.CRITICAL,
                message=f"Charge voltage {voltage}V exceeds safe limit",
                value=voltage,
                limit=limits['charge_critical'],
                recommendation="Risk of electrolyte decomposition and gas evolution. Reduce below 4.2V."
            ))
        elif voltage > limits['charge_warning']:
            checks.append(SafetyCheck(
                parameter="Charge Voltage",
                level=SafetyLevel.WARNING,
                message=f"Charge voltage {voltage}V may reduce cycle life",
                value=voltage,
                limit=limits['charge_warning'],
                recommendation="Consider 4.0-4.1V for better longevity while maintaining good capacity."
            ))
        elif voltage <= limits['charge_optimal_max']:
            checks.append(SafetyCheck(
                parameter="Charge Voltage",
                level=SafetyLevel.OPTIMAL,
                message=f"Charge voltage {voltage}V is optimal",
                value=voltage,
                limit="≤4.1V",
                recommendation="Excellent voltage for balancing capacity and cycle life."
            ))
        else:
            checks.append(SafetyCheck(
                parameter="Charge Voltage",
                level=SafetyLevel.GOOD,
                message=f"Charge voltage {voltage}V is acceptable",
                value=voltage,
                limit="≤4.2V",
                recommendation="Standard charging voltage. Consider 4.0-4.1V for extended life."
            ))
        
        return checks
    
    @classmethod
    def _check_discharge_voltage_safety(cls, voltage: float) -> List[SafetyCheck]:
        """Check discharge voltage safety"""
        checks = []
        limits = cls.VOLTAGE_LIMITS
        
        if voltage < limits['discharge_critical']:
            checks.append(SafetyCheck(
                parameter="Discharge Voltage",
                level=SafetyLevel.CRITICAL,
                message=f"Discharge voltage {voltage}V is critically low",
                value=voltage,
                limit=limits['discharge_critical'],
                recommendation="Risk of copper dissolution from current collector. Increase above 2.5V."
            ))
        elif voltage < limits['discharge_warning']:
            checks.append(SafetyCheck(
                parameter="Discharge Voltage",
                level=SafetyLevel.WARNING,
                message=f"Discharge voltage {voltage}V causes deep discharge",
                value=voltage,
                limit=limits['discharge_warning'],
                recommendation="Deep discharge reduces capacity retention. Consider 2.8-3.0V cutoff."
            ))
        elif voltage >= limits['discharge_optimal_min']:
            checks.append(SafetyCheck(
                parameter="Discharge Voltage",
                level=SafetyLevel.OPTIMAL,
                message=f"Discharge voltage {voltage}V is optimal",
                value=voltage,
                limit="≥2.8V",
                recommendation="Good cutoff voltage for capacity utilization and battery health."
            ))
        else:
            checks.append(SafetyCheck(
                parameter="Discharge Voltage",
                level=SafetyLevel.GOOD,
                message=f"Discharge voltage {voltage}V is acceptable",
                value=voltage,
                limit="≥2.5V",
                recommendation="Consider 2.8-3.0V for better capacity retention."
            ))
        
        return checks
    
    @classmethod
    def _check_voltage_window_safety(cls, charge_v: float, discharge_v: float) -> List[SafetyCheck]:
        """Check voltage window safety"""
        checks = []
        window = charge_v - discharge_v
        
        if window < 1.0:
            checks.append(SafetyCheck(
                parameter="Voltage Window",
                level=SafetyLevel.WARNING,
                message=f"Voltage window {window:.1f}V is narrow",
                value=window,
                limit="≥1.2V",
                recommendation="Narrow window limits capacity utilization. Consider wider range."
            ))
        elif window > 2.0:
            checks.append(SafetyCheck(
                parameter="Voltage Window",
                level=SafetyLevel.WARNING,
                message=f"Voltage window {window:.1f}V is very wide",
                value=window,
                limit="≤1.8V",
                recommendation="Very wide window may stress battery. Consider narrower range."
            ))
        elif 1.4 <= window <= 1.7:
            checks.append(SafetyCheck(
                parameter="Voltage Window",
                level=SafetyLevel.OPTIMAL,
                message=f"Voltage window {window:.1f}V is optimal",
                value=window,
                limit="1.4-1.7V",
                recommendation="Excellent balance of capacity utilization and battery health."
            ))
        else:
            checks.append(SafetyCheck(
                parameter="Voltage Window",
                level=SafetyLevel.GOOD,
                message=f"Voltage window {window:.1f}V is acceptable",
                value=window,
                limit="1.2-1.8V",
                recommendation="Good voltage range for testing."
            ))
        
        return checks
    
    @classmethod
    def _check_charge_current_safety(cls, current_str: str) -> List[SafetyCheck]:
        """Check charge current safety"""
        checks = []
        limits = cls.CURRENT_LIMITS
        
        try:
            # Parse C-rate from string like "1C", "1.5C", or numeric value
            if isinstance(current_str, str) and 'C' in current_str:
                c_rate = float(current_str.replace('C', ''))
            else:
                c_rate = float(current_str)  # Assume numeric value is C-rate
            
            if c_rate > limits['charge_critical']:
                checks.append(SafetyCheck(
                    parameter="Charge Current",
                    level=SafetyLevel.CRITICAL,
                    message=f"Charge rate {c_rate}C is critically high",
                    value=f"{c_rate}C",
                    limit=f"≤{limits['charge_critical']}C",
                    recommendation="Risk of lithium plating and dendrite growth. Reduce to ≤1.5C."
                ))
            elif c_rate > limits['charge_warning']:
                checks.append(SafetyCheck(
                    parameter="Charge Current",
                    level=SafetyLevel.WARNING,
                    message=f"Charge rate {c_rate}C is high",
                    value=f"{c_rate}C",
                    limit=f"≤{limits['charge_warning']}C",
                    recommendation="Fast charging may reduce cycle life. Consider ≤1C for longevity."
                ))
            elif c_rate <= limits['charge_optimal']:
                checks.append(SafetyCheck(
                    parameter="Charge Current",
                    level=SafetyLevel.OPTIMAL,
                    message=f"Charge rate {c_rate}C is optimal",
                    value=f"{c_rate}C",
                    limit="≤1C",
                    recommendation="Excellent charging rate for battery health and longevity."
                ))
            else:
                checks.append(SafetyCheck(
                    parameter="Charge Current",
                    level=SafetyLevel.GOOD,
                    message=f"Charge rate {c_rate}C is acceptable",
                    value=f"{c_rate}C",
                    limit="≤1.5C",
                    recommendation="Good charging rate. Consider ≤1C for maximum longevity."
                ))
                
        except (ValueError, TypeError):
            checks.append(SafetyCheck(
                parameter="Charge Current",
                level=SafetyLevel.WARNING,
                message="Invalid charge current format",
                value=current_str,
                limit="Valid C-rate",
                recommendation="Use format like '1C', '0.5C', etc."
            ))
        
        return checks
    
    @classmethod
    def _check_discharge_current_safety(cls, current_str: str) -> List[SafetyCheck]:
        """Check discharge current safety"""
        checks = []
        limits = cls.CURRENT_LIMITS
        
        try:
            # Parse C-rate (handle negative values for discharge)
            if isinstance(current_str, str) and 'C' in current_str:
                c_rate = abs(float(current_str.replace('C', '')))
            else:
                c_rate = abs(float(current_str))
            
            if c_rate > limits['discharge_critical']:
                checks.append(SafetyCheck(
                    parameter="Discharge Current",
                    level=SafetyLevel.CRITICAL,
                    message=f"Discharge rate {c_rate}C is critically high",
                    value=f"{c_rate}C",
                    limit=f"≤{limits['discharge_critical']}C",
                    recommendation="Risk of overheating and thermal damage. Reduce to ≤2C."
                ))
            elif c_rate > limits['discharge_warning']:
                checks.append(SafetyCheck(
                    parameter="Discharge Current",
                    level=SafetyLevel.WARNING,
                    message=f"Discharge rate {c_rate}C is high",
                    value=f"{c_rate}C",
                    limit=f"≤{limits['discharge_warning']}C",
                    recommendation="High discharge rate reduces efficiency. Consider ≤1C for optimal performance."
                ))
            elif c_rate <= limits['discharge_optimal']:
                checks.append(SafetyCheck(
                    parameter="Discharge Current",
                    level=SafetyLevel.OPTIMAL,
                    message=f"Discharge rate {c_rate}C is optimal",
                    value=f"{c_rate}C",
                    limit="≤1C",
                    recommendation="Excellent discharge rate for efficiency and battery health."
                ))
            else:
                checks.append(SafetyCheck(
                    parameter="Discharge Current",
                    level=SafetyLevel.GOOD,
                    message=f"Discharge rate {c_rate}C is acceptable",
                    value=f"{c_rate}C",
                    limit="≤2C",
                    recommendation="Good discharge rate. Consider ≤1C for maximum efficiency."
                ))
                
        except (ValueError, TypeError):
            checks.append(SafetyCheck(
                parameter="Discharge Current",
                level=SafetyLevel.WARNING,
                message="Invalid discharge current format",
                value=current_str,
                limit="Valid C-rate",
                recommendation="Use format like '1C', '0.5C', etc."
            ))
        
        return checks
    
    @classmethod
    def _check_cycling_safety(cls, num_cycles: int) -> List[SafetyCheck]:
        """Check cycling protocol safety"""
        checks = []
        
        if num_cycles > 10000:
            checks.append(SafetyCheck(
                parameter="Cycle Count",
                level=SafetyLevel.WARNING,
                message=f"Very high cycle count: {num_cycles}",
                value=num_cycles,
                limit="≤5000 recommended",
                recommendation="Extremely long test duration. Consider shorter test or accelerated conditions."
            ))
        elif num_cycles > 5000:
            checks.append(SafetyCheck(
                parameter="Cycle Count",
                level=SafetyLevel.CAUTION,
                message=f"High cycle count: {num_cycles}",
                value=num_cycles,
                limit="≤1000 typical",
                recommendation="Long test duration. Ensure adequate monitoring and safety systems."
            ))
        elif num_cycles <= 1000:
            checks.append(SafetyCheck(
                parameter="Cycle Count",
                level=SafetyLevel.GOOD,
                message=f"Reasonable cycle count: {num_cycles}",
                value=num_cycles,
                limit="Standard range",
                recommendation="Appropriate for characterization and validation testing."
            ))
        
        return checks
    
    @classmethod
    def _check_combined_safety(cls, temp: Optional[float], charge_v: Optional[float], 
                              charge_i: Optional[str]) -> List[SafetyCheck]:
        """Check combined parameter safety interactions"""
        checks = []
        
        # High temperature + high voltage combination
        if temp is not None and charge_v is not None:
            if temp > 40 and charge_v > 4.15:
                checks.append(SafetyCheck(
                    parameter="Temperature + Voltage",
                    level=SafetyLevel.WARNING,
                    message=f"High temperature ({temp}°C) + high voltage ({charge_v}V) combination",
                    value=f"{temp}°C, {charge_v}V",
                    limit="<40°C or <4.15V",
                    recommendation="Combination accelerates electrolyte degradation. Reduce temperature or voltage."
                ))
        
        # High temperature + fast charging combination  
        if temp is not None and charge_i is not None:
            try:
                if isinstance(charge_i, str) and 'C' in charge_i:
                    c_rate = float(charge_i.replace('C', ''))
                else:
                    c_rate = float(charge_i)
                    
                if temp > 35 and c_rate > 1.0:
                    checks.append(SafetyCheck(
                        parameter="Temperature + Charge Rate",
                        level=SafetyLevel.WARNING,
                        message=f"Elevated temperature ({temp}°C) + fast charging ({c_rate}C)",
                        value=f"{temp}°C, {c_rate}C",
                        limit="<35°C or <1C",
                        recommendation="Heat generation may cause thermal stress. Reduce temperature or current."
                    ))
            except (ValueError, TypeError):
                pass
        
        return checks
    
    @classmethod
    def get_safety_summary(cls, checks: List[SafetyCheck]) -> Dict[str, Any]:
        """Generate overall safety summary"""
        if not checks:
            return {
                "overall_level": SafetyLevel.GOOD,
                "summary": "No safety analysis performed - insufficient data",
                "critical_count": 0,
                "warning_count": 0,
                "recommendation": "Ensure all parameters are specified for comprehensive analysis."
            }
        
        # Count safety levels
        level_counts = {}
        for level in SafetyLevel:
            level_counts[level.value] = sum(1 for check in checks if check.level == level)
        
        # Determine overall safety level
        if level_counts['critical'] > 0:
            overall_level = SafetyLevel.CRITICAL
            summary = f"CRITICAL SAFETY ISSUES FOUND - {level_counts['critical']} critical issues require immediate attention"
        elif level_counts['warning'] > 0:
            overall_level = SafetyLevel.WARNING
            summary = f"Safety warnings detected - {level_counts['warning']} parameters need attention"
        elif level_counts['caution'] > 0:
            overall_level = SafetyLevel.CAUTION
            summary = f"Protocol requires careful monitoring - {level_counts['caution']} caution items"
        elif level_counts['optimal'] > 0:
            overall_level = SafetyLevel.OPTIMAL
            summary = f"Excellent protocol configuration - {level_counts['optimal']} parameters optimized"
        else:
            overall_level = SafetyLevel.GOOD
            summary = "Protocol parameters within safe operating limits"
        
        # Generate recommendation
        if overall_level == SafetyLevel.CRITICAL:
            recommendation = "DO NOT PROCEED - Address critical safety issues before testing"
        elif overall_level == SafetyLevel.WARNING:
            recommendation = "Review warnings and consider parameter adjustments for optimal safety"
        elif overall_level == SafetyLevel.OPTIMAL:
            recommendation = "Proceed with confidence - excellent parameter selection"
        else:
            recommendation = "Safe to proceed - consider optimizations for best performance"
        
        return {
            "overall_level": overall_level,
            "summary": summary,
            "critical_count": level_counts['critical'],
            "warning_count": level_counts['warning'],
            "caution_count": level_counts['caution'],
            "good_count": level_counts['good'],
            "optimal_count": level_counts['optimal'],
            "recommendation": recommendation,
            "total_checks": len(checks)
        }