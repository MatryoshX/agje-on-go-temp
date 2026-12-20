"""Bentuk glyphfill (CP5): satu huruf besar (atau bentuk ikon, CP10) dipakai sebagai cetakan, isinya diisi huruf-huruf kecil.

Pengisi ditebar acak di dalam bentuk huruf besar (isi area).
Modul ini tidak tahu apa pun tentang GUI atau CLI, dan tidak mengimpor `core` (ukuran kanvas dikirim sebagai argumen).
"""

import numpy as np
from PIL import Image, ImageDraw

from .shapes import CUSTOM, SHAPE_NAMES, render_shape_mask, resolve_shape

FILL_SIZES = ("random", "depth")  # random: ukuran acak min..maks; depth: besar di dalam goresan, kecil di dekat tepi
SPAN = 0.80  # sisi terpanjang huruf besar (x sisi kanvas)
EDGE = 2  # px jarak pengisi dari tepi huruf besar (juga lebar garis tepi aksen)
UNDERLAY = 0.10  # bayangan redup seluruh bentuk huruf (porsi warna pengisi) agar bentuknya tetap terbaca
DEFAULT_MIN = 6  # ukuran pengisi terkecil bila min_size = 0
MAX_BIG_TRIES = 40  # percobaan memilih huruf besar acak yang cukup tebal
MAX_ACCENT = 0.5


def validate_glyphfill(opts):
    if opts.shape and opts.shape != CUSTOM and opts.shape not in SHAPE_NAMES:
        raise ValueError(f"Bentuk tidak dikenal: {opts.shape!r}. Pilihan: {', '.join(SHAPE_NAMES)}, atau {CUSTOM}.")
    if opts.fill_size not in FILL_SIZES:
        raise ValueError(f"Ukuran pengisi tidak dikenal: {opts.fill_size!r}. Pilihan: {', '.join(FILL_SIZES)}")
    if not 0.0 <= opts.fill_accent <= MAX_ACCENT:
        raise ValueError(f"Porsi aksen pengisi harus 0 sampai {MAX_ACCENT:g}.")
    if opts.fill_max < 8 or opts.fill_attempts < 1:
        raise ValueError("Ukuran pengisi terbesar minimal 8 dan jumlah percobaan minimal 1.")


# --------------------------------------------------------------------------
# Operasi bentuk (numpy murni)
# --------------------------------------------------------------------------
def _erode(b):
    """Erosi 3x3: piksel bertahan bila seluruh tetangganya berisi (di luar kanvas dianggap kosong)."""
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
    """Jarak (piksel, ukuran papan catur) tiap piksel isi ke tepi bentuk, dipotong pada `limit`."""
    d = b.astype(np.int16)
    cur = b
    for _ in range(limit):
        cur = _erode(cur)
        if not cur.any():
            break
        d += cur
    return d


# --------------------------------------------------------------------------
# Huruf besar
# --------------------------------------------------------------------------
def render_big_mask(ch, get_font, S):
    """Topeng boolean huruf `ch`: sisi terpanjangnya SPAN x S dan tepat di tengah kanvas. None bila tak punya tinta."""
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
        if step == 0:  # ukur lalu skalakan ke SPAN
            size = max(20, int(round(size * SPAN * S / max(xs.max() - xs.min() + 1, ys.max() - ys.min() + 1))))
        elif step == 1:  # geser agar kotak tinta tepat di tengah
            off = (off[0] + c - (xs.max() + xs.min() + 1) / 2, off[1] + c - (ys.max() + ys.min() + 1) / 2)
    return arr


