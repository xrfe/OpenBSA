"""Compatibility entry point for the graphite/NMC cell with ageing parameters."""


def get_parameter_values():
    from .recipes.graphite_nmc import parameter_values

    return parameter_values("OKane2022")


def __getattr__(name):
    """Resolve historic named imports to the installed PyBaMM functions."""
    if not name.startswith("_"):
        for value in get_parameter_values().values():
            if callable(value) and getattr(value, "__name__", None) == name:
                return value
    raise AttributeError(name)
