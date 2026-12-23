"""Color themes: presets, global adjustment (hue/saturation/brightness), random themes."""

import colorsys
import random
from dataclasses import dataclass

Color = tuple  # (r, g, b), 0-255

RED = (188, 0, 45)  # #BC002D, red of the Japanese flag


def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        raise ValueError(f"Invalid hex color: {h!r}")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(c):
    r, g, b = (int(max(0, min(255, round(v)))) for v in c)
    return f"#{r:02X}{g:02X}{b:02X}"


def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _clamp(c):
    return tuple(int(max(0, min(255, round(v)))) for v in c)


# Single color fields: (key, GUI label)
COLOR_FIELDS = [
    ("bg", "Background"),
    ("accent", "Accent (rings, orbs, rays)"),
    ("sclera", "Eye: sclera"),
    ("iris_outer", "Eye: outer iris"),
    ("iris_inner", "Eye: inner iris"),
    ("pupil", "Eye: pupil"),
    ("highlight", "Eye: highlight"),
    ("outline", "Eye: eyelid line"),
    ("ring", "Ornament: outer ring"),
    ("ray", "Ornament: rays"),
    ("orb_alt", "Ornament: alternate orb"),
    ("bg_chars", "Background characters (faint)"),
]
COLOR_KEYS = [k for k, _ in COLOR_FIELDS]


@dataclass
class Theme:
    name: str = "Hinomaru"
    bg: Color = (8, 8, 12)
    accent: Color = RED
    sclera: Color = (242, 242, 248)
    iris_outer: Color = (140, 0, 34)
    iris_inner: Color = RED
    pupil: Color = (52, 52, 72)
    highlight: Color = (255, 255, 255)
    outline: Color = (228, 228, 235)
    ring: Color = (175, 175, 190)
    ray: Color = (110, 110, 130)
    orb_alt: Color = (230, 230, 238)
    bg_chars: Color = (30, 30, 42)

    # ---- serialization ----
    def to_dict(self):
        d = {"name": self.name}
        for k in COLOR_KEYS:
            d[k] = rgb_to_hex(getattr(self, k))
        return d

    @classmethod
    def from_dict(cls, d):
        t = cls()
        t.name = d.get("name", t.name)
        for k in COLOR_KEYS:
            if k in d:
                setattr(t, k, hex_to_rgb(d[k]) if isinstance(d[k], str) else tuple(d[k]))
        return t

    def copy(self):
        return Theme.from_dict(self.to_dict())

    # ---- global adjustment ----
    def adjusted(self, hue=0.0, sat=1.0, bright=1.0):
        """Shift hue (degrees), multiply saturation and brightness on all colors."""
        if hue == 0 and sat == 1 and bright == 1:
            return self

        def adj(c):
            h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
            h = (h + hue / 360.0) % 1.0
            s = max(0.0, min(1.0, s * sat))
            v = max(0.0, min(1.0, v * bright))
            return _clamp(tuple(x * 255 for x in colorsys.hsv_to_rgb(h, s, v)))

        t = self.copy()
        for k in COLOR_KEYS:
            setattr(t, k, adj(getattr(t, k)))
        return t


def make(name, bg, sclera, iris_outer, iris_inner, accent, **over):
    """Build a theme; other colors are derived from bg and sclera."""
    t = Theme(
        name=name,
        bg=bg,
        sclera=sclera,
        iris_outer=iris_outer,
        iris_inner=iris_inner,
        accent=accent,
        pupil=_clamp(lerp(bg, sclera, 0.17)),
        highlight=(255, 255, 255),
        outline=_clamp(lerp(bg, sclera, 0.94)),
        ring=_clamp(lerp(bg, sclera, 0.70)),
        ray=_clamp(lerp(bg, sclera, 0.42)),
        orb_alt=_clamp(lerp(bg, sclera, 0.95)),
        bg_chars=_clamp(lerp(bg, sclera, 0.10)),
    )
    for k, v in over.items():
        setattr(t, k, v)
    return t


_BG = (8, 8, 12)
_S = (242, 242, 248)

PRESETS = {}


def _add(t):
    PRESETS[t.name] = t


