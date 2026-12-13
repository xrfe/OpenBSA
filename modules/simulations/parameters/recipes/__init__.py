"""Dispatch physical assembly for recipes selected by the material policy."""

from . import graphite_lco, graphite_lfp, graphite_lmo, graphite_nca, graphite_nmc, graphite_silicon_nmc, lithium_half_cell, lto_nmc


def parameter_values(component_recipe, bundle):
    loaders = {
        "graphite-lco-v1": graphite_lco.parameter_values,
        "graphite-lfp-v1": graphite_lfp.parameter_values,
        "graphite-lmo-research-v1": graphite_lmo.parameter_values,
        "graphite-nca-v1": graphite_nca.parameter_values,
        "graphite-nmc-v1": graphite_nmc.parameter_values,
        "graphite-silicon-nmc-v1": graphite_silicon_nmc.parameter_values,
        "lto-nmc-research-v1": lto_nmc.parameter_values,
        "lithium-metal-half-cell-v1": lithium_half_cell.parameter_values,
    }
    return loaders[component_recipe](bundle)
