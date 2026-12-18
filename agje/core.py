"""Mesin render nirmana: mode eye, vortex, dan glyphfill. Dipakai oleh CLI dan GUI."""

import math
import random
import time
from dataclasses import dataclass, field, fields

import numpy as np
from PIL import Image, ImageDraw

from . import fonts as fontlib
from .charsets import HIRAGANA, KANJI_SETS, KATAKANA
from .export import alpha_from_pair, validate_size
from .glyphfill import render_glyphfill, validate_glyphfill
from .themes import DEFAULT_THEME, Theme, get_theme

S = 1024
CX = CY = S / 2

# Zona aman (CP4). Margin dalam persen dari sisi kanvas, dihitung dari tiap tepi.
SAFE_ZONES = ("off", "square", "circle")
SAFE_DEFAULT_MARGIN = {"square": 8.0, "circle": 6.0}  # bawaan tiap bentuk (persen)
SAFE_MAX_MARGIN = 30.0
FIT_PAD = 3.0  # px cadangan: jangkauan kernel LANCZOS saat memperkecil
GLYPH_REACH = 0.75  # jari-jari (x ukuran) lingkaran yang pasti memuat satu huruf, termasuk saat diputar
BG_FIELD_RADIUS = 500  # batas karakter latar mata saat zona aman aktif (= tepi luar cincin)


class Cancelled(Exception):
    """Dilempar bila render dibatalkan lewat objek cancel."""


@dataclass
class Options:
    mode: str = "eye"  # "eye" | "vortex" | "glyphfill"
    seed: int = 1
    # font
    font_path: str = ""  # kosong = otomatis
    font_index: int = 0
    # karakter
    kanji_set: str = "joyo+jinmei"
    use_hiragana: bool = True
    use_katakana: bool = True
    use_kanji: bool = True
    weights: tuple = (1.0, 1.0, 1.0)  # peluang relatif hiragana, katakana, kanji
    extra_chars: str = ""
    # warna
    theme: Theme = field(default_factory=lambda: get_theme(DEFAULT_THEME))
    # umum
    circle: bool = False
    transparent: bool = False  # CP7: latar transparan (render dua kali, alfa eksak)
    export_size: int = 1024  # CP7: sisi PNG saat disimpan; render() selalu 1024, ukuran diterapkan oleh export.save_png
    min_size: int = 0  # 0 = bawaan mode (eye 7, vortex 5)
    # zona aman: isi gambar diperkecil bila perlu agar tidak keluar dari zona
    safe_zone: str = "off"  # "off" | "square" | "circle"
    safe_margin: float | None = None  # persen sisi; None = bawaan bentuknya (8 persegi, 6 bulat)
    # eye
    ornaments: str = "full"  # none | rings | full
    density: int = 400000
    orb_count: int = 22
    bg_chars: bool = False
    # vortex
    arms: int = 9
    twist: float = 0.18
    gap: float = 1.05
    outer_radius: float = 560.0
    upright: bool = False
    core_char: str = "渦"
    # glyphfill (CP5): huruf besar sebagai cetakan, goresannya diisi huruf kecil
    big_char: str = ""  # kosong = acak dari ketiga jenis huruf
    fill_size: str = "random"  # "random" | "depth"
    fill_max: int = 34  # ukuran pengisi terbesar (px); yang terkecil memakai min_size
    fill_attempts: int = 40000  # jumlah percobaan penempatan; makin besar makin padat dan lambat
    fill_accent: float = 0.0  # porsi pengisi berwarna aksen (0 sampai 0,5)
    outline_accent: bool = False  # garis tepi huruf besar berwarna aksen
    # glyphfill (CP6): mengikuti goresan
    fill_mode: str = "area"  # "area" | "stroke"
    stroke_layout: str = "single"  # "single" | "lanes"
    stroke_orient: str = "rotate"  # "rotate" | "upright"
    skeleton: str = "a"  # backend penipisan: "a" (sendiri) | "b" (scikit-image)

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
# Zona aman
# --------------------------------------------------------------------------
def safe_margin_percent(opts):
    """Margin zona aman dalam persen; None pada opsi berarti bawaan bentuknya."""
    if opts.safe_margin is not None:
        return float(opts.safe_margin)
    return SAFE_DEFAULT_MARGIN.get(opts.safe_zone, SAFE_DEFAULT_MARGIN["square"])


def validate_safe_zone(opts):
    if opts.safe_zone not in SAFE_ZONES:
        raise ValueError(f"Zona aman tidak dikenal: {opts.safe_zone!r}. Pilihan: {', '.join(SAFE_ZONES)}")
    if opts.safe_zone != "off" and not 0 <= safe_margin_percent(opts) <= SAFE_MAX_MARGIN:
        raise ValueError(f"Margin zona aman harus 0 sampai {SAFE_MAX_MARGIN:g} persen.")


def safe_zone_px(opts):
    """Jarak (px) dari pusat kanvas sampai batas zona aman, atau None bila zona aman mati.

    Persegi: setengah sisi persegi zona. Bulat: jari-jari lingkaran zona. Keduanya S * (0,5 - margin).
    """
    if opts.safe_zone == "off":
        return None
    return S * (0.5 - safe_margin_percent(opts) / 100.0)


