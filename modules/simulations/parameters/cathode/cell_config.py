#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sun Jul 21 09:33:10 2024

@author: rhuta
"""
import pybamm as pb
import numpy as np
import matplotlib.pyplot as plt

plt.rcParams.update({'font.size': 12})
import LCO, LFP, NCA, NMC

batt_type = "Cylindrical"
chemistry = "NMC"
cell_information = {
    "capacity": 50,
    "charge_rate": 1,
    "discharge_rate": 1,
    "ambient_temp": 25
}
dimensions = (21, 70)  # Example dimensions for a cylindrical cell

capacity       = cell_information["capacity"]
charge_rate    = cell_information["charge_rate"]
discharge_rate = cell_information["discharge_rate"]
ambient_temp   = cell_information["ambient_temp"]    
cell_geo       = "arbitrary"

if batt_type   == "Cylindrical":
    diameter, height = dimensions
    vol_active     = 0.95   # active volume of the battery
    h_cell     = (height-5)/1000
    volume     = np.pi*(diameter/2)**2*h_cell*1e-6

elif batt_type == "Pouch":
    length, width, thickness = dimensions
    vol_active = 0.99   # active volume of the battery
    volume     = length*width*thickness*1e-9
    h_cell     = width/1000

elif batt_type == "Prismatic":
    length, width, thickness = dimensions
    vol_active = 0.97   # active volume of the battery
    volume     = length*width*thickness*1e-9
    h_cell     = width/1000 

     
    
if chemistry == "LCO":
    Values     = LCO.get_parameter_values()        
    y100       = 0.5
    Vmax       = 4.2
    Vmin       = 3.0
    L_a        = 80*1e-6
    L_c        = 80*1e-6

elif chemistry == "LFP":
    Values     = LFP.get_parameter_values()
    y100       = 0.05
    Vmax       = 3.6
    Vmin       = 2.0
    L_a      = 50*1e-6
    L_c      = 80*1e-6
elif chemistry == "LMO":
    param = pb.ParameterValues("OKane2022")
    y100       = 0.1
    Vmax       = 4.2
    Vmin       = 3.0
    L_a      = 80*1e-6
    L_c      = 80*1e-6    
elif chemistry == "LVO":
    param = pb.ParameterValues("OKane2022")
    y100       = 0.1
    Vmax       = 4.0
    Vmin       = 3.5
    L_a      = 80*1e-6
    L_c      = 80*1e-6      
elif chemistry == "NCA":
    Values     = NCA.get_parameter_values()
    y100       = 0.15
    Vmax       = 4.2
    Vmin       = 2.5
    L_a      = 80*1e-6
    L_c      = 60*1e-6  
elif chemistry == "NMC":
    Values     = NMC.get_parameter_values()        
    y100       = 0.1
    Vmax       = 4.2
    Vmin       = 2.5
    L_a      = 80*1e-6
    L_c      = 80*1e-6  
param          = pb.ParameterValues(Values)
 

param["Electrode height [m]"] = h_cell

Vnor       = (Vmax + 2*Vmin)/3
rho_E      = capacity*Vnor/volume/1000  #in W.h/L

if rho_E < 500: # defining HP cells
    print("configuration is for HP cells")
    L_a_cc     = 15*1e-6
    L_c_cc     = 23*1e-6
    L_s        = 22*1e-6
    R_a        = 5*1e-6
    R_c        = 3.5*1e-6
    epsl_l_a   = 0.35
    epsl_l_s   = 0.50
    epsl_l_c   = 0.32
    add_r_a      = 0.93
    add_r_c      = 0.96
    epsl_s_a   = (1 - epsl_l_a)*add_r_a
    epsl_s_c   = (1 - epsl_l_c)*add_r_c
elif rho_E > 600 and rho_E < 1500: # defining HE cells
    print("configuration is for HE cells")
    L_a_cc   = 10*1e-6
    L_c_cc   = 17*1e-6
    L_s      = 24*1e-6
    R_a      = 10*1e-6
    R_c      = 7.5*1e-6
    epsl_l_a = 0.25
    epsl_l_s = 0.38
    epsl_l_c = 0.22
    add_r_a      = 0.96
    add_r_c      = 0.93
    epsl_s_a   = (1 - epsl_l_a)*add_r_a
    epsl_s_c = (1 - epsl_l_c)*add_r_c
elif rho_E >= 500 and rho_E <= 600:
    L_a_cc   = 13*1e-6
    L_c_cc   = 20*1e-6
    L_a      = 58*1e-6
    L_s      = 23*1e-6
    L_c      = 65*1e-6
    R_a      = 7.5*1e-6
    R_c      = 5.5*1e-6
    epsl_l_a = 0.30
    epsl_l_s = 0.45
    epsl_l_c = 0.29
    add_r_a      = 0.91
    add_r_c      = 0.95
    epsl_s_a   = (1 - epsl_l_a)*add_r_a
    epsl_s_c = (1 - epsl_l_c)*add_r_c
else:
    raise ValueError("Input cell capacity is not realistic, please readuce the cell capacity!")
    
# =============================================================================
# parame         = pb.LithiumIonParameters()
# initial_value = 0
# stoi  = pb.lithium_ion.get_initial_stoichiometries(initial_value, param, 
#                                                  param=parame, 
#                                                  known_value='cell capacity', 
#                                                  options=None)
# stois = pb.lithium_ion.get_min_max_stoichiometries(param, param=parame, 
#                                                    known_value='cell capacity', 
#                                                    options=None)
# 
# OCP = pb.lithium_ion.get_min_max_ocps(param, 
#                                          param=parame, 
#                                          known_value='cell capacity', 
#                                          options=None)
# 
# 
# print(f'x0_: {stois[0]}') 
# print(f'x100_: {stois[1]}') 
# print(f'y100_: {stois[2]}') 
# print(f'y0_: {stois[3]}')
# print(f'Un0: {OCP[0]}') 
# print(f'Un100: {OCP[1]}') 
# print(f'Up100: {OCP[2]}') 
# print(f'Up0: {OCP[3]}')   
# =============================================================================
##----------------cell balancing----------------------------------------
# Assume the cell capacity equals the cathode usable capacity
# Q_cell = Q_batt*3600, where Q_batt = capacity
# Q_cell = Q_c = L_c*(F_const*(cs_max_c*A_cell)*epsl_s_c*Ywin)
# Q_a    = NPR*Q_c
# Q_a    = L_a*(F_const*(cs_max_a*A_cell)*epsl_s_a*Xwin)  
# A_cell = vol_act/(L_a_cc + L_a + L_sep + L_c +L_c_cc)
# then we have:
# rc     = NPR*(cs_max_c*epsl_s_c*Ywin)/(cs_max_a*epsl_s_a*Xwin)
# L_a    = rc*L_c    
# L_c    = vol_c/A_cell, where vol_c = Q_cell/(F_const*cs_max_c*epsl_s_c*Ywin)
# L_a    = vol_a/A_cell, where vol_a = Q_cell/(F_const*cs_max_a*epsl_s_c*Xwin)
# A_cell = vol_act/(L_a + L_c + L_o), where L_o = L_a_cc + L_sep +L_c_cc
    
NPR            = 1.1       # ratio
x0             = 0.01      # minimum stoichoimetry of anode
Q_excess       = 0.10      # excess capacity
Li_loss        = 0.05
Xhost          = (1 + Q_excess)/(1 - x0)
Xwin           = 1/Xhost
Yhost          = (1 + Xhost*(Li_loss + x0))/(1 - y100)
Ywin           = 1/Yhost
SOC_lower      = 0
Q_cell         = capacity*3600
F_const        = pb.constants.F

#A_cell         = param.evaluate(param["Electrode width [m]"])*param["Electrode height [m]"]
cs_max_a       = param["Maximum concentration in negative electrode [mol.m-3]"] 
cs_max_c       = param["Maximum concentration in positive electrode [mol.m-3]"]
A_cell         = volume*vol_active/(L_a + L_c + L_s + L_a_cc + L_c_cc)
Q_max          = param.evaluate((A_cell*L_c*(F_const*cs_max_c*epsl_s_c*Ywin))/3600) # maximum supported capacity

A_cal_c        = Q_cell/(L_c*(F_const*cs_max_c*epsl_s_c*Ywin))
A_cal_a        = NPR*Q_cell/(L_a*(F_const*cs_max_a*epsl_s_a*Xwin))
A_mean         = (A_cal_c + A_cal_a + A_cell)/3
Q_a            = param.evaluate(L_a*(F_const*(cs_max_a*A_cal_a)*epsl_s_a)/3600)
A_cal          = A_cal_c#/A_cal_c
A_width        = A_mean/h_cell
# re-balancing anode
aa             = NPR*Q_cell/(F_const*A_mean*L_a*cs_max_a*epsl_s_a*Xwin)
w_factor_a       = 1.1
L_a_new        = L_a*(w_factor_a*aa)**0.5
epsl_s_a_new   = epsl_s_a*(aa/w_factor_a)**0.5
epsl_l_a_new   = (1 - epsl_s_a_new)*add_r_a
Q_a_new        = param.evaluate(L_a_new*(F_const*(cs_max_a*A_mean)*epsl_s_a_new)/3600)
# re-balancing cathode
cc             = Q_cell/(F_const*A_mean*L_c*cs_max_c*epsl_s_c*Ywin)
w_factor_c       = 0.95
L_c_new        = L_c*(w_factor_c*cc)**0.5
epsl_s_c_new   = epsl_s_c*(cc/w_factor_c)**0.5
epsl_l_c_new   = (1 - epsl_s_c_new)*add_r_c
Q_c_new        = param.evaluate(L_c_new*(F_const*(cs_max_c*A_mean)*epsl_s_c_new)/3600)
Q_max          = param.evaluate((A_mean*L_c*(F_const*cs_max_c*epsl_s_c_new*Ywin))/3600) # maximum supported capacity

print(f"L_a_New: {L_a_new}")
print(f"L_c_New: {L_c_new}")
print(f"epsl_l_a_new: {epsl_l_a_new}")
print(f"epsl_l_c_new: {epsl_l_c_new}")
#Vmax           = param["Upper voltage cut-off [V]"]
#Vmin           = param["Lower voltage cut-off [V]"]
# =============================================================================
# epsl_s_a       = param["Negative electrode active material volume fraction"] 
# epsl_s_c       = param["Positive electrode active material volume fraction"]
# epsl_l_a       = param["Negative electrode porosity"] 
# epsl_l_s       = param["Separator porosity"]
# epsl_l_c       = param["Positive electrode porosity"]
# c_e_init       = param["Initial concentration in electrolyte [mol.m-3]"]
# L_a_cc         = param["Negative current collector thickness [m]"]
# L_c_cc         = param["Positive current collector thickness [m]"]
# L_sep          = param["Separator thickness [m]"]
# L_a_ini        = param["Negative electrode thickness [m]"]        
# L_c_ini        = param["Positive electrode thickness [m]"]
# cs_a_init      = cs_max_a*(x0+SOC_lower*Xwin)
# cs_c_init      = cs_max_c*(y100+(1-SOC_lower)*(Ywin))
# vol_act        = volume*vol_active*1.2
# ## slove these algebraic equations to get the corresponding values
# rc             = NPR*(cs_max_c*epsl_s_c*Ywin)/(cs_max_a*epsl_s_a*Xwin)
# vol_c          = Q_cell/(F_const*cs_max_c*epsl_s_c*Ywin)
# vol_a          = NPR*Q_cell/(F_const*cs_max_a*epsl_s_a*Xwin)
# vol_cal        = vol_a + vol_c
# L_o            = L_a_cc + L_sep +L_c_cc    
# #L_c    = vol_c/A_cell
# #L_a    = vol_a/A_cell
# #A_cell = vol_act/(L_a + L_c + L_o)
# #solved values    
# L_a            = vol_a*L_o/(vol_act - vol_cal)
# L_c            = vol_c*L_o/(vol_act - vol_cal)
# A_cell_cal         = (vol_act - vol_cal)/L_o
# A_width        = A_cell/h_cell
# A_width_cal        = A_cell_cal/h_cell
# =============================================================================
cs_a_init      = cs_max_a*(x0+SOC_lower*Xwin)
cs_c_init      = cs_max_c*(y100+(1-SOC_lower)*(Ywin))
if capacity < Q_max:
    param.update({
                    "Nominal cell capacity [A.h]": capacity,
                    "Current function [A]":        capacity,
                    "Negative electrode thickness [m]": L_a_new,
                    "Positive electrode thickness [m]": L_c_new,
                    "Separator thickness [m]":          L_s,
                    "Negative current collector thickness [m]": L_a_cc,
                    "Positive current collector thickness [m]": L_c_cc,
                    "Electrode height [m]": h_cell,
                    "Electrode width [m]": A_width,
                    "Negative electrode porosity": epsl_l_a_new,
                    "Positive electrode porosity": epsl_l_c_new,
                    "Negative electrode active material volume fraction": epsl_s_a_new,
                    "Positive electrode active material volume fraction": epsl_s_c_new,
                    "Negative particle radius [m]": R_a,
                    "Positive particle radius [m]": R_c,
                    "Separator porosity": epsl_l_s, 
                    "Initial concentration in negative electrode [mol.m-3]": cs_a_init,
                    "Initial concentration in positive electrode [mol.m-3]": cs_c_init,
        }   
        )

    
else:
    raise ValueError(f"Input cell capacity exceeds the maximum supported value: {Q_max} A.h")

# =============================================================================
# x0, x100, y100, y0 = pb.lithium_ion.get_min_max_stoichiometries(param, param=parame, 
#                                                    #known_value='cell capacity', 
#                                                    options=None)
#        
# parame         = pb.LithiumIonParameters()
# Q_n = param.evaluate(parame.n.Q_init) #param.evaluate(NPR*L_a*(F_const*(cs_max_a*A_cell)*epsl_s_a)/Xwin/3600) #
# Q_n1 = param.evaluate(L_a_new*(F_const*(cs_max_a*A_mean)*epsl_s_a_new)/3600)   # definition in pybamm
# Q_p = param.evaluate(parame.p.Q_init)    #param.evaluate(L_c*(F_const*(cs_max_c*A_cell)*epsl_s_c)/3600)
# Q_p1 = param.evaluate(L_c_new*(F_const*(cs_max_c*A_mean)*epsl_s_c_new)/3600)#param.evaluate(parame.p.Q_init)
# Q_Li = param.evaluate(parame.Q_Li_particles_init)
# Q = param.evaluate(parame.Q / parame.n_electrodes_parallel)
# 
# print(f'Q_n: {Q_n}')
# print(f'Q_n1: {Q_n1}')
# print(f'Q_p: {Q_p}')
# print(f'Q_p1: {Q_p1}')
# print(f'Q: {Q}')
# print(f'Q_Li: {Q_Li}')
# 
# U_n = parame.n.prim.U
# U_p = parame.p.prim.U
# T_ref = parame.T_ref
# print(f'U_n: {U_n}')
# print(f'U_p: {U_p}')
# 
# esoh_solver = pb.lithium_ion.ElectrodeSOHSolver(
#     param, parame, known_value="cell capacity"
# )
# inputs = {"V_max": Vmax, "V_min": Vmin, "Q": Q, "Q_n": Q_n, "Q_p": Q_p}
# esoh_sol = esoh_solver.solve(inputs)
# for var in ["Q_Li", "x_0", "x_100", "y_0", "y_100"]:#,  
#     print(var, ":", esoh_sol[var])                           
# 
# initial_value = 0
# stoi  = pb.lithium_ion.get_initial_stoichiometries(initial_value, param, 
#                                                  param=parame, 
#                                                  known_value='cell capacity', 
#                                                  options=None)
# stois = pb.lithium_ion.get_min_max_stoichiometries(param, param=parame, 
#                                                    known_value='cell capacity', 
#                                                    options=None)
# 
# OCP = pb.lithium_ion.get_min_max_ocps(param, 
#                                          param=parame, 
#                                          known_value='cell capacity', 
#                                          options=None)
# 
# 
# print(f'x0_: {stois[0]}') 
# print(f'x100_: {stois[1]}') 
# print(f'y100_: {stois[2]}') 
# print(f'y0_: {stois[3]}')
# print(f'Un0: {OCP[0]}') 
# print(f'Un100: {OCP[1]}') 
# print(f'Up100: {OCP[2]}') 
# print(f'Up0: {OCP[3]}')                        
# =============================================================================
