"""Domain contracts/behavior, separate from presentation adapters."""
from typing import List, Dict, Any, Optional
import numpy as np
from constants import DEFAULT_PARAMS
from .contracts import ProtocolStep, CyclingProtocol
import pandas as pd
import base64
import io

class CustomProtocol:
    """Custom Protocol generation and management"""

    @staticmethod
    def current_profile(file_contents, num_cycles=1):
        """Actual scheduled profile; CV current is unknown until solving."""
        from modules.simulations.pybamm_protocols import PyBaMMProtocolConverter
        if type(num_cycles) is not int or num_cycles < 1:
            raise ValueError("Cycle count must be a positive integer")
        protocol = CustomProtocol.parse(file_contents, num_cycles=num_cycles)
        converter = PyBaMMProtocolConverter()
        times, currents, elapsed = [], [], 0.0
        for _ in range(num_cycles):
            for step in protocol.steps:
                converter._convert_step_to_pybamm(step)
                current = step.current if step.step_type == "CC" else (0 if step.step_type == "Rest" else None)
                times.extend((elapsed, elapsed + step.duration))
                currents.extend((current, current))
                elapsed += step.duration
        return {"time": times, "current": currents}
    
    @staticmethod
    def parse(file_contents: str, **kwargs):
        """Parse custom protocol from uploaded file
        
        Supports two formats:
        1. Traditional format: [step_type, duration, current, voltage]  
        2. Drive current format: [time, current]
        """
        from .contracts import ProtocolStep, CyclingProtocol
        
        try:
            # Decode file contents
            if not isinstance(file_contents, str) or len(file_contents) > 2_000_000:
                raise ValueError("Upload a CSV smaller than 2 MB encoded")
            content_type, content_string = file_contents.split(',', 1)
            decoded = base64.b64decode(content_string)

            # Parse CSV
            df = pd.read_csv(io.StringIO(decoded.decode('utf-8')))
            from modules.scientific_scope import MAX_EXPERIMENT_STEPS
            if df.empty or len(df) * kwargs.get("num_cycles", 1) > MAX_EXPERIMENT_STEPS:
                raise ValueError("CSV is empty or exceeds the experiment step budget")
            
            # Auto-detect format based on columns
            if 'time' in df.columns and 'current' in df.columns and len(df.columns) == 2:
                # New drive current format: [time, current]
                return CustomProtocol._parse_drive_current_format(df, **kwargs)
            else:
                # Traditional step-based format: [step_type, duration, current, voltage]
                return CustomProtocol._parse_traditional_format(df, **kwargs)

        except Exception as e:
            raise ValueError(f"Error parsing custom protocol: {str(e)}")
    
    @staticmethod
    def _parse_drive_current_format(df: pd.DataFrame, **kwargs):
        """Parse drive current format: [time, current]"""
        from .contracts import ProtocolStep, CyclingProtocol
        
        # Validate data
        if len(df) < 2:
            raise ValueError("Drive current data must have at least 2 time points")
        
        if not np.isfinite(df[['time', 'current']].to_numpy(dtype=float)).all():
            raise ValueError("Drive current values must be finite numbers")
        
        # Validate time is monotonic and starts from 0 or positive
        time_data = df['time'].values
        current_data = df['current'].values
        
        if time_data[0] < 0:
            raise ValueError("Time values must be non-negative")
        
        if not all(time_data[i] > time_data[i-1] for i in range(1, len(time_data))):
            raise ValueError("Time values must be monotonically increasing")
        
        # Convert to protocol steps using piecewise constant current
        steps = []
        for i in range(len(df) - 1):
            t_start = time_data[i]
            t_end = time_data[i + 1]
            duration = t_end - t_start
            current = current_data[i]
            
            if duration > 0:  # Skip zero-duration steps
                step = ProtocolStep(
                    step_type="CC",  # Always constant current for drive cycles
                    duration=duration,
                    current=current,
                    voltage=None
                )
                steps.append(step)
        
        # Create protocol with drive current metadata
        protocol = CyclingProtocol(
            name="Drive Current",
            steps=steps,
            num_cycles=kwargs.get('num_cycles', 1),
            description=f"Drive current protocol with {len(steps)} segments from CSV"
        )
        
        # Store original data for PyBaMM interpolation
        protocol._drive_current_data = {
            'time': time_data.tolist(),
            'current': current_data.tolist(),
            'total_duration': time_data[-1] - time_data[0],
            'format': 'drive_current'
        }
        
        return protocol
    
    @staticmethod
    def _parse_traditional_format(df: pd.DataFrame, **kwargs):
        """Parse traditional step-based format: [step_type, duration, current, voltage]"""
        from .contracts import ProtocolStep, CyclingProtocol
        
        # Validate required columns
        required_columns = ['step_type', 'duration']
        for col in required_columns:
            if col not in df.columns:
                raise ValueError(f"Missing required column: {col}")

        steps = []
        for _, row in df.iterrows():
            limits = {}
            for column in ("voltage_limit", "current_limit"):
                value = row.get(column)
                if pd.notna(value):
                    value = float(value)
                    if not np.isfinite(value) or value <= 0:
                        raise ValueError(f"{column} must be finite and positive")
                    limits[column] = value
            step = ProtocolStep(
                step_type=row['step_type'],
                duration=row.get('duration'),
                current=row.get('current'),
                voltage=row.get('voltage'),
                termination_condition=limits,
            )
            steps.append(step)

        return CyclingProtocol(
            name="Custom",
            steps=steps,
            num_cycles=kwargs.get('num_cycles', 1),
            description="Custom protocol from uploaded file"
        )
    
    @staticmethod
    def build_csv(experiment_strings):
        """Convert absolute-current, voltage-hold and rest steps into importable CSV."""
        import csv
        import math
        import pybamm
        from pybamm.experiment.step.step_termination import CurrentTermination, VoltageTermination
        from modules.scientific_scope import MAX_EXPERIMENT_STEPS

        if not isinstance(experiment_strings, str) or len(experiment_strings) > 40_000:
            raise ValueError("Enter a valid experiment within the input size limit.")
        lines = [line.strip().strip('"') for line in experiment_strings.splitlines() if line.strip()]
        if not lines or len(lines) > MAX_EXPERIMENT_STEPS:
            raise ValueError("Enter at least one step and stay within the experiment step budget.")
        stream = io.StringIO()
        writer = csv.writer(stream)
        writer.writerow(("step_type", "duration", "current", "voltage", "voltage_limit", "current_limit"))
        for line in lines:
            step = pybamm.step.string(line)
            if not math.isfinite(step.duration) or step.duration <= 0:
                raise ValueError("All steps need a positive duration.")
            cc = isinstance(step, pybamm.step.Current)
            cv = isinstance(step, pybamm.step.Voltage)
            if not cc and not cv:
                raise ValueError("Use current in amperes and voltage in volts. Convert C-rates to amperes first.")
            termination = step.termination
            if len(termination) > 1 or any(not isinstance(term, VoltageTermination if cc else CurrentTermination)
                                          or term.operator is not None for term in termination):
                raise ValueError("Use a voltage cutoff for current steps or a current cutoff for voltage holds.")
            cutoff = (termination[0].value if cc else abs(termination[0].value)) if termination else None
            writer.writerow(("Rest" if cc and step.value == 0 else "CC" if cc else "CV", step.duration / 3600,
                             -step.value if cc else None, step.value if cv else None,
                             cutoff if cc else None, cutoff if cv else None))
        return stream.getvalue()

    @staticmethod
    def validate_parameters(**params) -> List[str]:
        """Validate custom protocol parameters"""
        errors = []
        
        file_contents = params.get("file_contents")
        if not file_contents:
            errors.append("No protocol file uploaded")
        
        return errors
    
    @staticmethod
    def get_description(**params) -> str:
        """Get human-readable description of custom protocol"""
        temp = params.get("ambient_temperature", 25.0)
        return f"Custom protocol from uploaded file (T={temp}°C)"
    
    
    @staticmethod
    def create_template_csv() -> str:
        """Create a template CSV for download (traditional format)"""
        template_data = {
            'step_type': ['CC', 'CV', 'Rest', 'CC', 'Rest'],
            'duration': [1.0, 2.0, 0.1, 1.0, 0.1],
            'current': [2.5, None, None, -2.5, None],
            'voltage': [None, 4.2, None, None, None]
        }
        
        df = pd.DataFrame(template_data)
        return df.to_csv(index=False)
    
    @staticmethod
    def create_drive_current_template_csv() -> str:
        """Create a drive current template CSV for download"""
        # Create a realistic drive current profile (charge-discharge cycle)
        time_points = [0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 2.25, 2.5, 3.0]
        current_points = [2.0, 2.0, 1.0, 0.0, -1.0, -2.0, -2.0, -1.0, 0.0]
        
        template_data = {
            'time': time_points,
            'current': current_points
        }
        
        df = pd.DataFrame(template_data)
        return df.to_csv(index=False)
