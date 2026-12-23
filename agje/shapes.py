"""Icon shapes (CP10): glyphfill templates drawn in code, not from characters or user images.

A shape = (polys, holes): polygons to unite minus hole polygons.
Points (x, y) are scale-free; render_shape_mask measures the ink box, scales the longest side
to `span` x S and centers it, like the large character. The result is deterministic.
This module knows nothing about the GUI or CLI and does not import `core`.
"""

import json
import math

import numpy as np
from PIL import Image, ImageDraw

SUPERSAMPLE = 3  # draw 3x larger then average for smooth edges
MAX_POINTS = 5000  # limit on total points in a custom shape (a bad JSON file must not stall rendering)


# --------------------------------------------------------------------------
# Geometry helpers
# --------------------------------------------------------------------------
def _circle(cx, cy, r, n=96):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _quad(p0, c, p1, n=16):
    """Points along the quadratic curve p0 -> p1 with control point c (without the start point)."""
    out = []
    for i in range(1, n + 1):
        t = i / n
        out.append(
            (
                (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t**2 * p1[0],
                (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t**2 * p1[1],
            )
        )
    return out


def _mirror(pts):
    """Mirror right to left, reversed so the outline stays connected."""
    return [(-x, y) for x, y in reversed(pts)]


# --------------------------------------------------------------------------
# Built-in shapes (y points down). All are thick enough to hold fill characters.
# --------------------------------------------------------------------------
def _heart():
    pts = []
    for i in range(120):
        t = 2 * math.pi * i / 120
        pts.append(
            (16 * math.sin(t) ** 3, -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)))
        )
    return [pts], []


def _star():
    pts = []
    for i in range(10):
        r = 1.0 if i % 2 == 0 else 0.5
        a = -math.pi / 2 + math.pi * i / 5
        pts.append((r * math.cos(a), r * math.sin(a)))
    return [pts], []


def _shield():
    right = [(0.5, -0.5), (0.5, 0.0), *_quad((0.5, 0.0), (0.5, 0.42), (0.0, 0.62))]
    top = [(0.0, -0.6)]
    return [[*top, *right, *_mirror(right)]], []


def _padlock():
    body = [(-0.42, 0.0), (0.42, 0.0), (0.42, 0.8), (-0.42, 0.8)]
    outer = [(0.32 * math.cos(math.pi * (1 + i / 24)), 0.32 * math.sin(math.pi * (1 + i / 24))) for i in range(25)]
    inner = [(0.16 * math.cos(math.pi * (2 - i / 24)), 0.16 * math.sin(math.pi * (2 - i / 24))) for i in range(25)]
    shackle = [(-0.32, 0.1), *outer, (0.32, 0.1), (0.16, 0.1), *inner, (-0.16, 0.1)]
    keyhole = [_circle(0, 0.34, 0.09, 48), [(-0.04, 0.38), (0.04, 0.38), (0.06, 0.62), (-0.06, 0.62)]]
    return [body, shackle], keyhole


def _sakura():
    pts = []
    for i in range(360):
        a = 2 * math.pi * i / 360
        phi = (a + math.pi / 2 + math.pi / 5) % (2 * math.pi / 5) - math.pi / 5  # angle of the petal center
        r = 0.62 + 0.38 * math.cos(2.5 * phi)
        r -= 0.14 * math.exp(-((phi / 0.17) ** 2))  # notch at the petal tip
        pts.append((r * math.cos(a), r * math.sin(a)))
    return [pts], []


def _crescent():
    return [_circle(0, 0, 1.0, 160)], [_circle(0.4, -0.1, 0.8, 160)]


def _house():
    roof_body = [(0, -0.6), (0.64, 0.0), (0.46, 0.0), (0.46, 0.55), (-0.46, 0.55), (-0.46, 0.0), (-0.64, 0.0)]
    door = [(-0.11, 0.22), (0.11, 0.22), (0.11, 0.56), (-0.11, 0.56)]
    return [roof_body], [door]


def _drop():
    d, r = 0.85, 0.4
    start = math.acos(r / d)
    cy = d - 0.6  # circle center; the top tip is at y = -0.6
    arc = []
    n = 90
    for i in range(n + 1):
        t = start + (2 * math.pi - 2 * start) * i / n
        arc.append((r * math.sin(t), cy - r * math.cos(t)))
    return [[(0, -0.6), *arc]], []


def _cloud():
    parts = [
        _circle(-0.45, 0.1, 0.3),
        _circle(-0.12, -0.15, 0.4),
        _circle(0.28, -0.04, 0.34),
        _circle(0.52, 0.14, 0.26),
        [(-0.45, 0.1), (0.52, 0.1), (0.52, 0.4), (-0.45, 0.4)],
    ]
    return parts, []


