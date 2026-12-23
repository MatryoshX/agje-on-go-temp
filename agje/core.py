"""Nirmana render engine: eye and glyphfill modes. Used by the CLI and GUI."""

import math
import random
from dataclasses import dataclass, field, fields

import numpy as np
from PIL import Image, ImageDraw

from . import fonts as fontlib
from .charsets import HIRAGANA, KANJI_SETS, KATAKANA
from .export import validate_size
from .glyphfill import render_glyphfill, validate_glyphfill
from .themes import DEFAULT_THEME, Theme, get_theme

S = 1024
CX = CY = S / 2

# Safe zone (CP4). Margin is a percent of the canvas side, measured from each edge.
SAFE_ZONES = ("off", "square", "circle")
SAFE_DEFAULT_MARGIN = {"square": 8.0, "circle": 6.0}  # default per shape (percent)
SAFE_MAX_MARGIN = 30.0
FIT_PAD = 3.0  # spare px: reach of the LANCZOS kernel when shrinking
BG_FIELD_RADIUS = 500  # limit for eye background characters when the safe zone is on (= outer ring edge)


# Preset fields removed in 0.7.0 with their old defaults (for the load warning)
REMOVED_FIELDS = {
    "transparent": False,
    "fill_mode": "area",
    "stroke_layout": "single",
    "stroke_orient": "rotate",
    "skeleton": "a",
}


def dropped_fields(d):
    """Names of removed preset fields whose value differs from the old default (so losing them may change
    the result). Default values are not reported: old presets always contain them.
    """
    return [k for k, default in REMOVED_FIELDS.items() if k in d and d[k] != default]


class Cancelled(Exception):
    """Raised when rendering is cancelled through the cancel object."""


@dataclass
class Options:
    mode: str = "eye"  # "eye" | "glyphfill"
    seed: int = 1
    # font
    font_path: str = ""  # empty = automatic
    font_index: int = 0
    # characters
    kanji_set: str = "joyo+jinmei"
    use_hiragana: bool = True
    use_katakana: bool = True
    use_kanji: bool = True
    weights: tuple = (1.0, 1.0, 1.0)  # relative odds of hiragana, katakana, kanji
    extra_chars: str = ""
    # color
    theme: Theme = field(default_factory=lambda: get_theme(DEFAULT_THEME))
    # general
    circle: bool = False
    export_size: int = 1024  # PNG side when saved; render() is always 1024, size is applied by export.save_png
    min_size: int = 0  # 0 = mode default (eye 7, glyph fill 6)
    # safe zone: content is shrunk if needed to stay inside
    safe_zone: str = "off"  # "off" | "square" | "circle"
    safe_margin: float | None = None  # percent of side; None = shape default (8 square, 6 circle)
    # eye
    ornaments: str = "full"  # none | rings | full
    density: int = 400000
    orb_count: int = 22
    bg_chars: bool = False
    # glyphfill (CP5): a large character as template, strokes filled with small ones
    big_char: str = ""  # empty = random from all three scripts
    fill_size: str = "random"  # "random" | "depth"
    fill_max: int = 34  # largest fill size (px); the smallest uses min_size
    fill_attempts: int = 40000  # number of placement attempts; more is denser and slower
    fill_accent: float = 0.0  # share of accent-colored fill (0 to 0.5)
    outline_accent: bool = False  # accent-colored outline on the large character
    # icon shape (CP10): when set, replaces the large character as template
    shape: str = ""  # empty = large character; built-in shape name (agje/shapes.py); "custom" = JSON file
    shape_file: str = ""  # JSON file path for shape == "custom"

    def copy(self):
        return Options.from_dict(self.to_dict())

    def to_dict(self):
        d = {}
        for f in fields(self):
            v = getattr(self, f.name)
            if f.name == "theme":
                v = v.to_dict()
            elif f.name == "weights":
                v = list(v)
            d[f.name] = v
        return d

    @classmethod
    def from_dict(cls, d):
        """Build Options from a preset dict. Unknown fields are ignored; presets that can no longer be rendered
        (glyphfill follow-strokes mode, removed in 0.7.0; vortex design, removed in 0.8.0) are rejected
        with a clear message.
        """
        if d.get("fill_mode") == "stroke":
            raise ValueError(
                "This preset uses the glyphfill 'follow strokes' mode, removed in version 0.7.0. "
                "Create a new preset with area fill."
            )
        if d.get("mode") == "vortex":
            raise ValueError(
                "This preset uses the vortex design, removed in version 0.8.0. "
                "Create a new preset with the eye or glyphfill design."
            )
        o = cls()
        names = {f.name for f in fields(cls)}
        for k, v in d.items():
            if k not in names:
                continue
            if k == "theme":
                v = Theme.from_dict(v)
            elif k == "weights":
                v = tuple(float(x) for x in v)
            setattr(o, k, v)
        return o


