"""Shared decorative layers for the electrode schematics."""
import numpy as np


def grid(fig, x0, x1, nx=10, ny=10, color="#bbbbbb", width=1.3, dash="dot", layer="above"):
    """Draw the grid as a single Plotly path."""
    segments = [f"M {x},0 L {x},1" for x in np.linspace(x0, x1, nx + 1)]
    segments.extend(f"M {x0},{y} L {x1},{y}" for y in np.linspace(0, 1, ny + 1))
    fig.add_shape(type="path", path=" ".join(segments),
                  line=dict(color=color, width=width, dash=dash), layer=layer)


def electrolyte_background(fig, layers, n_gradient=60):
    """Illustrative color ramp. Batch shapes to avoid repeated Plotly validation."""
    shapes = []
    x_grad = np.linspace(layers["neg_electrode"][0], layers["pos_electrode"][1], n_gradient)

    for i, x in enumerate(x_grad[:-1]):
        # Complex gradient: varies across electrodes and separator
        if x < layers["separator"][0]:  # Negative electrode
            # Strong depletion near current collector, higher towards separator
            gradient_pos = (x - layers["neg_electrode"][0]) / (layers["separator"][0] - layers["neg_electrode"][0])
            concentration = 0.15 + 0.75 * gradient_pos**0.7  # Non-linear for more contrast
        elif x > layers["separator"][1]:  # Positive electrode
            # Higher near separator, strong depletion towards current collector
            gradient_pos = (layers["pos_electrode"][1] - x) / (layers["pos_electrode"][1] - layers["separator"][1])
            concentration = 0.15 + 0.75 * gradient_pos**0.7  # Non-linear for more contrast
        else:  # Separator region
            concentration = 0.95  # Highest in separator

        # Smooth color mapping using RGB interpolation
        # Create a color spectrum from dark blue (low) to cyan (high)
        if concentration <= 0.2:
            # Very low concentration - dark navy/purple
            factor = concentration / 0.2
            r, g, b = int(20 + 40 * factor), int(20 + 60 * factor), int(80 + 100 * factor)
        elif concentration <= 0.4:
            # Low concentration - dark blue to blue
            factor = (concentration - 0.2) / 0.2
            r, g, b = int(60 + 40 * factor), int(80 + 70 * factor), int(180 + 60 * factor)
        elif concentration <= 0.6:
            # Medium concentration - blue to light blue
            factor = (concentration - 0.4) / 0.2
            r, g, b = int(100 + 50 * factor), int(150 + 80 * factor), int(240 + 10 * factor)
        elif concentration <= 0.8:
            # High concentration - light blue to cyan
            factor = (concentration - 0.6) / 0.2
            r, g, b = int(150 + 70 * factor), int(230 + 20 * factor), int(250 + 4 * factor)
        else:
            # Very high concentration - cyan to almost white
            factor = (concentration - 0.8) / 0.2
            r, g, b = int(220 + 30 * factor), int(250 + 4 * factor), int(254 + 0 * factor)

        alpha = 0.4 + 0.4 * concentration  # Variable transparency

        shapes.append(dict(
            type="rect",
            x0=x, x1=x_grad[i+1], y0=0, y1=1,
            fillcolor=f"rgba({r}, {g}, {b}, {alpha})",
            line=dict(width=0),
            layer="below"
        ))
    fig.layout.shapes = shapes + list(fig.layout.shapes)