class Extent:
    """Mencatat sejauh mana karakter terletak dari pusat kanvas (untuk menghitung skala zona aman)."""

    def __init__(self):
        self.half = 0.0  # jarak terjauh pada sumbu x atau y (dipakai zona persegi)
        self.radius = 0.0  # jarak terjauh dari pusat (dipakai zona bulat)

    def add_box(self, x, y, half):
        """Kotak sejajar sumbu berpusat di (x, y) dengan setengah sisi `half`."""
        dx, dy = abs(x - CX) + half, abs(y - CY) + half
        self.half = max(self.half, dx, dy)
        self.radius = max(self.radius, math.hypot(dx, dy))

    def add_disc(self, x, y, rad):
        """Lingkaran berpusat di (x, y) dengan jari-jari `rad` (huruf yang boleh berputar)."""
        d = math.hypot(x - CX, y - CY) + rad
        self.radius = max(self.radius, d)
        self.half = max(self.half, abs(x - CX) + rad, abs(y - CY) + rad)


def fit_to_zone(img, opts, ext):
    """Perkecil gambar sekitar pusat kanvas bila isinya melewati zona aman. Tidak pernah memperbesar."""
    zone = safe_zone_px(opts)
    reach = ext.half if opts.safe_zone == "square" else ext.radius
    if zone is None or reach <= 0:
        return img
    scale = min(1.0, (zone - FIT_PAD) / reach)
    n = int(S * scale)
    if scale >= 1.0 or n < 1:
        return img
    off = (S - n) // 2
    # RGBA: kanvas transparan (Pillow memperkecil RGBA secara alfa-terkali, jadi tepi tidak berpinggiran)
    out = (
        Image.new("RGBA", (S, S), (0, 0, 0, 0))
        if img.mode == "RGBA"
        else Image.new("RGB", (S, S), tuple(opts.theme.bg))
    )
    out.paste(img.resize((n, n), Image.LANCZOS), (off, off))
    return out


# --------------------------------------------------------------------------
# Pemilihan karakter
# --------------------------------------------------------------------------
class GlyphPicker:
    def __init__(self, rng, groups, weights):
        self.rng, self.groups, self.weights = rng, groups, weights

    def __call__(self):
        g = self.rng.choices(self.groups, self.weights)[0]
        return self.rng.choice(g)


def build_picker(opts, rng, allowed):
    """allowed: himpunan code point yang ada di font (None = tanpa filter)."""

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
        raise ValueError("Tidak ada karakter yang bisa dipakai. Cek pilihan karakter dan cakupan font.")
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
    """Lingkaran kecil di luar mata, tidak saling tumpang tindih."""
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
    prog(0.0, "Menyusun peta mata")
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
                prog((done + n) / total, f"Menempatkan karakter ({placed})")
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
    prog(1.0, f"Selesai: {placed} karakter")
    return img


# --------------------------------------------------------------------------
# MODE VORTEX
# --------------------------------------------------------------------------
def render_vortex(opts, theme, picker, get_font, rng, prog, ext):
    """Spiral logaritmik: ukuran karakter sebanding dengan jarak dari pusat."""
    A, b, R0 = max(1, opts.arms), opts.twist, opts.outer_radius
    min_size = opts.min_size or 5
    safe = opts.safe_zone != "off"
    bg = np.array(theme.bg, np.float32)
    arms_col = theme.arms or [theme.accent]
    k = (1 - math.exp(-2 * math.pi * b)) / (A * opts.gap)  # ukuran = k * r
    r_min = min_size / k

    img = Image.new("RGB", (S, S), tuple(theme.bg))
    theta_max = math.log(R0 / r_min) / b if R0 > r_min else 0
    placed = 0
    for arm in range(A):
        prog(arm / A, f"Lengan {arm + 1}/{A}")
        phase = 2 * math.pi * arm / A
        col_base = np.array(arms_col[arm % len(arms_col)], np.float32)
        th = 0.0
        while th < theta_max:
            r = R0 * math.exp(-b * th)
            ang = th + phase
            x, y = CX + r * math.cos(ang), CY + r * math.sin(ang)
            sz = int(round(k * r))
            if sz >= min_size and -sz < x < S + sz and -sz < y < S + sz:
                if safe and math.hypot(x - CX, y - CY) + GLYPH_REACH * sz > S / 2:
                    th += k  # zona aman: huruf yang menyentuh tepi kanvas dibuang, bukan dipotong
                    continue
                depth = (r / R0) ** 0.55
                wave = 0.82 + 0.18 * math.sin(math.log(r) * 14 + phase)
                bright = (0.18 + 0.82 * depth) * wave * rng.uniform(0.9, 1.08)
                c = tuple(int(v) for v in np.clip(bg + (col_base - bg) * bright, 0, 255))
                ch = picker()
                if opts.upright:
                    rot = 0.0
                else:
                    dr = -b * r
                    tx = dr * math.cos(ang) - r * math.sin(ang)
                    ty = dr * math.sin(ang) + r * math.cos(ang)
                    rot = -math.degrees(math.atan2(ty, tx))
                box = int(sz * 1.7) + 4
                m = Image.new("L", (box, box), 0)
                ImageDraw.Draw(m).text((box / 2, box / 2), ch, font=get_font(sz), fill=255, anchor="mm")
                if rot:
                    m = m.rotate(rot, resample=Image.BICUBIC)
                img.paste(c, (int(x - box / 2), int(y - box / 2)), m)
                ext.add_disc(x, y, GLYPH_REACH * sz)
                placed += 1
            th += k

    # cahaya di ujung terowongan
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    g = np.exp(-((np.hypot(xx - CX, yy - CY) / (r_min * 0.75)) ** 2))[:, :, None] * 0.9
    arr = np.asarray(img, np.float32) * (1 - g) + np.array(theme.core_glow, np.float32) * g
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    if opts.core_char:
        ImageDraw.Draw(img).text(
            (CX, CY), opts.core_char, font=get_font(max(8, int(r_min * 1.05))), fill=tuple(theme.core_char), anchor="mm"
        )
    prog(1.0, f"Selesai: {placed} karakter")
    return img


