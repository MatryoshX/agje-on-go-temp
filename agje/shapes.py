"""Bentuk ikon (CP10): cetakan untuk glyphfill yang digambar lewat kode, bukan dari huruf atau gambar pengguna.

Sebuah bentuk = (polys, holes): daftar poligon yang digabung (union) dikurangi daftar poligon lubang.
Titiknya (x, y) bebas skala; render_shape_mask mengukur kotak tintanya lalu menskalakan sisi terpanjang
ke `span` x S dan menaruhnya tepat di tengah, sama seperti huruf besar. Hasilnya deterministik.
Modul ini tidak tahu apa pun tentang GUI atau CLI, dan tidak mengimpor `core`.
"""

import json
import math

import numpy as np
from PIL import Image, ImageDraw

SUPERSAMPLE = 3  # gambar 3x lebih besar lalu dirata-ratakan agar tepi mulus
MAX_POINTS = 5000  # batas total titik pada bentuk kustom (berkas JSON salah tidak membuat render macet)


# --------------------------------------------------------------------------
# Bantuan geometri
# --------------------------------------------------------------------------
def _circle(cx, cy, r, n=96):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def _quad(p0, c, p1, n=16):
    """Titik di sepanjang lengkung kuadrat p0 -> p1 dengan titik kendali c (tanpa titik awal)."""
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
    """Cermin kanan-ke-kiri, urutan dibalik agar kontur tetap menyambung."""
    return [(-x, y) for x, y in reversed(pts)]


# --------------------------------------------------------------------------
# Bentuk bawaan (y ke bawah). Semuanya berbadan tebal agar muat huruf pengisi.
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
        phi = (a + math.pi / 2 + math.pi / 5) % (2 * math.pi / 5) - math.pi / 5  # sudut dari tengah kelopak
        r = 0.62 + 0.38 * math.cos(2.5 * phi)
        r -= 0.14 * math.exp(-((phi / 0.17) ** 2))  # takik di ujung kelopak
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
    cy = d - 0.6  # pusat lingkaran; ujung atas di y = -0.6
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
CUSTOM = "custom"  # nilai opts.shape bila bentuk berasal dari berkas JSON


def builtin_shape(name):
    if name not in BUILTIN:
        raise ValueError(
            f"Bentuk tidak dikenal: {name!r}. Pilihan: {', '.join(SHAPE_NAMES)}, atau {CUSTOM} (berkas JSON)."
        )
    return BUILTIN[name]()


# --------------------------------------------------------------------------
# Bentuk kustom: berkas JSON {"polygons": [[[x, y], ...], ...], "holes": [...]}
# --------------------------------------------------------------------------
def _clean_contours(raw, label):
    if not isinstance(raw, list):
        raise ValueError(f"Berkas bentuk: '{label}' harus berupa daftar poligon.")
    out = []
    for poly in raw:
        if not isinstance(poly, list) or len(poly) < 3:
            raise ValueError(f"Berkas bentuk: tiap poligon di '{label}' butuh minimal 3 titik.")
        pts = []
        for p in poly:
            ok = isinstance(p, list | tuple) and len(p) == 2 and all(isinstance(v, int | float) for v in p)
            if not ok or not all(math.isfinite(v) for v in p):
                raise ValueError(f"Berkas bentuk: titik harus berupa pasangan angka [x, y], bukan {p!r}.")
            pts.append((float(p[0]), float(p[1])))
        out.append(pts)
    return out


def load_shape_file(path):
    """Baca bentuk kustom dari berkas JSON. 'polygons' wajib; 'holes' opsional. Koordinat bebas skala."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except OSError as e:
        raise ValueError(f"Berkas bentuk tidak bisa dibaca: {e}") from None
    except json.JSONDecodeError as e:
        raise ValueError(f"Berkas bentuk bukan JSON yang valid: {e}") from None
    if not isinstance(data, dict) or "polygons" not in data:
        raise ValueError("Berkas bentuk harus berupa objek JSON dengan kunci 'polygons' (dan 'holes' bila perlu).")
    polys = _clean_contours(data["polygons"], "polygons")
    holes = _clean_contours(data.get("holes", []), "holes")
    if not polys:
        raise ValueError("Berkas bentuk: 'polygons' tidak boleh kosong.")
    if sum(len(p) for p in polys + holes) > MAX_POINTS:
        raise ValueError(f"Berkas bentuk: total titik melebihi {MAX_POINTS}.")
    return polys, holes


def resolve_shape(opts):
    """(polys, holes) dari opts.shape: nama bawaan, atau 'custom' dengan opts.shape_file."""
    if opts.shape == CUSTOM:
        if not opts.shape_file:
            raise ValueError("Bentuk 'custom' butuh berkas JSON (--shape-file).")
        return load_shape_file(opts.shape_file)
    return builtin_shape(opts.shape)


# --------------------------------------------------------------------------
# Topeng
# --------------------------------------------------------------------------
def _raster(shape, size, scale, mid):
    """Gambar gabungan poligon dikurangi lubang pada kanvas size x size (L); `mid` jadi titik tengah."""
    polys, holes = shape
    img = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(img)
    for contours, value in ((polys, 255), (holes, 0)):
        for c in contours:
            d.polygon([((x - mid[0]) * scale + size / 2, (y - mid[1]) * scale + size / 2) for x, y in c], fill=value)
    return img


def render_shape_mask(shape, S, span):
    """Topeng boolean SxS: sisi terpanjang tinta = span x S, tepat di tengah. Gabungan poligon dikurangi lubang.

    Ukuran dan tengah diukur dari tinta yang tersisa (bukan kotak poligon), jadi bentuk yang dipotong lubang,
    seperti bulan sabit, tetap terpusat.
    """
    polys, _ = shape
    pts = np.array([p for c in polys for p in c], float)
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    longest = float((hi - lo).max())
    if longest <= 0:
        raise ValueError("Bentuk tidak punya luas.")
    k = SUPERSAMPLE
    big = S * k
    scale, mid = span * S * k / longest, (lo + hi) / 2
    # lintasan 1: ukur kotak tinta sebenarnya; lintasan 2: skalakan dan pusatkan berdasarkan kotak itu
    ys, xs = np.nonzero(np.asarray(_raster(shape, big, scale, mid)) > 127)
    if xs.size == 0:
        raise ValueError("Bentuk tidak punya luas.")
    ink_lo = np.array([xs.min(), ys.min()], float)
    ink_hi = np.array([xs.max() + 1, ys.max() + 1], float)
    ink_longest = float((ink_hi - ink_lo).max())
    mid = mid + ((ink_lo + ink_hi) / 2 - big / 2) / scale
    scale = scale * span * big / ink_longest
    small = np.asarray(_raster(shape, big, scale, mid).resize((S, S), Image.BOX))
    return small > 127
