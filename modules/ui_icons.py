"""Local, font-independent line artwork for navigation and schematic cards."""
from urllib.parse import quote

from dash import html


_BLUE = "#2563eb"
_PURPLE = "#7c3aed"
_GREEN = "#059669"
_RED = "#dc2626"
_PATHS = {
    "performance": (_GREEN, "M3 18A10 10 0 1 1 21 18H3Z M12 15L17 9 M6 11L7 12 M12 6V8"),
    "voltage": (_GREEN, "M14 2 4 14H11L10 22 20 10H13Z"),
    "capacity": (_GREEN, "M2 6H20V18H2Z M22 10V14 M6 10V14 M10 10V14 M14 10V14"),
    "thermal": (_GREEN, "M9 14V5A3 3 0 0 1 15 5V14A5 5 0 1 1 9 14Z M12 10V18 M18 6H21 M18 10H20"),
    "nyquist": (_BLUE, "M2 3V20H22 M5 20A6 6 0 0 1 17 20L22 7"),
    "bode": (_BLUE, "M2 2V21H22 M5 5H12L21 10 M5 12Q12 12 13 15T21 18"),
    "geometry": (_BLUE, "M12 2 22 7.5V17L12 22 2 17V7.5Z M2 7.5 12 13 22 7.5 M12 13V22 M7 5 17 10"),
    "model": (_PURPLE, "M2 12H5V6H9L10 4 12 8 14 4 15 6H19V18H14 M10 18H5V12 M10 15V21 M14 15V21 M19 12H22"),
    "parameters": (_RED, "M3 5H6 M10 5H21 M3 12H14 M18 12H21 M3 19H8 M12 19H21 M6 3H10V7H6Z M14 10H18V14H14Z M8 17H12V21H8Z"),
    "protocol": (_GREEN, "M2 12H5V4H10V12H14V20H19V12H22"),
    "results": (_BLUE, "M3 3V21H22 M6 15 11 9 15 12 21 4 M16 4H21V9"),
    "log": ("#64748b", "M8 5H4V22H20V5H16 M8 3H16V7H8Z M8 12H16 M8 16H14"),
    "expert": (_PURPLE, "M13 4H5Q2 4 2 7V15Q2 18 5 18H6V22L11 18H17Q20 18 20 15V13 M16 2Q16 7 11 8Q16 9 16 14Q17 9 22 8Q17 7 16 2Z M6 13H10"),
    "anode": ("#334155", "M4 5H20V21H4Z M9 5V2H15V5 M8 13H16"),
    "cathode": (_RED, "M4 5H20V21H4Z M9 5V2H15V5 M8 13H16 M12 9V17"),
    "separator": ("#64748b", "M5 2H19V22H5Z M9 7H10 M14 7H15 M9 12H10 M14 12H15 M9 17H10 M14 17H15"),
    "electrolyte": ("#0284c7", "M12 2Q4 11 4 14A8 8 0 1 0 20 14Q20 11 12 2Z M8 14Q8 17 11 18"),
    "collectors": ("#d97706", "M3 6H9V22H3Z M6 6V2 M15 6H21V22H15Z M18 6V2"),
    "degradation": (_RED, "M10 5H3V20H9L14 12H10L15 5H20V10H22V15H20V20H14"),
    "cylindrical": (_BLUE, "M6 6A6 2 0 1 0 18 6A6 2 0 1 0 6 6V20A6 2 0 0 0 18 20V6 M10 4V2H14V4"),
    "prismatic": (_BLUE, "M3 7H17V22H3Z M17 7 21 4V19L17 22 M3 7 7 4H21 M8 4V2 M17 4V2"),
    "pouch": (_BLUE, "M4 6H20V22H4Z M8 6V2 M16 6V2 M7 9H17V19H7Z"),
    "coin": (_BLUE, "M2 10A10 5 0 1 0 22 10A10 5 0 1 0 2 10V15A10 5 0 0 0 22 15V10 M9 10H15 M12 8V12"),
    "dfn": (_PURPLE, "M2 3H22V21H2Z M10 3V21 M14 3V21 M6 8h.1 M6 12h.1 M6 16h.1 M18 8h.1 M18 12h.1 M18 16h.1"),
    "spm": (_PURPLE, "M2 12a4 4 0 1 0 8 0a4 4 0 1 0 -8 0 M14 12a4 4 0 1 0 8 0a4 4 0 1 0 -8 0"),
    "spme": (_PURPLE, "M2 12a4 4 0 1 0 8 0a4 4 0 1 0 -8 0 M14 12a4 4 0 1 0 8 0a4 4 0 1 0 -8 0 M3 5H21L18 2 M21 19H3L6 22"),
    "cccv": (_GREEN, "M2 4H22 M2 19H11C12 10 14 6 22 6"),
    "pulse": (_GREEN, "M2 18H4V6H9V18H15V6H20V18H22"),
    "gitt": (_GREEN, "M2 18H4V6H6V18H15V6H17V18H22"),
    "custom": (_GREEN, "M2 16 6 7 11 15H16L22 4 M2 21H22"),
}


def icon(key):
    """Decorative only. The adjacent text supplies the accessible name."""
    color, path = _PATHS[key]
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
           f'<path stroke="{color}" stroke-width="1.8" stroke-linecap="round" '
           f'stroke-linejoin="round" fill="{color}" fill-opacity=".09" d="{path}"/></svg>')
    return html.Img(src="data:image/svg+xml," + quote(svg), alt="", **{"aria-hidden": "true"},
                    style={"width": "1.18em", "height": "1.18em", "flexShrink": 0,
                           "verticalAlign": "-.18em", "pointerEvents": "none"})


def icon_title(key, label):
    return [icon(key), html.Span(label, style={"marginLeft": ".4em"})]
