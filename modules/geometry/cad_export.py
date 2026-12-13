"""Portable export of cell envelopes and the nominal pack layout."""
from datetime import datetime, timezone
import json
import math
import re

from modules.geometry.features import DIMENSIONS, MAX_PACK_CELLS


FORMATS = {"step": ("stp", "application/step"), "stl": ("stl", "model/stl"),
           "dxf": ("dxf", "image/vnd.dxf"), "pdf": ("pdf", "application/pdf"),
           "json": ("json", "application/json")}
SCALE = {"mm": 1, "in": 1 / 25.4, "m": .001}
_LABELS = {"cyl": "Cylindrical", "pris": "Prismatic", "pouch": "Pouch", "coin": "Coin"}


def nominal_dimensions(geometry, inputs):
    keys = ("diameter", "height") if geometry in ("cyl", "coin") else ("length", "width", "thickness")
    dimensions = dict(zip(keys, (inputs.get(key) for key in DIMENSIONS[geometry]), strict=True))
    if any(isinstance(value, bool) or not isinstance(value, (int, float))
           or not math.isfinite(value) or value <= 0 for value in dimensions.values()):
        raise ValueError("Enter finite positive cell dimensions.")
    return dimensions


def _solid(dimensions, offset):
    x, y = offset
    if "diameter" in dimensions:
        r = dimensions["diameter"] / 2
        outline = [(x + r * math.cos(angle * math.tau / 96),
                    y + r * math.sin(angle * math.tau / 96)) for angle in range(96)]
        height = dimensions["height"]
    else:
        l, w, height = (dimensions[key] for key in ("length", "width", "thickness"))
        outline = [(x - l / 2, y - w / 2), (x + l / 2, y - w / 2),
                   (x + l / 2, y + w / 2), (x - l / 2, y + w / 2)]
    n = len(outline)
    vertices = [(a, b, z) for z in (0, height) for a, b in outline]
    faces = [list(reversed(range(n))), list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, j + n, i + n])
    return vertices, faces


def _stl(solids):
    import numpy as np
    lines = ["solid OpenBSA"]
    for vertices, faces in solids:
        for face in faces:
            for index in range(1, len(face) - 1):
                a, b, c = (np.array(vertices[i]) for i in (face[0], face[index], face[index + 1]))
                normal = np.cross(b - a, c - a)
                normal /= np.linalg.norm(normal)
                lines.extend(("facet normal " + " ".join(f"{v:.12g}" for v in normal), "outer loop"))
                lines.extend("vertex " + " ".join(f"{v:.12g}" for v in point) for point in (a, b, c))
                lines.extend(("endloop", "endfacet"))
    return "\n".join([*lines, "endsolid OpenBSA", ""])