# --------------------------------------------------------------------------
# Safe zone
# --------------------------------------------------------------------------
def safe_margin_percent(opts):
    """Safe zone margin in percent; None in the options means the shape default."""
    if opts.safe_margin is not None:
        return float(opts.safe_margin)
    return SAFE_DEFAULT_MARGIN.get(opts.safe_zone, SAFE_DEFAULT_MARGIN["square"])


def validate_safe_zone(opts):
    if opts.safe_zone not in SAFE_ZONES:
        raise ValueError(f"Unknown safe zone: {opts.safe_zone!r}. Pilihan: {', '.join(SAFE_ZONES)}")
    if opts.safe_zone != "off" and not 0 <= safe_margin_percent(opts) <= SAFE_MAX_MARGIN:
        raise ValueError(f"Safe zone margin must be 0 to {SAFE_MAX_MARGIN:g} percent.")


def safe_zone_px(opts):
    """Distance (px) from the canvas center to the safe zone edge, or None when the zone is off.

    Square: half the zone side. Circle: zone radius. Both are S * (0.5 - margin).
    """
    if opts.safe_zone == "off":
        return None
    return S * (0.5 - safe_margin_percent(opts) / 100.0)


class Extent:
    """Records how far characters reach from the canvas center (to compute the safe zone scale)."""

    def __init__(self):
        self.half = 0.0  # farthest distance on the x or y axis (square zone)
        self.radius = 0.0  # farthest distance from the center (circle zone)

    def add_box(self, x, y, half):
        """Axis-aligned box centered at (x, y) with half side `half`."""
        dx, dy = abs(x - CX) + half, abs(y - CY) + half
        self.half = max(self.half, dx, dy)
        self.radius = max(self.radius, math.hypot(dx, dy))

    def add_disc(self, x, y, rad):
        """Circle centered at (x, y) with radius `rad` (characters that may rotate)."""
        d = math.hypot(x - CX, y - CY) + rad
        self.radius = max(self.radius, d)
        self.half = max(self.half, abs(x - CX) + rad, abs(y - CY) + rad)


def fit_to_zone(img, opts, ext):
    """Shrink the image around the canvas center if content passes the safe zone. Never enlarges."""
    zone = safe_zone_px(opts)
    reach = ext.half if opts.safe_zone == "square" else ext.radius
    if zone is None or reach <= 0:
        return img
    scale = min(1.0, (zone - FIT_PAD) / reach)
    n = int(S * scale)
    if scale >= 1.0 or n < 1:
        return img
    off = (S - n) // 2
    # RGBA: transparent canvas (Pillow resizes RGBA premultiplied, so edges get no fringe)
    out = (
        Image.new("RGBA", (S, S), (0, 0, 0, 0))
        if img.mode == "RGBA"
        else Image.new("RGB", (S, S), tuple(opts.theme.bg))
    )
    out.paste(img.resize((n, n), Image.LANCZOS), (off, off))
    return out


# --------------------------------------------------------------------------
# Character selection
# --------------------------------------------------------------------------
class GlyphPicker:
    def __init__(self, rng, groups, weights):
        self.rng, self.groups, self.weights = rng, groups, weights

    def __call__(self):
        g = self.rng.choices(self.groups, self.weights)[0]
        return self.rng.choice(g)


def build_picker(opts, rng, allowed):
    """allowed: set of code points in the font (None = no filter)."""

    def filt(chars):
        chars = list(dict.fromkeys(c for c in chars if not c.isspace()))
        if allowed is not None:
            chars = [c for c in chars if ord(c) in allowed]
        return chars

    groups, weights = [], []
    for use, chars, w in (
        (opts.use_hiragana, HIRAGANA, opts.weights[0]),
        (opts.use_katakana, KATAKANA, opts.weights[1]),
        (opts.use_kanji, KANJI_SETS[opts.kanji_set], opts.weights[2]),
    ):
        if use and w > 0:
            g = filt(chars)
            if g:
                groups.append(g)
                weights.append(w)
    extra = filt(opts.extra_chars)
    if extra:
        groups.append(extra)
        weights.append(sum(weights) / len(weights) if weights else 1.0)
    if not groups:
        raise ValueError("No usable characters. Check the character options and font coverage.")
    return GlyphPicker(rng, groups, weights)


class FontCache:
    def __init__(self, path, index):
        self.path, self.index, self._c = path, index, {}

    def __call__(self, size):
        if size not in self._c:
            self._c[size] = fontlib.load_pil_font(self.path, self.index, size)
        return self._c[size]


