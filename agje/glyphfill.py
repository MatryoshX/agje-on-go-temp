"""Glyphfill shape (CP5): one large character (or icon shape, CP10) is the template, filled with small ones.

Fill characters are scattered randomly inside the shape (area fill).
This module knows nothing about the GUI or CLI and does not import `core` (canvas size is an argument).
"""

import numpy as np
from PIL import Image, ImageDraw

from .shapes import CUSTOM, SHAPE_NAMES, render_shape_mask, resolve_shape

FILL_SIZES = (
    "random",
    "depth",
)  # random: size between min and max; depth: large inside the stroke, small near the edge
SPAN = 0.80  # longest side of the large character (x canvas side)
EDGE = 2  # px between fill and the large character edge (also the accent outline width)
UNDERLAY = 0.10  # faint shadow of the whole character (share of the fill color) so its shape stays readable
DEFAULT_MIN = 6  # smallest fill size when min_size = 0
MAX_BIG_TRIES = 40  # attempts to pick a random large character that is thick enough
MAX_ACCENT = 0.5


def validate_glyphfill(opts):
    if opts.shape and opts.shape != CUSTOM and opts.shape not in SHAPE_NAMES:
        raise ValueError(f"Unknown shape: {opts.shape!r}. Pilihan: {', '.join(SHAPE_NAMES)}, or {CUSTOM}.")
    if opts.fill_size not in FILL_SIZES:
        raise ValueError(f"Unknown fill size: {opts.fill_size!r}. Pilihan: {', '.join(FILL_SIZES)}")
    if not 0.0 <= opts.fill_accent <= MAX_ACCENT:
        raise ValueError(f"Fill accent share must be 0 to {MAX_ACCENT:g}.")
    if opts.fill_max < 8 or opts.fill_attempts < 1:
        raise ValueError("Largest fill size must be at least 8 and attempts at least 1.")


# --------------------------------------------------------------------------
# Shape operations (pure numpy)
# --------------------------------------------------------------------------
def _erode(b):
    """3x3 erosion: a pixel stays if all neighbors are filled (outside the canvas counts as empty)."""
    h, w = b.shape
    p = np.pad(b, 1)
    out = b.copy()
    for dy in range(3):
        for dx in range(3):
            out &= p[dy : dy + h, dx : dx + w]
    return out


def _erode_n(b, n):
    for _ in range(n):
        b = _erode(b)
    return b


def _dilate(b):
    h, w = b.shape
    p = np.pad(b, 1)
    out = b.copy()
    for dy in range(3):
        for dx in range(3):
            out |= p[dy : dy + h, dx : dx + w]
    return out


def depth_map(b, limit):
    """Distance (pixels, chessboard metric) from each filled pixel to the edge, capped at `limit`."""
    d = b.astype(np.int16)
    cur = b
    for _ in range(limit):
        cur = _erode(cur)
        if not cur.any():
            break
        d += cur
    return d


# --------------------------------------------------------------------------
# Large character
# --------------------------------------------------------------------------
def render_big_mask(ch, get_font, S):
    """Boolean mask of `ch`: longest side SPAN x S, centered on the canvas. None if it has no ink."""
    c = S / 2
    size, off = 400, (0.0, 0.0)
    arr = None
    for step in range(3):
        m = Image.new("L", (S, S), 0)
        ImageDraw.Draw(m).text((c + off[0], c + off[1]), ch, font=get_font(size), fill=255, anchor="mm")
        arr = np.asarray(m) > 127
        ys, xs = np.nonzero(arr)
        if xs.size == 0:
            return None
        if step == 0:  # measure, then scale to SPAN
            size = max(20, int(round(size * SPAN * S / max(xs.max() - xs.min() + 1, ys.max() - ys.min() + 1))))
        elif step == 1:  # shift so the ink box is centered
            off = (off[0] + c - (xs.max() + xs.min() + 1) / 2, off[1] + c - (ys.max() + ys.min() + 1) / 2)
    return arr


