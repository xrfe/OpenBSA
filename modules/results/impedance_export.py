"""Export the original solver values from the displayed EIS sweep."""
import csv
import io
from math import isfinite


def export_impedance_csv(plotted_eis):
    if not isinstance(plotted_eis, dict):
        raise ValueError("Plot an EIS sweep first.")
    view = plotted_eis.get("view")
    spectra = plotted_eis.get("spectra")
    if view not in ("nyquist", "bode") or not isinstance(spectra, list) or not spectra:
        raise ValueError("Plot an EIS sweep first.")

    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(("SOC [%]", "Frequency [Hz]", "Real impedance [Ohm]", "Imaginary impedance [Ohm]"))
    row_count = 0
    for spectrum in spectra:
        soc_percent = float(spectrum["soc"]) * 100
        for point in zip(spectrum["frequency_hz"], spectrum["real_ohm"], spectrum["imag_ohm"], strict=True):
            row = (soc_percent, *map(float, point))
            if not all(map(isfinite, row)):
                raise ValueError("The plotted sweep contains invalid values. Plot it again before exporting.")
            writer.writerow((f"{soc_percent:.15g}", *row[1:]))
            row_count += 1
    if not row_count:
        raise ValueError("The plotted sweep contains no data.")
    return {"filename": f"eis_{view}.csv", "content": buffer.getvalue(), "type": "text/csv"}