class _Progress:
    def __init__(self, cb, cancel):
        self.cb, self.cancel = cb, cancel

    def check(self):
        if self.cancel is not None and self.cancel.is_set():
            raise Cancelled()

    def __call__(self, frac, msg=""):
        self.check()
        if self.cb:
            self.cb(max(0.0, min(1.0, frac)), msg)


# --------------------------------------------------------------------------
# MODE EYE
# --------------------------------------------------------------------------
(BG, SCLERA, IRIS, PUPIL, HILITE, OUTLINE, RING, RAY, ORB) = range(9)


def place_orbs(rng, eye_f, n, ring_r_in):
    """Small circles outside the eye that do not overlap."""
    orbs, tries = [], 0
    while len(orbs) < n and tries < 8000:
        tries += 1
        rad = rng.choice([22, 28, 34, 42, 52, 62])
        ang = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(150, ring_r_in - rad - 6)
        x, y = CX + dist * math.cos(ang), CY + 10 + dist * math.sin(ang)
        if x - rad < 6 or y - rad < 6 or x + rad > S - 6 or y + rad > S - 6:
            continue
        ok = True
        for a in np.linspace(0, 2 * math.pi, 12, endpoint=False):
            px, py = int(x + (rad + 14) * math.cos(a)), int(y + (rad + 14) * math.sin(a))
            if 0 <= px < S and 0 <= py < S and eye_f[py, px] < 1.45:
                ok = False
                break
        if not ok or eye_f[int(y), int(x)] < 1.45:
            continue
        if any(math.hypot(x - ox, y - oy) < rad + orad + 12 for ox, oy, orad in orbs):
            continue
        orbs.append((x, y, rad))
    return orbs


def build_eye_maps(opts, theme, rng):
    accent = np.array(theme.accent, np.float32)
    W, H_UP, H_LOW = 400.0, 235.0, 195.0
    IRIS_R, PUPIL_R = 215.0, 88.0
    cx, cy = CX, CY + 10

    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    r = np.hypot(dx, dy)
    rc = np.hypot(xx - CX, yy - CY)

    prof = np.clip(1 - (np.abs(dx) / W) ** 1.7, 0, None)
    edge = np.where(dy < 0, H_UP, H_LOW) * prof
    f = np.abs(dy) / np.maximum(edge, 1e-3)
    f[np.abs(dx) >= W] = 9.0

    inside = f < 1.0
    label = np.zeros((S, S), np.uint8)
    label[inside] = SCLERA
    label[(f >= 1.0) & (f < 1.13)] = OUTLINE
    label[inside & (r < IRIS_R)] = IRIS
    label[inside & (r < PUPIL_R)] = PUPIL
    hx, hy = cx - 72, cy - 82
    label[np.hypot(xx - hx, yy - hy) < 32] = HILITE

    size = np.full((S, S), 22.0, np.float32)
    col = np.zeros((S, S, 3), np.float32)
    col[:] = theme.bg_chars

    size[label == SCLERA] = (13 + 8 * np.clip(np.abs(dx) / W, 0, 1))[label == SCLERA]
    t = np.clip((r - PUPIL_R) / (IRIS_R - PUPIL_R), 0, 1)
    size[label == IRIS] = (24 - 13 * t)[label == IRIS]
    size[label == PUPIL] = 26
    size[label == HILITE] = 12
    size[label == OUTLINE] = 10

    shade = 1 - 0.45 * np.clip(f, 0, 1) ** 3
    shade *= 0.72 + 0.28 * np.clip((r - IRIS_R) / 70, 0, 1)
    shade *= 0.88 + 0.12 * np.clip((dy + 240) / 240, 0, 1)
    col[label == SCLERA] = (shade[:, :, None] * np.array(theme.sclera, np.float32))[label == SCLERA]

    outer, inner = np.array(theme.iris_outer, np.float32), np.array(theme.iris_inner, np.float32)
    ang = np.arctan2(dy, dx)
    fiber = 0.86 + 0.14 * np.sin(ang * 30)
    mix = inner * (1 - t)[:, :, None] + outer * t[:, :, None]
    limbal = 1 - 0.55 * np.clip((t - 0.82) / 0.18, 0, 1)
    lid = 0.75 + 0.25 * np.clip((dy + 235) / 170, 0, 1)
    col[label == IRIS] = (mix * (fiber * limbal * lid)[:, :, None] * 1.15)[label == IRIS]
    col[label == PUPIL] = theme.pupil
    col[label == HILITE] = theme.highlight
    col[label == OUTLINE] = theme.outline

    if opts.ornaments != "none":
        ring_in, ring_out = 478, 500
        band = (rc >= ring_in) & (rc < ring_out)
        label[band] = RING
        size[band] = 11
        col[band] = theme.ring
        band2 = (rc >= 452) & (rc < 466) & (f > 1.3)
        label[band2] = RING
        size[band2] = 8
        col[band2] = accent

        orbs = place_orbs(rng, f, opts.orb_count, ring_in - 4) if opts.orb_count > 0 else []
        for i, (ox, oy, orad) in enumerate(orbs):
            d2 = np.hypot(xx - ox, yy - oy)
            m = (d2 < orad) & (label == BG)
            label[m] = ORB
            tt = np.clip(d2 / orad, 0, 1)
            size[m] = (8 + 6 * tt)[m]
            base = accent if i % 2 == 0 else np.array(theme.orb_alt, np.float32)
            col[m] = base[None, :] * (0.6 + 0.4 * (1 - tt[m]))[:, None]

        if opts.ornaments == "full":
            n_rays = 24
            step = 2 * math.pi / n_rays
            a = np.arctan2(yy - CY, xx - CX)
            d = ((a + step / 2) % step) - step / 2
            perp = rc * np.abs(np.sin(d))
            ray = (perp < 7.5) & (rc > 300) & (rc < 448) & (f > 1.45) & (label == BG)
            label[ray] = RAY
            size[ray] = 8
            col[ray] = theme.ray
    return label, size, col


