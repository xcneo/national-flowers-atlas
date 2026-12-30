"""Lighten the country outlines used by the web map."""

from __future__ import annotations

import json

# Outlines without an ISO code that belong to an atlas entity.
NAME_OVERRIDES = {"Kosovo": "XKX"}
TOLERANCE = 0.04


def feature_code(props):
    return NAME_OVERRIDES.get(props.get("name"), props.get("ISO3166-1-Alpha-3"))


def simplify(points, tol):
    """Douglas-Peucker simplification."""
    if len(points) < 4:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = points[a][:2], points[b][:2]
        dx, dy = x2 - x1, y2 - y1
        norm = dx * dx + dy * dy
        worst, index = 0.0, 0
        for i in range(a + 1, b):
            x, y = points[i][:2]
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / norm)) if norm else 0.0
            d = (x - x1 - t * dx) ** 2 + (y - y1 - t * dy) ** 2
            if d > worst:
                worst, index = d, i
        if worst > tol * tol:
            keep[index] = True
            stack += [(a, index), (index, b)]
    return [p for p, k in zip(points, keep) if k]


def extent(ring):
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    return max(max(xs) - min(xs), max(ys) - min(ys))


def lighten(geo):
    features = []
    for feature in geo["features"]:
        geom = feature["geometry"]
        polygons = [geom["coordinates"]] if geom["type"] == "Polygon" else geom["coordinates"]
        largest = max(extent(p[0]) for p in polygons)
        tol = min(TOLERANCE, largest / 40)
        out = []
        for polygon in polygons:
            if extent(polygon[0]) < tol * 2:
                continue
            rings = [[[round(p[0], 3), round(p[1], 3)] for p in simplify(r, tol)] for r in polygon]
            if len(rings[0]) >= 4:
                out.append([r for r in rings if len(r) >= 4])
        if not out:
            out = [max(polygons, key=lambda p: extent(p[0]))]
        props = feature["properties"]
        features.append({"type": "Feature", "properties": {"code": feature_code(props), "name": props["name"]},
                         "geometry": {"type": "MultiPolygon", "coordinates": out}})
    return json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":"), ensure_ascii=False) + "\n"
