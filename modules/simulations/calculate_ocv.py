#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Oct  6 23:51:37 2025

@author: rhuta
"""

import pybamm
import numpy as np
import matplotlib.pyplot as plt

parameter_values = pybamm.ParameterValues("Mohtat2020")
param            = pybamm.LithiumIonParameters()
Vmin             = 2.5
Vmax             = 4.2
Q_n              = parameter_values.evaluate(param.n.Q_init)
Q_p              = parameter_values.evaluate(param.p.Q_init)
Q_Li             = parameter_values.evaluate(param.Q_Li_particles_init)
U_n              = param.n.prim.U
U_p              = param.p.prim.U
T_ref            = param.T_ref

esoh_solver = pybamm.lithium_ion.ElectrodeSOHSolver(parameter_values, param)
inputs = {"V_min": Vmin, "V_max": Vmax, "Q_n": Q_n, "Q_p": Q_p, "Q_Li": Q_Li}
esoh_sol = esoh_solver.solve(inputs)

for var in ["x_100", "y_100", "Q", "x_0", "y_0"]:
    print(var, ":", esoh_sol[var])


U_p = parameter_values["Positive electrode OCP [V]"]
U_n = parameter_values["Negative electrode OCP [V]"]

# Stoichiometric limits from parameter set
x_n_min = esoh_sol["x_0"]
x_n_max = esoh_sol["x_100"]
x_p_min = esoh_sol["y_100"]
x_p_max = esoh_sol["y_0"]

# Define SOC range
soc = np.linspace(0, 1, 50)

# Map SOC → electrode stoichiometries
x_n = x_n_min + soc * (x_n_max - x_n_min)
x_p = x_p_min + (1 - soc) * (x_p_max - x_p_min)  # flipped cathode

# Compute OCV
ocv = np.array([U_p(xp) - U_n(xn) for xp, xn in zip(x_p, x_n)])

# Plot
plt.figure()
plt.plot(soc * 100, ocv)
plt.xlabel("State of Charge [%]")
plt.ylabel("Open Circuit Voltage [V]")
plt.title("OCV vs SOC from Chen2020 parameter set")
plt.grid(True)
plt.show()