def _step(solids, units):
    entities = []

    def add(expression):
        entities.append(f"#{len(entities) + 1}={expression};")
        return f"#{len(entities)}"

    def real(value):
        return f"{value:.12E}"

    def refs(items):
        return "(" + ",".join(items) + ")"

    context = add("APPLICATION_CONTEXT('configuration controlled 3d designs of mechanical parts and assemblies')")
    add(f"APPLICATION_PROTOCOL_DEFINITION('international standard','config_control_design',1994,{context})")
    mechanical = add(f"MECHANICAL_CONTEXT('',{context},'mechanical')")
    product = add(f"PRODUCT('OpenBSA','Cell envelope','',({mechanical}))")
    formation = add(f"PRODUCT_DEFINITION_FORMATION_WITH_SPECIFIED_SOURCE('','',{product},.NOT_KNOWN.)")
    definition_context = add(f"DESIGN_CONTEXT('',{context},'design')")
    definition = add(f"PRODUCT_DEFINITION('design','',{formation},{definition_context})")
    shape = add(f"PRODUCT_DEFINITION_SHAPE('','',{definition})")
    length_unit = add(f"(LENGTH_UNIT() NAMED_UNIT(*) SI_UNIT({'.MILLI.' if units != 'm' else '$'},.METRE.))")
    if units == "in":
        factor = add(f"LENGTH_MEASURE_WITH_UNIT(LENGTH_MEASURE(25.4),{length_unit})")
        dimensions = add("DIMENSIONAL_EXPONENTS(1.,0.,0.,0.,0.,0.,0.)")
        length_unit = add(f"(CONVERSION_BASED_UNIT('INCH',{factor}) LENGTH_UNIT() NAMED_UNIT({dimensions}))")
    radian = add("(NAMED_UNIT(*) PLANE_ANGLE_UNIT() SI_UNIT($,.RADIAN.))")
    steradian = add("(NAMED_UNIT(*) SI_UNIT($,.STERADIAN.) SOLID_ANGLE_UNIT())")
    uncertainty = add(f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE({real(1e-6 * SCALE[units])}),"
                      f"{length_unit},'distance_accuracy_value','')")
    geometry_context = add(f"(GEOMETRIC_REPRESENTATION_CONTEXT(3) GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT(({uncertainty})) "
                           f"GLOBAL_UNIT_ASSIGNED_CONTEXT(({length_unit},{radian},{steradian})) REPRESENTATION_CONTEXT('','3D'))")
    bodies = []
    for number, (vertices, faces) in enumerate(solids, 1):
        points = [add("CARTESIAN_POINT(''," + refs(real(v) for v in point) + ")") for point in vertices]
        surfaces = []
        for face in faces:
            loop = add("POLY_LOOP(''," + refs(points[i] for i in face) + ")")
            bound = add(f"FACE_OUTER_BOUND('',{loop},.T.)")
            surfaces.append(add(f"FACE('',({bound}))"))
        shell = add("CLOSED_SHELL(''," + refs(surfaces) + ")")
        bodies.append(add(f"FACETED_BREP('Cell {number}',{shell})"))
    representation = add(f"FACETED_BREP_SHAPE_REPRESENTATION('',{refs(bodies)},{geometry_context})")
    add(f"SHAPE_DEFINITION_REPRESENTATION({shape},{representation})")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return "\n".join(["ISO-10303-21;", "HEADER;", "FILE_DESCRIPTION(('OpenBSA cell envelopes'),'2;1');",
                      f"FILE_NAME('OpenBSA','{now}',('OpenBSA'),('OpenBSA'),'OpenBSA','OpenBSA','');",
                      "FILE_SCHEMA(('CONFIG_CONTROL_DESIGN'));", "ENDSEC;", "DATA;", *entities,
                      "ENDSEC;", "END-ISO-10303-21;", ""])


def _dxf(dimensions, offsets, units, notes):
    pairs = [(0, "SECTION"), (2, "HEADER"), (9, "$ACADVER"), (1, "AC1015"),
             (9, "$INSUNITS"), (70, {"in": 1, "mm": 4, "m": 6}[units]),
             (0, "ENDSEC"), (0, "SECTION"), (2, "ENTITIES")]
    for x, y in offsets:
        if "diameter" in dimensions:
            pairs.extend(((0, "CIRCLE"), (100, "AcDbEntity"), (8, 0), (100, "AcDbCircle"),
                          (10, x), (20, y), (30, 0), (40, dimensions["diameter"] / 2)))
        else:
            vertices, _ = _solid(dimensions, (x, y))
            for first, last in zip(vertices[:4], [*vertices[1:4], vertices[0]]):
                pairs.extend(((0, "LINE"), (100, "AcDbEntity"), (8, 0), (100, "AcDbLine"),
                              (10, first[0]), (20, first[1]), (30, 0), (11, last[0]), (21, last[1]), (31, 0)))
    # DXF comments are optional metadata. Geometry remains 1:1 in the selected units.
    pairs[0:0] = [(999, line.encode("ascii", "replace").decode("ascii")) for line in notes]
    return "\n".join(str(item) for pair in [*pairs, (0, "ENDSEC"), (0, "EOF")] for item in pair) + "\n"


