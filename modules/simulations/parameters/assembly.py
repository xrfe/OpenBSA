"""Merge explicitly owned PyBaMM keys from one pinned parameter source."""


def assemble(source, components):
    """Partition the source without changing its values, callables or order."""
    assigned = {}
    for component, keys in components.items():
        for key in keys:
            if key in assigned:
                owner, _ = assigned[key]
                raise ValueError(f"{key} is owned by both {owner} and {component}")
            if key not in source:
                raise ValueError(f"Parameter source is missing {key} for {component}")
            assigned[key] = (component, source[key])

    unassigned = source.keys() - assigned.keys()
    if unassigned:
        raise ValueError(f"Unassigned parameter keys: {sorted(unassigned)}")

    return {key: assigned[key][1] for key in source}