def choose_big(opts, picker, allowed, get_font, min_sz, S):
    """Large character: the chosen one (`big_char`), or a random one from all three scripts that is thick enough."""
    if opts.big_char:
        ch = opts.big_char[0]
        if allowed is not None and ord(ch) not in allowed:
            raise ValueError(f"Large character {ch!r} is not in the selected font.")
        mask = render_big_mask(ch, get_font, S)
        if mask is None:
            raise ValueError(f"Large character {ch!r} renders nothing in this font.")
        return ch, mask
    need = max(3, min_sz // 2 + 1)
    best = None
    for _ in range(MAX_BIG_TRIES):
        ch = picker()
        mask = render_big_mask(ch, get_font, S)
        if mask is None:
            continue
        thick = _erode_n(mask, need).sum() / mask.sum()  # share of the shape thick enough to hold fill
        if best is None or thick > best[0]:
            best = (thick, ch, mask)
        if thick >= 0.08:
            break
    if best is None:
        raise ValueError("No large character can be drawn with this font.")
    return best[1], best[2]


# --------------------------------------------------------------------------
# Render
# --------------------------------------------------------------------------
def _mix(bg, fg, t):
    return tuple(int(round(b + (f - b) * t)) for b, f in zip(bg, fg, strict=True))


def render_glyphfill(opts, theme, picker, get_font, rng, prog, ext, allowed, S):
    """S x S image (RGB). `ext` (Extent) receives the reach of the large character for the safe zone."""
    c = S / 2
    min_sz = opts.min_size or DEFAULT_MIN
    max_sz = max(min_sz, opts.fill_max)
    if opts.shape:  # an icon shape replaces the large character (big_char is ignored)
        prog(0.0, "Drawing icon shape")
        big = render_shape_mask(resolve_shape(opts), S, SPAN)
    else:
        prog(0.0, "Choosing large character")
        _, big = choose_big(opts, picker, allowed, get_font, min_sz, S)

    ys, xs = np.nonzero(big)
    ext.half = max(ext.half, float(max(np.abs(xs + 0.5 - c).max(), np.abs(ys + 0.5 - c).max())))
    ext.radius = max(ext.radius, float(np.hypot(xs + 0.5 - c, ys + 0.5 - c).max()))

    region = _erode_n(big, EDGE)  # fill is only allowed here
    inside = np.flatnonzero(region.ravel())
    if inside.size == 0:
        raise ValueError("Template is too thin to fill.")
    prog(0.05, "Computing stroke depth")
    depth = depth_map(region, max_sz // 2 + 1)

    bg = tuple(theme.bg)
    fill_col = tuple(theme.sclera)
    arr = np.empty((S, S, 3), np.uint8)
    arr[:] = bg
    arr[big] = _mix(bg, fill_col, UNDERLAY)
    if opts.outline_accent:
        arr[big & ~region] = tuple(theme.accent)
    img = Image.fromarray(arr)

    occ = np.zeros((S, S), bool)

    def paste(x, y, sz, level):
        """Paste one character if all its ink is inside the shape and overlaps nothing; level 0..1 = depth."""
        ch = picker()
        box = int(sz * 1.5) + 4
        x0, y0 = x - box // 2, y - box // 2
        if x0 < 0 or y0 < 0 or x0 + box > S or y0 + box > S:
            return False
        m = Image.new("L", (box, box), 0)
        ImageDraw.Draw(m).text((box / 2, box / 2), ch, font=get_font(sz), fill=255, anchor="mm")
        a = np.asarray(m) > 100
        if not a.any():
            return False
        if (a & ~region[y0 : y0 + box, x0 : x0 + box]).any() or (a & occ[y0 : y0 + box, x0 : x0 + box]).any():
            return False
        occ[y0 : y0 + box, x0 : x0 + box] |= _dilate(a)  # one pixel gap between fill characters
        if opts.fill_size == "depth":
            bright = 0.45 + 0.55 * min(1.0, level) * rng.uniform(0.85, 1.0)
        else:
            bright = rng.uniform(0.55, 1.0)
        base = theme.accent if rng.random() < opts.fill_accent else fill_col
        img.paste(_mix(bg, base, min(1.0, bright)), (x0, y0), m)
        return True

    placed = _fill_area(opts, inside, depth, min_sz, max_sz, rng, paste, prog, occ, S)

    prog(1.0, f"Done: {placed} characters")
    return img


def _fill_area(opts, inside, depth, min_sz, max_sz, rng, paste, prog, occ, S):
    """Random points inside the character, large sizes tried first."""
    # candidates: random points inside + size; large ones first so small ones fill the gaps
    cands = []
    for i in range(opts.fill_attempts):
        y, x = divmod(int(inside[rng.randrange(inside.size)]), S)
        d = int(depth[y, x])
        if opts.fill_size == "depth":
            sz = int(d * 2 * rng.uniform(0.75, 1.05))
        else:
            sz = rng.randint(min_sz, max_sz)
        sz = max(min_sz, min(max_sz, sz))
        if d < 0.35 * sz:  # too close to the edge for this size
            continue
        cands.append((-sz, i, x, y, d))
    cands.sort()

    placed = 0
    total = max(1, len(cands))
    for n, (neg, _, x, y, d) in enumerate(cands):
        if n % 2000 == 0:
            prog(0.1 + 0.9 * n / total, f"Mengisi: {placed} characters")
        if not occ[y, x] and paste(x, y, -neg, d / (max_sz / 2)):
            placed += 1
    return placed