def _pdf(solids, notes):
    polygons = [[vertices[i][:2] for i in reversed(faces[0])] for vertices, faces in solids]
    x, y = zip(*(point for polygon in polygons for point in polygon))
    scale = min(500 / (max(x) - min(x)), 400 / (max(y) - min(y)))
    commands = ["0.9 w"]
    for polygon in polygons:
        coordinates = [(45 + (a - min(x)) * scale, 290 + (b - min(y)) * scale) for a, b in polygon]
        for i, (a, b) in enumerate(coordinates):
            commands.append(f"{a:.4f} {b:.4f} {'m' if i == 0 else 'l'}")
        commands.append("h S")
    for i, note in enumerate(notes):
        escaped = note.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        commands.append(f"BT /F1 11 Tf 45 {248 - i * 16} Td ({escaped}) Tj ET")
    body = "\n".join(commands).encode("ascii", "replace")
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
               b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
               f"<< /Length {len(body)} >>\nstream\n".encode() + body + b"\nendstream"]
    data = bytearray(b"%PDF-1.4\n")
    positions = []
    for index, obj in enumerate(objects, 1):
        positions.append(len(data))
        data.extend(f"{index} 0 obj\n".encode() + obj + b"\nendobj\n")
    start = len(data)
    data.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for position in positions:
        data.extend(f"{position:010d} 00000 n \n".encode())
    data.extend(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{start}\n%%EOF\n".encode())
    return bytes(data)


def export_geometry(geometry, inputs, fmt, units, filename, options, layout, series, parallel, materials):
    if fmt not in FORMATS or units not in SCALE or geometry not in DIMENSIONS:
        raise ValueError("Choose a supported geometry, file format and unit.")
    if layout not in ("single", "pack"):
        raise ValueError("A cooling assembly needs channel dimensions and clearances. Select cell or pack envelopes.")
    if layout == "pack" and (type(series) is not int or type(parallel) is not int
                             or min(series, parallel) < 1 or series * parallel > MAX_PACK_CELLS):
        raise ValueError(f"Enter a valid series/parallel layout of at most {MAX_PACK_CELLS} cells.")
    if layout == "single":
        series = parallel = 1
    dimensions = {key: value * SCALE[units] for key, value in nominal_dimensions(geometry, inputs).items()}
    length = dimensions.get("diameter") or dimensions["length"]
    width = dimensions.get("diameter") or dimensions["width"]
    factor = {"cyl": 1.3, "coin": 1.3, "pris": 1.2, "pouch": 1.15}[geometry]
    offsets = [(i * length * factor, j * width * factor) for i in range(series) for j in range(parallel)]
    solids = [_solid(dimensions, center) for center in offsets]
    options = set(options or ())
    spec = {"geometry_type": _LABELS[geometry], "dimensions": dimensions, "units": units,
            "pack_layout": {"series": series, "parallel": parallel, "centers": offsets}}
    notes = [f"OpenBSA - {_LABELS[geometry]} envelope ({series}S{parallel}P, {units})"]
    if "annotations" in options:
        notes.append(", ".join(f"{key} {value:.6g} {units}" for key, value in dimensions.items()))
    if "materials" in options:
        spec["materials"] = materials
        notes.append(" / ".join(str(value or "Unavailable") for value in materials.values()))
    if "thermal" in options:
        spec["thermal_properties"] = None
        notes.append("Thermal properties: unavailable")
    if "tolerances" in options:
        spec["manufacturing_tolerances"] = None
        notes.append("Manufacturing tolerances: unavailable")
    if fmt == "pdf":
        data = _pdf(solids, [*notes, "Plan view - drawing scaled to page"])
    else:
        content = {"json": lambda: json.dumps(spec, indent=2), "stl": lambda: _stl(solids),
                   "step": lambda: _step(solids, units), "dxf": lambda: _dxf(dimensions, offsets, units, notes)}[fmt]()
        data = content.encode("utf-8")
    stem = re.sub(r"[^A-Za-z0-9_.-]+", "_", filename or "").strip("._")[:80] or "battery_cell_geometry"
    extension, mime = FORMATS[fmt]
    if stem.lower().endswith("." + extension):
        stem = stem[:-(len(extension) + 1)]
    return data, f"{stem}.{extension}", mime
