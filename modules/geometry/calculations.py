"""Pure geometry arithmetic; lengths use the units stated by each interface."""
import math
from constants import DEFAULT_PARAMS

def envelope_metrics(dimensions_m):
    """Return volume (m3) and external surface area (m2), using SI dimensions."""
    values = dimensions_m
    if len(values) == 2:
        radius, height = values[0] / 2, values[1]
        volume, surface = math.pi * radius**2 * height, 2 * math.pi * radius * (radius + height)
    else:
        length, width, thickness = values
        volume = length * width * thickness
        surface = 2 * (length * width + length * thickness + width * thickness)
    return volume, surface

def disc_overlap_area(working_diameter_m, lithium_diameter_m):
    """Concentric electrode overlap in m2; callers retain fit validation."""
    return math.pi*min(working_diameter_m,lithium_diameter_m)**2/4

def calculate_cell_volume(geometry_type, **params):
    """Calculate cell volume based on geometry"""
    import math

    if geometry_type == "cyl":
        diameter = params.get("cell_d", DEFAULT_PARAMS["cell_d"])
        height = params.get("cell_h", DEFAULT_PARAMS["cell_h"])
        radius = diameter / 2
        return math.pi * (radius ** 2) * height  # mm³

    elif geometry_type == "pris":
        length = params.get("pris_L", DEFAULT_PARAMS["pris_L"])
        width = params.get("pris_W", DEFAULT_PARAMS["pris_W"])
        thickness = params.get("pris_T", DEFAULT_PARAMS["pris_T"])
        return length * width * thickness  # mm³

    elif geometry_type == "pouch":
        length = params.get("pouch_L", DEFAULT_PARAMS["pouch_L"])
        width = params.get("pouch_W", DEFAULT_PARAMS["pouch_W"])
        thickness = params.get("pouch_T", DEFAULT_PARAMS["pouch_T"])
        return length * width * thickness  # mm³

    elif geometry_type == "coin":
        diameter = params.get("coin_d", DEFAULT_PARAMS["coin_d"])
        height = params.get("coin_h", DEFAULT_PARAMS["coin_h"])
        radius = diameter / 2
        return math.pi * (radius ** 2) * height  # mm³

    return 0

