"""Solver-independent parameter space and bounded SciPy searches."""
from dataclasses import dataclass
from math import exp, isfinite
from typing import Callable

import numpy as np
from scipy.optimize import differential_evolution, least_squares, minimize_scalar

MAX_CALIBRATION_SOLVES = 16
METHODS = ("default", "multistart", "differential_evolution", "hybrid")
SEARCH_SEED = 42


@dataclass(frozen=True)
class Parameter:
    field: str
    lower: float
    upper: float
    initial: float

    def __post_init__(self):
        if not (0 < self.lower < self.upper and isfinite(self.upper)
                and 0 < self.initial and isfinite(self.initial)):
            raise ValueError(f"{self.field} requires positive finite bounds and starting value.")

    def decode(self, x):
        return min(self.upper, max(self.lower, exp(float(x))))


@dataclass
class SearchResult:
    values: dict
    trials: list
    warnings: list
    method: str
    stages: list


def optimize(parameters: list[Parameter], residual: Callable[[dict], np.ndarray], *,
             strategy="default", normalized=False, refinement=None, accept=None) -> SearchResult:
    """Minimize the norm of a fixed-size weighted residual vector in log space."""
    if strategy not in METHODS:
        raise ValueError("Unknown fitting method.")
    low = np.log([p.lower for p in parameters])
    high = np.log([p.upper for p in parameters])
    start = np.clip(np.log([p.initial for p in parameters]), low, high)
    if refinement:
        start = np.log([refinement["start"][p.field] for p in parameters])
    trials, rejected, warnings = {}, [], []
    stages = []
    best = None
    size = None

    def evaluate(x, *, require_feasible=False):
        nonlocal best, size
        values = {p.field: p.decode(v) for p, v in zip(parameters, x, strict=True)}
        key = tuple(values.values())
        try:
            r = np.asarray(residual(values), dtype=float)
            if not np.isfinite(r).all():
                raise ValueError("Nonfinite residual.")
        except ValueError as exc:
            rejected.append(str(exc))
            trials[key] = None
            if require_feasible:
                raise ValueError("Cannot replay the starting point. " + str(exc)) from exc
            if size is None:
                return None
            return np.full(size, 1e6)
        size = len(r)
        score = float(np.linalg.norm(r))
        trials[key] = score
        if (best is None or score < best[0]) and (accept is None or accept(values)):
            best = score, values, np.array(x)
        return r

    if strategy in ("differential_evolution", "hybrid"):
        method = strategy

        def energy(x):
            r = evaluate(x)
            return float(np.linalg.norm(r)) if r is not None else 1e6

        # Include the user's starting point. Keep the global search independent
        # of local polishing so its cost and accuracy can be compared directly.
        fit = differential_evolution(energy, list(zip(low, high)), x0=start,
                                     rng=np.random.default_rng(SEARCH_SEED), popsize=3,
                                     maxiter=6, polish=False, tol=1e-4, workers=1)
        if best is None:
            raise ValueError("No feasible differential evolution trial. " + rejected[0])
        if strategy == "hybrid":
            stages.append({"method": "differential_evolution", "trials": len(trials),
                           "converged": bool(fit.success), "best_values": best[1],
                           "best_calibration_rmse_v": best[0]})
            if not fit.success:
                warnings.append("Differential evolution reached its budget before local refinement.")
            start = best[2].copy()

    if len(parameters) == 1 and strategy == "default" and not refinement:
        method = "bounded scalar"
        scores = {}

        def objective(x):
            if x not in scores:
                r = evaluate([x])
                scores[x] = float(np.linalg.norm(r)) if r is not None else 1e6
            return scores[x]

        for x in np.linspace(low[0], high[0], 5):
            objective(float(x))
        objective(float(start[0]))
        if sum(v is not None for v in trials.values()) < 2:
            raise ValueError("Fewer than two values could replay the calibration trace. "
                             + (rejected[0] if rejected else ""))
        grid = sorted(scores)
        at = grid.index(min(scores, key=scores.get))
        fit = minimize_scalar(objective, method="bounded",
                              bounds=(grid[max(0, at - 1)], grid[min(len(grid) - 1, at + 1)]),
                              options={"maxiter": MAX_CALIBRATION_SOLVES - len(scores), "xatol": .003})
    elif strategy != "differential_evolution":
        method = "hybrid" if strategy == "hybrid" else "bounded trust-region least squares"
        # Absolute log increments also perturb parameters close to 1 in SI units.
        def jacobian(x):
            base = evaluate(x)
            if base is None:
                raise ValueError("Cannot replay the starting point. " + rejected[0])
            columns = []
            for i in range(len(x)):
                for direction in (1, -1):
                    shifted = x.copy()
                    shifted[i] = np.clip(x[i] + direction * .005, low[i], high[i])
                    delta = shifted[i] - x[i]
                    if abs(delta) < min(.002, (high[i] - low[i]) / 3):
                        continue
                    other = evaluate(shifted)
                    if np.linalg.norm(other) < 1e6:
                        columns.append((other - base) / delta)
                        break
                else:
                    raise ValueError(f"No feasible perturbation for {parameters[i].field}.")
            return np.column_stack(columns)

        starts = [start]
        if strategy == "multistart":
            method = strategy
            # A reflected pair samples opposite halves of each log interval.
            offset = np.random.default_rng(SEARCH_SEED).uniform(.15, .35, len(start))
            starts.extend([low + offset * (high - low), high - offset * (high - low)])
        fits = []
        for index, point in enumerate(starts):
            try:
                evaluate(point, require_feasible=True)
                budget = 7 if strategy == "hybrid" else (12 if index == 0 else 5)
                if refinement:
                    budget = refinement["max_nfev"]
                fits.append(least_squares(evaluate, point, jac=jacobian, bounds=(low, high), method="trf",
                                          max_nfev=budget, ftol=1e-4, xtol=1e-5, gtol=1e-7))
            except ValueError as exc:
                if strategy == "hybrid":
                    warnings.append(f"Local refinement stopped. Retaining the best feasible trial. {exc}")
                    break
                if strategy != "multistart":
                    raise
                warnings.append(f"Start {index + 1} failed: {exc}")
        if strategy == "hybrid":
            stages.append({"method": "least_squares", "trials": len(trials) - stages[0]["trials"],
                           "converged": bool(fits and fits[0].success), "best_values": best[1],
                           "best_calibration_rmse_v": best[0]})
            if fits and not fits[0].success:
                warnings.append("Local refinement reached its evaluation budget.")
        elif not fits:
            raise ValueError("All starts failed. " + warnings[0])
        else:
            fit = min(fits, key=lambda result: result.cost)
            if best is None:
                raise ValueError("No calibration trial satisfied all joint accuracy limits. "
                                 "Check the cell inputs, bounds and starting point.")
            if refinement:
                stages.append({"method": "least_squares", "trials": len(trials), "nfev": fit.nfev,
                               "converged": bool(fit.success), "reason": fit.message,
                               "best_calibration_rmse_v": best[0], "best_values": best[1]})
            if any(not result.success for result in fits if result is not fit):
                warnings.append("An additional start reached its evaluation budget.")
            if np.linalg.matrix_rank(fit.jac) < len(parameters):
                warnings.append("The local sensitivities are rank deficient. These data cannot separate all parameters.")

    score, values, x = best
    for p, distance in zip(parameters, np.minimum(x - low, high - x)):
        if distance < .01:
            warnings.append(f"{p.field} is at or near a bound. Check capacity, electrode properties and SOC.")
    if max(v for v in trials.values() if v is not None) - score < .001:
        change = "Normalized error changes by less than 0.001" if normalized else "Calibration RMSE changes by less than 1 mV"
        warnings.append(f"{change} across trials. The fit is weakly constrained.")
    if strategy != "hybrid" and not fit.success:
        warnings.append("The search reached its evaluation budget. The best tested values are shown.")
    if rejected:
        warnings.append(f"{len(rejected)} trials could not reproduce all calibration traces.")
    history = [{"values": dict(zip(values, key)), "calibration_rmse_v": val}
               for key, val in sorted(trials.items())]
    return SearchResult(values, history, warnings, method, stages)
