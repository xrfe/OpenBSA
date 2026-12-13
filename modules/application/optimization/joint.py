"""Opt-in LG M50 engineering targets. No validation data enter the search."""
import numpy as np

from .events import taper_residual


def limits(events, *, validation=False):
    targets = {"capacity_fraction": .02, "cc_duration_fraction": .02}
    if events["kind"] == "charge":
        targets.update(rmse_v=.025, cv_duration_fraction=.05, cv_current_rmse_a=.08125)
    elif events["cc_a"] >= 5:
        targets.update(rmse_v=.02695 if validation else .022)
    else:
        targets.update(rmse_v=.040)
    return targets


def check(events, score, *, validation=False):
    targets = limits(events, validation=validation)
    if "error" in score:
        return {"limits": targets, "passed": False, "misses": ["incomplete prediction"]}
    values = {**score["errors"], **score}
    misses = [name for name, bound in targets.items() if not abs(values[name]) <= bound]
    return {"limits": targets, "passed": not misses, "misses": misses}


def residual(events, score):
    # Smooth least-squares terms guide the search, while check() controls
    # admission of a trial as the best solution independently of its cost.
    voltage = score["rmse_v"]
    if events["kind"] == "discharge":
        if events["cc_a"] >= 5:
            extra = [voltage / .009, max(0., voltage - .0205) / .001]
        else:
            extra = [max(0., voltage - .0375) / .001]
        return np.r_[score["_residual"], extra]
    timing = abs(score["errors"]["cv_duration_fraction"])
    extra = ([timing / .012, max(0., voltage - .024) / .003] if events["cc_a"] <= 1.5
             else [max(0., timing - .035) / .008])
    return np.r_[taper_residual(score, None), extra]