_add(make("Hinomaru", _BG, _S, (140, 0, 34), RED, RED))
_add(make("Teal", _BG, _S, (25, 95, 185), (150, 250, 245), RED))
_add(make("Amber", _BG, _S, (150, 60, 15), (255, 220, 110), RED))
_add(make("Green", _BG, _S, (20, 120, 65), (190, 255, 140), RED))
_add(make("Violet", _BG, _S, (90, 45, 175), (235, 170, 255), RED))
_add(make("Red", _BG, _S, (150, 20, 35), (255, 150, 110), RED))
_add(
    make(
        "Sakura",
        (20, 10, 16),
        (255, 240, 245),
        (200, 70, 120),
        (255, 190, 215),
        (255, 140, 180),
    )
)
_add(
    make(
        "Ukiyo-e",
        (14, 22, 40),
        (240, 232, 210),
        (20, 50, 110),
        (90, 150, 200),
        RED,
    )
)
_add(
    make(
        "Matcha",
        (10, 16, 10),
        (236, 244, 224),
        (40, 90, 40),
        (170, 215, 110),
        (205, 170, 60),
    )
)
_add(
    make(
        "Sumi (mono)",
        (10, 10, 10),
        (235, 235, 235),
        (70, 70, 70),
        (200, 200, 200),
        (255, 255, 255),
    )
)
_add(
    make(
        "Washi (paper)",
        (236, 228, 212),
        (38, 34, 34),
        (120, 0, 30),
        RED,
        RED,
        pupil=(20, 20, 22),
        highlight=(250, 244, 232),
        outline=(40, 36, 34),
        ring=(70, 64, 60),
        ray=(160, 150, 138),
        orb_alt=(60, 54, 52),
        bg_chars=(214, 204, 186),
    )
)
_add(
    make(
        "Neon",
        (5, 5, 15),
        (235, 245, 255),
        (170, 0, 200),
        (0, 240, 255),
        (255, 0, 140),
    )
)
_add(
    make(
        "Gold",
        (10, 8, 6),
        (245, 235, 205),
        (120, 80, 10),
        (255, 215, 100),
        (212, 175, 55),
    )
)
_add(
    make(
        "Fuji",
        (8, 14, 28),
        (240, 246, 255),
        (30, 70, 150),
        (160, 205, 255),
        (255, 255, 255),
    )
)
_add(
    make(
        "Dusk",
        (18, 8, 20),
        (255, 238, 224),
        (110, 30, 120),
        (255, 160, 70),
        (255, 110, 60),
    )
)

# Themes made for glyph fill, where "sclera" is the fill color (added after the 15 above).
_add(make("Sora", (8, 14, 24), (120, 215, 235), (20, 80, 120), (150, 230, 245), RED))
_add(make("Kohaku", (14, 9, 6), (255, 190, 80), (130, 70, 10), (255, 210, 120), (230, 60, 40)))
_add(make("Wakaba", (8, 16, 10), (160, 225, 120), (40, 100, 40), (190, 240, 150), (255, 235, 150)))
_add(make("Fujiiro", (16, 10, 28), (190, 165, 255), (80, 50, 150), (210, 190, 255), (255, 120, 170)))
_add(make("Beni (red on paper)", (244, 236, 224), RED, (120, 0, 30), RED, (30, 30, 36)))
_add(make("Ai (indigo on paper)", (232, 234, 240), (30, 55, 120), (20, 35, 90), (60, 100, 170), RED))

DEFAULT_THEME = "Hinomaru"

# Theme names offered per design. Glyph fill uses only background, fill and accent, so it lists one theme
# per distinct combination of those three (Teal, Amber, Green, Violet and Red would repeat Hinomaru).
EYE_THEMES = tuple(PRESETS)[:15]
GLYPH_THEMES = tuple(n for n in PRESETS if n not in ("Teal", "Amber", "Green", "Violet", "Red"))


def theme_names(mode):
    return GLYPH_THEMES if mode == "glyphfill" else EYE_THEMES


# (key, GUI label) of the colors glyph fill uses
GLYPH_COLOR_FIELDS = [
    ("bg", "Background"),
    ("sclera", "Fill characters"),
    ("accent", "Accent (fill, outline)"),
]


def random_theme(seed=None, light=None):
    """Random theme with a harmonious scheme (analogous, complementary or triadic)."""
    rng = random.Random(seed)
    if light is None:
        light = rng.random() < 0.12
    h0 = rng.random()
    scheme = rng.choice(["analog", "complement", "triad"])
    offs = {"analog": (0.0, 0.08, -0.08), "complement": (0.0, 0.5, 0.04), "triad": (0.0, 1 / 3, 2 / 3)}[scheme]

    def hsv(h, s, v):
        return _clamp(tuple(x * 255 for x in colorsys.hsv_to_rgb(h % 1.0, s, v)))

    h1, h2, _ = (h0 + o for o in offs)
    if light:
        bg, sclera = hsv(h0, 0.08, 0.93), hsv(h0, 0.4, 0.15)
    else:
        bg, sclera = hsv(h0, 0.5, 0.05), hsv(h0, 0.06, 0.97)
    io = hsv(h1, rng.uniform(0.75, 1.0), rng.uniform(0.45, 0.7))
    ii = hsv(h1 + 0.03, rng.uniform(0.25, 0.7), 1.0)
    accent = hsv(h2, rng.uniform(0.75, 1.0), rng.uniform(0.75, 0.95))
    extra = {}
    if light:
        extra = dict(
            pupil=hsv(h0, 0.5, 0.08),
            highlight=hsv(h0, 0.05, 0.96),
            outline=sclera,
            ring=hsv(h0, 0.3, 0.25),
            ray=hsv(h0, 0.15, 0.62),
            orb_alt=hsv(h0, 0.3, 0.22),
            bg_chars=hsv(h0, 0.1, 0.84),
        )
    return make(f"Random {seed if seed is not None else ''}".strip(), bg, sclera, io, ii, accent, **extra)


# preset names used up to 0.9.0, still accepted
OLD_NAMES = {
    "sumi (monokrom)": "Sumi (mono)",
    "washi (kertas)": "Washi (paper)",
    "emas": "Gold",
    "senja": "Dusk",
}


def get_theme(name):
    name = OLD_NAMES.get(name.lower(), name)
    if name not in PRESETS:
        low = {k.lower(): k for k in PRESETS}
        if name.lower() in low:
            name = low[name.lower()]
        else:
            raise KeyError(f"Unknown theme: {name!r}. Choices: {', '.join(PRESETS)}")
    return PRESETS[name].copy()
