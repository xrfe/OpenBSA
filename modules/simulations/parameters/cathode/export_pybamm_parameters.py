#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Jul 24 15:27:39 2024

@author: rhuta
"""
from parameters import LCO, LFP, LMO, LNMO, NCA, NMC
import pybamm
options = {
    "surface form": "differential",
    "SEI": "ec reaction limited",
    "SEI film resistance": "average",
    "SEI porosity change": "true",
    "lithium plating": "partially reversible",
    "particle mechanics": ("swelling and cracking", "swelling only"),
    "SEI on cracks": "true",
    "loss of active material": "stress-driven",
    "thermal": "lumped"    
}
ecm = pybamm.equivalent_circuit.Thevenin()
ecm.print_parameter_info()
spm = pybamm.lithium_ion.SPM()
spm.print_parameter_info()
dfn = pybamm.lithium_ion.DFN()
dfn.print_parameter_info()