def _bolt():
    pts = [(0.12, -0.6), (-0.42, 0.12), (-0.06, 0.12), (-0.2, 0.6), (0.42, -0.14), (0.06, -0.14), (0.3, -0.6)]
    return [pts], []


BUILTIN = {
    "heart": _heart,
    "star": _star,
    "shield": _shield,
    "padlock": _padlock,
    "sakura": _sakura,
    "crescent": _crescent,
    "house": _house,
    "drop": _drop,
    "cloud": _cloud,
    "bolt": _bolt,
}
SHAPE_NAMES = tuple(BUILTIN)
CUSTOM = "custom"  # value of opts.shape when the shape comes from a JSON file


def builtin_shape(name):
    if name not in BUILTIN:
        raise ValueError(f"Unknown shape: {name!r}. Pilihan: {', '.join(SHAPE_NAMES)}, or {CUSTOM} (JSON file).")
    return BUILTIN[name]()


# --------------------------------------------------------------------------
# Custom shape: JSON file {"polygons": [[[x, y], ...], ...], "holes": [...]}
# --------------------------------------------------------------------------
def _clean_contours(raw, label):
    if not isinstance(raw, list):
        raise ValueError(f"Shape file: '{label}' must be a list of polygons.")
    out = []
    for poly in raw:
        if not isinstance(poly, list) or len(poly) < 3:
            raise ValueError(f"Shape file: each polygon in '{label}' needs at least 3 points.")
        pts = []
        for p in poly:
            ok = isinstance(p, list | tuple) and len(p) == 2 and all(isinstance(v, int | float) for v in p)
            if not ok or not all(math.isfinite(v) for v in p):
                raise ValueError(f"Shape file: a point must be a number pair [x, y], not {p!r}.")
            pts.append((float(p[0]), float(p[1])))
        out.append(pts)
    return out


def load_shape_file(path):
    """Read a custom shape from a JSON file. 'polygons' is required, 'holes' optional. Coordinates are scale-free."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except OSError as e:
        raise ValueError(f"Cannot read shape file: {e}") from None
    except json.JSONDecodeError as e:
        raise ValueError(f"Shape file is not valid JSON: {e}") from None
    if not isinstance(data, dict) or "polygons" not in data:
        raise ValueError("Shape file must be a JSON object with 'polygons' (and 'holes' if needed).")
    polys = _clean_contours(data["polygons"], "polygons")
    holes = _clean_contours(data.get("holes", []), "holes")
    if not polys:
        raise ValueError("Shape file: 'polygons' must not be empty.")
    if sum(len(p) for p in polys + holes) > MAX_POINTS:
        raise ValueError(f"Shape file: total points exceed {MAX_POINTS}.")
    return polys, holes


def resolve_shape(opts):
    """(polys, holes) from opts.shape: a built-in name, or 'custom' with opts.shape_file."""
    if opts.shape == CUSTOM:
        if not opts.shape_file:
            raise ValueError("Shape 'custom' needs a JSON file (--shape-file).")
        return load_shape_file(opts.shape_file)
    return builtin_shape(opts.shape)


# --------------------------------------------------------------------------
# Mask
# --------------------------------------------------------------------------
def _raster(shape, size, scale, mid):
    """Draw united polygons minus holes on a size x size canvas (L); `mid` is the center."""
    polys, holes = shape
    img = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(img)
    for contours, value in ((polys, 255), (holes, 0)):
        for c in contours:
            d.polygon([((x - mid[0]) * scale + size / 2, (y - mid[1]) * scale + size / 2) for x, y in c], fill=value)
    return img


def render_shape_mask(shape, S, span):
    """Boolean SxS mask: longest ink side = span x S, centered. United polygons minus holes.

    Size and center are measured from the remaining ink (not the polygon box), so shapes cut by holes,
    such as the crescent, stay centered.
    """
    polys, _ = shape
    pts = np.array([p for c in polys for p in c], float)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    longest = float((hi - lo).max())
    if longest <= 0:
        raise ValueError("Shape has no area.")
    k = SUPERSAMPLE
    big = S * k
    scale, mid = span * S * k / longest, (lo + hi) / 2
    # pass 1: measure the real ink box; pass 2: scale and center using that box
    ys, xs = np.nonzero(np.asarray(_raster(shape, big, scale, mid)) > 127)
    if xs.size == 0:
        raise ValueError("Shape has no area.")
    ink_lo = np.array([xs.min(), ys.min()], float)
    ink_hi = np.array([xs.max() + 1, ys.max() + 1], float)
    ink_longest = float((ink_hi - ink_lo).max())
    mid = mid + ((ink_lo + ink_hi) / 2 - big / 2) / scale
    scale = scale * span * big / ink_longest
    small = np.asarray(_raster(shape, big, scale, mid).resize((S, S), Image.BOX))
    return small > 127
