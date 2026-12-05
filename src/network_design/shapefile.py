"""Minimal reader for polygon shapefiles (ESRI shapefile technical description, 1998).

Only what the maps need: the rings of polygon records (shape type 5), as coordinate lists.
"""

import struct

_POLYGON = 5


def read_polygon_rings(path):
    """Rings of all polygon records of a ``.shp`` file, as lists of ``(x, y)`` tuples."""
    content = open(path, "rb").read()
    (file_code,) = struct.unpack(">i", content[0:4])
    if file_code != 9994:
        raise ValueError(f"{path} is not a shapefile")
    rings = []
    offset = 100
    while offset < len(content):
        _, length_words = struct.unpack(">ii", content[offset : offset + 8])
        record = content[offset + 8 : offset + 8 + 2 * length_words]
        offset += 8 + 2 * length_words
        (shape_type,) = struct.unpack("<i", record[0:4])
        if shape_type == 0:  # null shape
            continue
        if shape_type != _POLYGON:
            raise ValueError(f"unsupported shape type {shape_type}")
        n_parts, n_points = struct.unpack("<ii", record[36:44])
        parts = list(struct.unpack(f"<{n_parts}i", record[44 : 44 + 4 * n_parts]))
        start = 44 + 4 * n_parts
        coords = struct.unpack(f"<{2 * n_points}d", record[start : start + 16 * n_points])
        points = list(zip(coords[0::2], coords[1::2], strict=True))
        for a, b in zip(parts, [*parts[1:], n_points], strict=True):
            rings.append(points[a:b])
    return rings
