"""Local diagnostics on frozen, time-weighted calibration residuals."""
from math import log

import numpy as np


def diagnose(space, values, residual):
    """Differentiate in log space without updating the search."""
    names = [p.field for p in space]
    base = residual(values)
    steps, columns, warnings = {}, [], []
    for p in space:
        x = log(values[p.field])
        sides = []
        for sign, bound in ((-1, p.lower), (1, p.upper)):
            delta = sign * min(.005, abs(log(bound) - x))
            if abs(delta) < 1e-6:
                continue
            try:
                r = residual({**values, p.field: p.decode(x + delta)})
            except ValueError:
                continue
            if np.isfinite(r).all():
                sides.append((delta, r))
        steps[p.field] = [s for s, _ in sides]
        if not sides:
            return {"available": False, "fields": names, "log_steps": steps}, [
                f"No feasible sensitivity probe for {p.field}. Identifiability is unavailable."]
        if len(sides) == 1:
            warnings.append(f"{p.field} sensitivity uses a one-sided difference.")
            sides.append((0., base))
        (a, left), (b, right) = sides
        columns.append((right - left) / (b - a))

    jac = np.column_stack(columns)
    _, singular, vt = np.linalg.svd(jac, full_matrices=False)
    rank = int(np.linalg.matrix_rank(jac))
    strengths = np.linalg.norm(jac, axis=0)
    condition, correlation = None, None
    if rank < len(names):
        warnings.append("Rank-deficient calibration sensitivities. The parameters cannot be separated locally.")
    else:
        condition = float(singular[0] / singular[-1])
        if condition >= 100:
            warnings.append("Ill-conditioned calibration sensitivities. Small errors can change the fit substantially.")
        # Normalized inverse information, up to a common residual variance.
        factor = vt.T * (singular[-1] / singular)
        factor /= np.linalg.norm(factor, axis=1, keepdims=True)
        correlation = np.clip(factor @ factor.T, -1., 1.)
        for i, j in zip(*np.triu_indices(len(names), 1)):
            if abs(correlation[i, j]) >= .95:
                warnings.append(f"Strong local parameter correlation between {names[i]} and {names[j]} "
                                f"({correlation[i, j]:.3f}).")
        correlation = correlation.tolist()
    return {"available": True, "fields": names, "log_steps": steps,
            "weighted_sensitivity_v_per_log_unit": dict(zip(names, strengths.tolist())),
            "singular_values": singular.tolist(), "rank": rank,
            "condition_number": condition, "local_parameter_correlation": correlation}, warnings
