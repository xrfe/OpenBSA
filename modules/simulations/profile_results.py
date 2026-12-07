"""PyBaMM 26.10 observation-cache adapter for full-state cell profiles."""

ADAPTIVE_REPORTING = "adaptive IDAKLU steps"


def observed_entries(solution, name):
    """Free the derived observation while keeping the solver's full state."""
    try:
        return solution[name].entries
    finally:
        if not solution.variables_returned:
            solution._variables.pop(name, None)


def release_observation_cache(solution):
    if not solution.variables_returned:
        solution._variables.clear()
        solution._data.clear()


def release_compiled_observers(solution):
    """Keep full state and model expressions, discard rebuildable CasADi leaves."""
    if not solution.variables_returned:
        for model in dict.fromkeys(solution.all_models):
            model._observer_cache = None
