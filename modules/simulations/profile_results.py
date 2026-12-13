"""PyBaMM 26.10 observation-cache adapter for full-state cell profiles."""

ADAPTIVE_REPORTING = "adaptive IDAKLU steps"


def profile_observations(solution, names):
    """Evaluate full-state DFN outputs together on the original adaptive grid.

    PyBaMM 26.10 normally serializes a CasADi function and passes the same
    state trajectory to IDAKLU for each variable. Stack compatible expressions
    once per step instead. Never cache state or functions across simulations.
    """
    import numpy as np
    import pybamm
    from pybammsolvers import idaklu

    if (solution.variables_returned or not 1 <= len(solution.all_models) <= 2
            or any(not isinstance(y, np.ndarray) or not y.flags.f_contiguous
                   or y.ndim != 2 or y.shape[1] != t.size or not t.size
                   for y, t in zip(solution.all_ys, solution.all_ts, strict=True))):
        return {}
    grouped = {}
    for name in dict.fromkeys(names):
        try:
            symbols = [model.get_processed_variable_or_event(name) for model in solution.all_models]
            # Constants can fold differently when concatenated. Leave them,
            # time integrals and higher-dimensional fields to PyBaMM.
            if any(v.is_constant() or v.size != symbols[0].size
                   or v.has_symbol_of_classes((pybamm.ExplicitTimeIntegral, pybamm.DiscreteTimeSum))
                   or (v.size != 1 and (v.mesh is None or v.size not in (v.mesh.npts, v.mesh.npts + 1)))
                   for v in symbols):
                continue
            grouped[name] = symbols
        except (KeyError, ValueError, AttributeError, NotImplementedError):
            continue
    if not grouped:
        return {}
    rows = sum(int(symbols[0].size) for symbols in grouped.values())
    functions = []
    for i, (state, inputs) in enumerate(zip(solution.all_ys, solution.all_inputs, strict=True)):
        expression = pybamm.NumpyConcatenation(*(symbols[i] for symbols in grouped.values()))
        function = solution.process_casadi_var(expression, inputs, state.shape)
        if function.size_out(0) != (rows, 1) or function.nnz_out(0) != rows:
            return {}
        functions.append(function.serialize())
    vector = idaklu.VectorRealtypeNdArray
    values = idaklu.observe(vector(solution.all_ts), vector(solution.all_ys),
                            vector(solution.all_inputs_stacked), functions, True, [rows, len(solution.t)])
    if values.shape != (rows, len(solution.t)):
        return {}
    result = {}
    offset = 0
    for name, symbols in grouped.items():
        size = int(symbols[0].size)
        result[name] = (values[offset] if size == 1 else values[offset:offset + size], symbols[0])
        offset += size
    return result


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