def choose_big(opts, picker, allowed, get_font, min_sz, S):
    """Huruf besar: yang dipilih pemilik (`big_char`), atau acak dari ketiga jenis huruf yang cukup tebal."""
    if opts.big_char:
        ch = opts.big_char[0]
        if allowed is not None and ord(ch) not in allowed:
            raise ValueError(f"Huruf besar {ch!r} tidak ada di font yang dipakai.")
        mask = render_big_mask(ch, get_font, S)
        if mask is None:
            raise ValueError(f"Huruf besar {ch!r} tidak menghasilkan gambar di font ini.")
        return ch, mask
    need = max(3, min_sz // 2 + 1)
    best = None
    for _ in range(MAX_BIG_TRIES):
        ch = picker()
        mask = render_big_mask(ch, get_font, S)
        if mask is None:
            continue
        thick = _erode_n(mask, need).sum() / mask.sum()  # porsi bentuk yang cukup tebal untuk memuat pengisi
        if best is None or thick > best[0]:
            best = (thick, ch, mask)
        if thick >= 0.08:
            break
    if best is None:
        raise ValueError("Tidak ada huruf besar yang bisa digambar dengan font ini.")
    return best[1], best[2]


# --------------------------------------------------------------------------
# Render
# --------------------------------------------------------------------------
def _mix(bg, fg, t):
    return tuple(int(round(b + (f - b) * t)) for b, f in zip(bg, fg, strict=True))


def render_glyphfill(opts, theme, picker, get_font, rng, prog, ext, allowed, S):
    """Gambar S x S (RGB). `ext` (Extent) diisi dengan jangkauan huruf besar untuk zona aman."""
    c = S / 2
    min_sz = opts.min_size or DEFAULT_MIN
    max_sz = max(min_sz, opts.fill_max)
    if opts.shape:  # bentuk ikon menggantikan huruf besar (big_char diabaikan)
        prog(0.0, "Menggambar bentuk ikon")
        big = render_shape_mask(resolve_shape(opts), S, SPAN)
    else:
        prog(0.0, "Memilih huruf besar")
        _, big = choose_big(opts, picker, allowed, get_font, min_sz, S)

    ys, xs = np.nonzero(big)
    ext.half = max(ext.half, float(max(np.abs(xs + 0.5 - c).max(), np.abs(ys + 0.5 - c).max())))
    ext.radius = max(ext.radius, float(np.hypot(xs + 0.5 - c, ys + 0.5 - c).max()))

    region = _erode_n(big, EDGE)  # pengisi hanya boleh berada di sini
    inside = np.flatnonzero(region.ravel())
    if inside.size == 0:
        raise ValueError("Cetakan terlalu tipis untuk diisi.")
    prog(0.05, "Menghitung kedalaman goresan")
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
        """Tempel satu huruf bila seluruh tintanya di dalam bentuk dan tidak menimpa; level 0..1 = kedalaman."""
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
        occ[y0 : y0 + box, x0 : x0 + box] |= _dilate(a)  # satu piksel jarak antar pengisi
        if opts.fill_size == "depth":
            bright = 0.45 + 0.55 * min(1.0, level) * rng.uniform(0.85, 1.0)
        else:
            bright = rng.uniform(0.55, 1.0)
        base = theme.accent if rng.random() < opts.fill_accent else fill_col
        img.paste(_mix(bg, base, min(1.0, bright)), (x0, y0), m)
        return True

    placed = _fill_area(opts, inside, depth, min_sz, max_sz, rng, paste, prog, occ, S)

    prog(1.0, f"Selesai: {placed} karakter")
    return img


def _fill_area(opts, inside, depth, min_sz, max_sz, rng, paste, prog, occ, S):
    """Titik acak di dalam huruf, ukuran besar dicoba lebih dulu."""
    # kandidat: titik acak di dalam huruf + ukurannya; yang besar dicoba lebih dulu agar celah terisi yang kecil
    cands = []
    for i in range(opts.fill_attempts):
        y, x = divmod(int(inside[rng.randrange(inside.size)]), S)
        d = int(depth[y, x])
        if opts.fill_size == "depth":
            sz = int(d * 2 * rng.uniform(0.75, 1.05))
        else:
            sz = rng.randint(min_sz, max_sz)
        sz = max(min_sz, min(max_sz, sz))
        if d < 0.35 * sz:  # terlalu dekat tepi untuk ukuran ini
            continue
        cands.append((-sz, i, x, y, d))
    cands.sort()

    placed = 0
    total = max(1, len(cands))
    for n, (neg, _, x, y, d) in enumerate(cands):
        if n % 2000 == 0:
            prog(0.1 + 0.9 * n / total, f"Mengisi: {placed} karakter")
        if not occ[y, x] and paste(x, y, -neg, d / (max_sz / 2)):
            placed += 1
    return placed
