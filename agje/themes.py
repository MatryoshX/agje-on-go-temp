"""Tema warna: preset, penyesuaian global (hue/saturasi/kecerahan), tema acak."""

import colorsys
import random
from dataclasses import dataclass, field

Color = tuple  # (r, g, b), 0-255

RED = (188, 0, 45)  # #BC002D, merah bendera Jepang


def hex_to_rgb(h):
    h = h.strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        raise ValueError(f"Warna hex tidak valid: {h!r}")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(c):
    r, g, b = (int(max(0, min(255, round(v)))) for v in c)
    return f"#{r:02X}{g:02X}{b:02X}"


def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def _clamp(c):
    return tuple(int(max(0, min(255, round(v)))) for v in c)


# Bidang warna tunggal: (kunci, label untuk GUI)
COLOR_FIELDS = [
    ("bg", "Latar belakang"),
    ("accent", "Aksen (cincin, orb, sinar)"),
    ("sclera", "Mata: sklera"),
    ("iris_outer", "Mata: iris luar"),
    ("iris_inner", "Mata: iris dalam"),
    ("pupil", "Mata: pupil"),
    ("highlight", "Mata: highlight"),
    ("outline", "Mata: garis kelopak"),
    ("ring", "Ornamen: cincin luar"),
    ("ray", "Ornamen: sinar"),
    ("orb_alt", "Ornamen: orb alternatif"),
    ("bg_chars", "Karakter latar (redup)"),
    ("core_glow", "Vortex: cahaya pusat"),
    ("core_char", "Vortex: karakter pusat"),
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
    core_glow: Color = RED
    core_char: Color = (255, 235, 238)
    arms: list = field(default_factory=lambda: [(240, 240, 246), RED, (150, 150, 165)])

    # ---- serialisasi ----
    def to_dict(self):
        d = {"name": self.name}
        for k in COLOR_KEYS:
            d[k] = rgb_to_hex(getattr(self, k))
        d["arms"] = [rgb_to_hex(c) for c in self.arms]
        return d

    @classmethod
    def from_dict(cls, d):
        t = cls()
        t.name = d.get("name", t.name)
        for k in COLOR_KEYS:
            if k in d:
                setattr(t, k, hex_to_rgb(d[k]) if isinstance(d[k], str) else tuple(d[k]))
        if d.get("arms"):
            t.arms = [hex_to_rgb(c) if isinstance(c, str) else tuple(c) for c in d["arms"]]
        return t

    def copy(self):
        return Theme.from_dict(self.to_dict())

    # ---- penyesuaian global ----
    def adjusted(self, hue=0.0, sat=1.0, bright=1.0):
        """Geser hue (derajat), kalikan saturasi dan kecerahan pada semua warna."""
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
        t.arms = [adj(c) for c in t.arms]
        return t


def make(name, bg, sclera, iris_outer, iris_inner, accent, arms, **over):
    """Buat tema; warna lain diturunkan otomatis dari bg dan sclera."""
    t = Theme(
        name=name,
        bg=bg,
        sclera=sclera,
        iris_outer=iris_outer,
        iris_inner=iris_inner,
        accent=accent,
        arms=list(arms),
        pupil=_clamp(lerp(bg, sclera, 0.17)),
        highlight=(255, 255, 255),
        outline=_clamp(lerp(bg, sclera, 0.94)),
        ring=_clamp(lerp(bg, sclera, 0.70)),
        ray=_clamp(lerp(bg, sclera, 0.42)),
        orb_alt=_clamp(lerp(bg, sclera, 0.95)),
        bg_chars=_clamp(lerp(bg, sclera, 0.10)),
        core_glow=accent,
        core_char=_clamp(lerp(accent, (255, 255, 255), 0.88)),
    )
    for k, v in over.items():
        setattr(t, k, v)
    return t


_W = (240, 240, 246)
_BG = (8, 8, 12)
_S = (242, 242, 248)

PRESETS = {}


def _add(t):
    PRESETS[t.name] = t


_add(make("Hinomaru", _BG, _S, (140, 0, 34), RED, RED, [_W, RED, (150, 150, 165)]))
_add(make("Teal", _BG, _S, (25, 95, 185), (150, 250, 245), RED, [_W, RED, (150, 250, 245)]))
_add(make("Amber", _BG, _S, (150, 60, 15), (255, 220, 110), RED, [_W, RED, (255, 220, 110)]))
_add(make("Green", _BG, _S, (20, 120, 65), (190, 255, 140), RED, [_W, RED, (190, 255, 140)]))
_add(make("Violet", _BG, _S, (90, 45, 175), (235, 170, 255), RED, [_W, RED, (235, 170, 255)]))
_add(make("Red", _BG, _S, (150, 20, 35), (255, 150, 110), RED, [_W, RED, (255, 150, 110)]))
_add(
    make(
        "Sakura",
        (20, 10, 16),
        (255, 240, 245),
        (200, 70, 120),
        (255, 190, 215),
        (255, 140, 180),
        [(255, 232, 240), (255, 150, 190), (205, 85, 135)],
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
        [(240, 232, 210), RED, (90, 150, 200), (222, 172, 62)],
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
        [(236, 244, 224), (140, 190, 90), (205, 170, 60)],
    )
)
_add(
    make(
        "Sumi (monokrom)",
        (10, 10, 10),
        (235, 235, 235),
        (70, 70, 70),
        (200, 200, 200),
        (255, 255, 255),
        [(240, 240, 240), (150, 150, 150), (90, 90, 90)],
        core_glow=(255, 255, 255),
    )
)
_add(
    make(
        "Washi (kertas)",
        (236, 228, 212),
        (38, 34, 34),
        (120, 0, 30),
        RED,
        RED,
        [(38, 34, 34), RED, (90, 80, 76)],
        pupil=(20, 20, 22),
        highlight=(250, 244, 232),
        outline=(40, 36, 34),
        ring=(70, 64, 60),
        ray=(160, 150, 138),
        orb_alt=(60, 54, 52),
        bg_chars=(214, 204, 186),
        core_char=(250, 244, 232),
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
        [(0, 240, 255), (255, 0, 140), (255, 230, 0)],
    )
)
_add(
    make(
        "Emas",
        (10, 8, 6),
        (245, 235, 205),
        (120, 80, 10),
        (255, 215, 100),
        (212, 175, 55),
        [(245, 235, 205), (212, 175, 55), (160, 110, 30)],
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
        [(240, 246, 255), (120, 170, 235), RED],
    )
)
_add(
    make(
        "Senja",
        (18, 8, 20),
        (255, 238, 224),
        (110, 30, 120),
        (255, 160, 70),
        (255, 110, 60),
        [(255, 238, 224), (255, 140, 60), (190, 70, 140)],
    )
)

DEFAULT_THEME = "Hinomaru"


def random_theme(seed=None, light=None):
    """Tema acak dengan skema harmonis (analogus, komplementer, atau triadik)."""
    rng = random.Random(seed)
    if light is None:
        light = rng.random() < 0.12
    h0 = rng.random()
    scheme = rng.choice(["analog", "complement", "triad"])
    offs = {"analog": (0.0, 0.08, -0.08), "complement": (0.0, 0.5, 0.04), "triad": (0.0, 1 / 3, 2 / 3)}[scheme]

    def hsv(h, s, v):
        return _clamp(tuple(x * 255 for x in colorsys.hsv_to_rgb(h % 1.0, s, v)))

    h1, h2, h3 = (h0 + o for o in offs)
    if light:
        bg, sclera = hsv(h0, 0.08, 0.93), hsv(h0, 0.4, 0.15)
    else:
        bg, sclera = hsv(h0, 0.5, 0.05), hsv(h0, 0.06, 0.97)
    io = hsv(h1, rng.uniform(0.75, 1.0), rng.uniform(0.45, 0.7))
    ii = hsv(h1 + 0.03, rng.uniform(0.25, 0.7), 1.0)
    accent = hsv(h2, rng.uniform(0.75, 1.0), rng.uniform(0.75, 0.95))
    third = hsv(h3, rng.uniform(0.4, 0.9), rng.uniform(0.8, 1.0))
    arms = [sclera, accent, ii] if scheme != "triad" else [sclera, accent, third, ii]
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
            core_char=hsv(h0, 0.05, 0.96),
        )
    return make(f"Acak {seed if seed is not None else ''}".strip(), bg, sclera, io, ii, accent, arms, **extra)


def get_theme(name):
    if name not in PRESETS:
        low = {k.lower(): k for k in PRESETS}
        if name.lower() in low:
            name = low[name.lower()]
        else:
            raise KeyError(f"Tema tidak dikenal: {name!r}. Pilihan: {', '.join(PRESETS)}")
    return PRESETS[name].copy()
