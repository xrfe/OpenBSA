"""Small-signal impedance at a rested operating point using native PyBaMM."""
from math import isfinite, tau

from modules.parameters.material_policy import recipe_for_config

DEFAULT_SOC = .5
FREQUENCY_MIN_HZ = .01
FREQUENCY_MAX_HZ = 10_000
FREQUENCY_COUNT = 61
MAX_SOC_POINTS = 5


def soc_values(text):
    """Parse one or more comma-separated percentages in display order."""
    if not isinstance(text, str) or len(text) > 100 or len(parts := text.split(",")) > MAX_SOC_POINTS:
        raise ValueError(f"Enter up to {MAX_SOC_POINTS} SOC percentages separated by commas.")
    try:
        values = [float(part.strip()) / 100 for part in parts]
    except ValueError:
        raise ValueError("Enter one or more SOC percentages separated by commas, such as 20, 50, 80.") from None
    for soc in values:
        validate_soc(soc)
    return tuple(dict.fromkeys(values))


def validate_soc(soc):
    if isinstance(soc, bool) or not isinstance(soc, (int, float)) or not 0 < soc < 1:
        raise ValueError("EIS state of charge must be between 0% and 100%, exclusive.")


def frequency_grid(min_hz, max_hz):
    if (any(isinstance(value, bool) or not isinstance(value, (int, float))
            for value in (min_hz, max_hz))
            or not 0 < min_hz < max_hz or not isfinite(tau * max_hz)):
        raise ValueError("Enter positive frequency limits in Hz, with the minimum below the maximum.")
    import numpy as np

    frequencies = np.geomspace(max_hz, min_hz, FREQUENCY_COUNT)
    if not np.isfinite(frequencies).all() or not np.all(np.diff(frequencies) < 0):
        raise ValueError("Choose frequency limits far enough apart to resolve the sweep.")
    return frequencies


def check_scope(config):
    recipe = recipe_for_config(config)
    if recipe.model != "DFN" or recipe.topology != "full cell" or config.parameters.get("enable_pack"):
        raise ValueError("EIS requires a single full-cell DFN result.")
    if recipe.degradation_modes:
        raise ValueError("EIS currently uses fresh-cell parameters. Select a DFN result with degradation off.")


def solve(config, soc=DEFAULT_SOC, *, min_hz=FREQUENCY_MIN_HZ, max_hz=FREQUENCY_MAX_HZ):
    """Rebuild the recorded setup at zero DC current and the specified SOC."""
    validate_soc(soc)
    frequencies = frequency_grid(min_hz, max_hz)
    check_scope(config)
    import numpy as np
    import pybamm
    from pybamm.expression_tree.exceptions import DiscretisationError, ModelError, OptionError, ShapeError, SolverError
    from .preparation import prepare_cell
    from .pybamm_simulation import PyBaMMSimulationEngine

    engine = PyBaMMSimulationEngine()
    try:
        prepared = prepare_cell(config, engine.model_manager, engine.protocol_manager,
                                engine.pybamm_protocol_converter, equilibrium_soc=soc)
        solution = pybamm.EISSimulation(prepared.model, parameter_values=prepared.parameters,
                                       var_pts=prepared.mesh).solve(frequencies)
    except (DiscretisationError, ModelError, OptionError, ShapeError, SolverError) as exc:
        raise ValueError(f"PyBaMM could not solve impedance for this cell configuration. {exc}") from exc
    impedance = solution["Impedance [Ohm]"]
    if impedance.shape != frequencies.shape or not np.isfinite(impedance).all():
        raise ValueError("PyBaMM returned an incomplete or nonfinite impedance spectrum.")
    return {"frequency_hz": frequencies.tolist(), "real_ohm": impedance.real.tolist(),
            "imag_ohm": impedance.imag.tolist(), "soc": soc,
            "temperature_c": float(prepared.parameters["Ambient temperature [K]"]) - 273.15,
            "parameter_set": prepared.recipe.base_bundle, "profile": config.profile_id,
            "surface_form": prepared.model.options["surface form"]}
