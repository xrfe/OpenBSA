"""Keep named imports from the original full-cell component files working."""


def __getattr__(name):
    if name.startswith("_"):
        raise AttributeError(name)
    from . import cell_level_params

    return getattr(cell_level_params, name)