# --------------------------------------------------------------------------
def render(opts, progress=None, cancel=None, stats=None):
    """Render satu gambar 1024x1024. progress(frac, pesan); cancel: threading.Event; stats: dict diisi mode goresan.

    Dengan `transparent`, gambar dirender dua kali (latar hitam lalu putih; semua yang lain sama) dan alfa
    dihitung eksak dari selisihnya. Hasilnya RGBA; `circle` tetap boleh dipakai bersamaan.
    """
    validate_export(opts)
    if not opts.transparent:
        return _render_opaque(opts, progress, cancel, stats)

    def half(i):
        def step(frac, msg):
            if progress:
                progress((i + frac) / 2, "Latar hitam selesai" if i == 0 and msg.startswith("Selesai") else msg)

        return step

    validate_safe_zone(opts)
    passes, ext = [], None
    for i, bg in enumerate(((0, 0, 0), (255, 255, 255))):
        o = opts.copy()
        o.theme.bg = bg
        img, e = _draw(o, half(i), cancel, stats if i == 0 else None)
        passes.append(img)
        ext = ext or e  # jangkauan sama di kedua render (susunan hanya bergantung pada seed)
    # alfa dihitung pada ukuran penuh; zona aman (perkecilan) dan bulatan baru sesudahnya,
    # karena perkecilan 8-bit yang terpotong di 0 dan 255 akan merusak selisih hitam-putih di tepi huruf
    img = fit_to_zone(alpha_from_pair(*passes), opts, ext)
    if opts.circle:
        alpha = np.asarray(img.getchannel("A"), np.float32) * np.asarray(_circle_mask(), np.float32) / 255.0
        img.putalpha(Image.fromarray(np.rint(alpha).astype(np.uint8), "L"))
    return img


def validate_export(opts):
    """Periksa opsi ekspor (CP7)."""
    validate_size(opts.export_size)
    if not isinstance(opts.transparent, bool):
        raise ValueError("Opsi transparent harus True atau False.")


def _circle_mask():
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, S - 1, S - 1), fill=255)
    return mask


def _render_opaque(opts, progress=None, cancel=None, stats=None):
    """Satu render berlatar warna tema (perilaku sebelum CP7)."""
    validate_safe_zone(opts)
    img, ext = _draw(opts, progress, cancel, stats)
    img = fit_to_zone(img, opts, ext)
    if opts.circle:
        img = img.convert("RGBA")
        img.putalpha(_circle_mask())
    return img


def _draw(opts, progress, cancel, stats):
    """Gambar isi pada latar `opts.theme.bg`, tanpa zona aman dan bulatan. Kembalikan (gambar, Extent)."""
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
    elif opts.mode == "vortex":
        img = render_vortex(opts, theme, picker, get_font, rng, prog, ext)
    elif opts.mode == "glyphfill":
        validate_glyphfill(opts)
        img = render_glyphfill(opts, theme, picker, get_font, rng, prog, ext, allowed, S, stats)
    else:
        raise ValueError(f"Mode tidak dikenal: {opts.mode}")

    return img, ext


def compare_backends(opts, progress=None, cancel=None):
    """Render gambar yang sama dengan backend A lalu B. Kembalikan [(backend, gambar, stats), ...]."""
    results = []
    for i, backend in enumerate(("a", "b")):
        o = opts.copy()
        o.mode, o.fill_mode, o.skeleton = "glyphfill", "stroke", backend
        stats = {}

        def step(frac, msg, i=i, backend=backend):
            if progress:
                progress((i + frac) / 2, f"Backend {backend.upper()}: {msg}")

        start = time.perf_counter()
        img = render(o, progress=step, cancel=cancel, stats=stats)
        stats["total_seconds"] = time.perf_counter() - start
        results.append((backend, img, stats))
    return results
