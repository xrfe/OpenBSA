import numpy as np
from scipy.optimize import least_squares
import matplotlib.pyplot as plt

# Define the function to fit
def func(sto, params):
    a, b, c, d, e, f, g, h, i, j, k, l, m, n, o, p, q, r, s = params
    return (
        a
        + b * np.tanh(c - d * sto)
        + e * np.tanh(f - g * sto)
        + h * np.tanh(i - j * sto)
        + k * np.tanh(l - m * sto)
        + n * np.tanh((-(sto) + o) / p)
        - q * np.tanh((sto - r) / s)
    )

# Define the residual function
def residuals(params, sto, y):
    return func(sto, params) - y

# Load the data

# Read data from file
def read_data(filename):
    data = np.loadtxt(filename)
    return data[:, 0], data[:, 1]

# Load the data
filename = "LNMO_OCP.txt"  # Make sure this file is in the same directory as your script
#sto, y = read_data(filename)
try:
    sto, y = read_data(filename)
except FileNotFoundError:
    print(f"Error: File '{filename}' not found. Please make sure the file is in the correct location.")
    #exit()
except Exception as e:
    print(f"Error reading file: {e}")
    #exit()
    
# =============================================================================
# data = np.array([
#     [0.1750, 4.2763], [0.1950, 4.1898], [0.2150, 4.1507], [0.2350, 4.1330],
#     [0.2550, 4.1248], [0.2750, 4.1209], [0.2950, 4.1190], [0.3150, 4.1179],
#     [0.3350, 4.1171], [0.3550, 4.1165], [0.3750, 4.1160], [0.3950, 4.1153],
#     [0.4150, 4.1145], [0.4350, 4.1135], [0.4550, 4.1121], [0.4750, 4.1099],
#     [0.4950, 4.1066], [0.5150, 4.1014], [0.5350, 4.0934], [0.5550, 4.0820],
#     [0.5750, 4.0670], [0.5950, 4.0500], [0.6150, 4.0333], [0.6350, 4.0192],
#     [0.6550, 4.0087], [0.6750, 4.0012], [0.6950, 3.9960], [0.7150, 3.9923],
#     [0.7350, 3.9893], [0.7550, 3.9867], [0.7750, 3.9841], [0.7950, 3.9813],
#     [0.8150, 3.9783], [0.8350, 3.9747], [0.8550, 3.9705], [0.8750, 3.9652],
#     [0.8950, 3.9585], [0.9150, 3.9493], [0.9350, 3.9361], [0.9550, 3.9144],
#     [0.9750, 3.8690], [0.9950, 3.5944]
# ])
# 
# sto = data[:, 0]
# y = data[:, 1]
# =============================================================================

# Initial guess for parameters
initial_guess = [4.1, 0.08, 30.834, 54.4806, 2.16, 52.294, 50.294, -0.14, 11.0923, 19.8543, 0.21, 1.4684, 5.4888, 0.2531, 0.56478, 0.1316, 0.02167, 0.525, 0.006]

# Perform the optimization
result = least_squares(residuals, initial_guess, args=(sto, y), method='trf')

# Print the optimized parameters
print("Optimized parameters:")
print(result.x)

# Calculate the fitted y values
y_fit = func(sto, result.x)

# Calculate R-squared
ss_res = np.sum((y - y_fit) ** 2)
ss_tot = np.sum((y - np.mean(y)) ** 2)
r_squared = 1 - (ss_res / ss_tot)

print(f"R-squared: {r_squared}")

# Plotting
plt.figure(figsize=(10, 6))
plt.scatter(sto, y, color='blue', label='Data')
plt.plot(sto, y_fit, color='red', label='Fitted Curve')
plt.xlabel('sto')
plt.ylabel('y')
plt.title('Data and Fitted Curve')
plt.legend()
plt.grid(True)
plt.show()

# Generate more points for a smoother curve
sto_smooth = np.linspace(min(sto), max(sto), 1000)
y_smooth = func(sto_smooth, result.x)

# Plotting with smoother curve
plt.figure(figsize=(10, 6))
plt.scatter(sto, y, color='blue', label='Data')
plt.plot(sto_smooth, y_smooth, color='red', label='Fitted Curve')
plt.xlabel('sto')
plt.ylabel('y')
plt.title('Data and Fitted Curve (Smooth)')
plt.legend()
plt.grid(True)
plt.show()