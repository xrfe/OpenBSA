"""Assemble the inherited stack for a working electrode versus lithium metal."""

from . import graphite_lco, graphite_nmc, graphite_silicon_nmc


def parameter_values(bundle):
    """Keep source and UI-override order before rebinding the solver domains."""
    if bundle == "Chen2020_composite":
        return graphite_silicon_nmc.parameter_values(bundle)
    if bundle in ("Chen2020", "OKane2022"):
        # LTO has the same O'Kane source keys. Its research laws are applied
        # by the LTO overlay before the working electrode is moved.
        return graphite_nmc.parameter_values(bundle)
    if bundle == "Marquis2019":
        return graphite_lco.parameter_values(bundle)
    raise ValueError(f"No lithium-metal half-cell component recipe for {bundle}")