def render_eye(opts, theme, picker, get_font, rng, prog, ext):
    prog(0.0, "Building eye maps")
    label, size_map, col_map = build_eye_maps(opts, theme, rng)
    img = Image.new("RGB", (S, S), tuple(theme.bg))
    draw = ImageDraw.Draw(img)
    occ = np.zeros((S, S), bool)
    min_size = opts.min_size or 7
    safe = opts.safe_zone != "off"
    placed = 0
    passes = [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.42]
    total = len(passes) * opts.density
    done = 0
    for fac in passes:
        for n in range(opts.density):
            if n % 8000 == 0:
                prog((done + n) / total, f"Placing characters ({placed})")
            x, y = rng.randrange(4, S - 4), rng.randrange(4, S - 4)
            lab = label[y, x]
            if lab == BG and (not opts.bg_chars or (safe and math.hypot(x - CX, y - CY) > BG_FIELD_RADIUS)):
                continue
            sz = int(round(size_map[y, x] * fac * rng.uniform(0.92, 1.08)))
            if sz < min_size:
                continue
            half = sz * 0.5
            x0, x1, y0, y1 = int(x - half), int(x + half) + 1, int(y - half), int(y + half) + 1
            if x0 < 0 or y0 < 0 or x1 >= S or y1 >= S:
                continue
            q = int(half * 0.9)
            if not (
                label[y - q, x - q] == lab == label[y + q, x + q] and label[y - q, x + q] == lab == label[y + q, x - q]
            ):
                continue
            if occ[y0:y1, x0:x1].any():
                continue
            occ[y0:y1, x0:x1] = True
            ext.add_box(x, y, half * 1.1 + 1)
            c = col_map[y, x] * rng.uniform(0.88, 1.08)
            c = tuple(int(v) for v in np.clip(c, 0, 255))
            draw.text((x, y), picker(), font=get_font(sz), fill=c, anchor="mm")
            placed += 1
        done += opts.density
    prog(1.0, f"Done: {placed} characters")
    return img


# --------------------------------------------------------------------------
def render(opts, progress=None, cancel=None):
    """Render one 1024x1024 image. progress(fraction, message); cancel: threading.Event.

    Returns RGB on the theme background; with `circle` it is RGBA (corners outside are transparent).
    """
    validate_export(opts)
    validate_safe_zone(opts)
    img, ext = _draw(opts, progress, cancel)
    img = fit_to_zone(img, opts, ext)
    if opts.circle:
        img = img.convert("RGBA")
        img.putalpha(_circle_mask())
    return img


def validate_export(opts):
    """Check export options."""
    validate_size(opts.export_size)


def _circle_mask():
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, S - 1, S - 1), fill=255)
    return mask


def _draw(opts, progress, cancel):
    """Draw the content on `opts.theme.bg`, without safe zone or circle crop. Returns (image, Extent)."""
    prog = _Progress(progress, cancel)
    rng = random.Random(opts.seed)
    path, index = (opts.font_path, opts.font_index) if opts.font_path else fontlib.default_font()
    allowed = fontlib.font_charset(path, index)
    picker = build_picker(opts, rng, allowed)
    get_font = FontCache(path, index)
    theme = opts.theme
    ext = Extent()

    if opts.mode == "eye":
        img = render_eye(opts, theme, picker, get_font, rng, prog, ext)
    elif opts.mode == "glyphfill":
        validate_glyphfill(opts)
        img = render_glyphfill(opts, theme, picker, get_font, rng, prog, ext, allowed, S)
    else:
        raise ValueError(f"Unknown mode: {opts.mode}")

    return img, ext
