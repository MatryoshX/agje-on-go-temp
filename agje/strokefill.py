"""Penempatan pengisi mengikuti goresan (CP6).

single: satu deret di garis tengah, ukuran mengikuti tebal goresan. lanes: beberapa lajur sejajar.
`paste` (dari glyphfill) menolak huruf yang keluar dari bentuk atau menimpa huruf lain.
"""

import math

STROKE_LAYOUTS = ("single", "lanes")
STROKE_ORIENTS = ("rotate", "upright")
SINGLE_MAX = 140  # batas ukuran huruf pada satu deret
TANGENT = 8  # setengah jendela (piksel jalur) untuk menghitung arah goresan


def _direction(path, i):
    """Vektor satuan arah jalur di titik i dan sudutnya (derajat, -60..120 agar huruf tidak terbalik)."""
    a, b = path[max(0, i - TANGENT)], path[min(len(path) - 1, i + TANGENT)]
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    deg = math.degrees(math.atan2(dy, dx))
    if deg > 120:
        deg -= 180
    elif deg <= -60:
        deg += 180
    return dx / n, dy / n, deg


def _lane_offsets(half, pitch):
    yield 0.0
    k = 1
    while k * pitch < half:
        yield k * pitch
        yield -k * pitch
        k += 1


def fill_strokes(opts, paths, depth, min_sz, max_sz, rng, paste, prog):
    """Kembalikan jumlah huruf yang berhasil ditempatkan."""
    h, w = depth.shape
    lanes = opts.stroke_layout == "lanes"
    base = max(min_sz, round((min_sz + max_sz) / 2))  # ukuran lajur
    top = max(int(depth.max()), 1)
    widest = max((int(depth[y, x]) for p in paths for x, y in p), default=0)
    # tebal khas goresan; di bawah separuhnya dianggap cabang kecil ke sudut huruf (khusus satu deret)
    halves = sorted(int(depth[y, x]) for p in paths for x, y in p)
    thin = halves[len(halves) // 2] * 0.5 if halves else 0
    passes = list(_lane_offsets(widest, base + 1)) if lanes else [0.0]
    placed = 0
    total = max(1, len(passes) * len(paths))
    for li, off in enumerate(passes):  # lajur tengah semua goresan dulu, baru lajur luar
        for pi, path in enumerate(paths):
            prog(0.1 + 0.9 * (li * len(paths) + pi) / total, f"Mengisi: {placed} karakter")
            i = 0
            while i < len(path):
                x, y = path[i]
                half = int(depth[y, x])
                if (off and abs(off) >= half) or (not lanes and half < thin):
                    i += 3
                    continue
                ux, uy, deg = _direction(path, i)
                px, py = int(round(x - uy * off)), int(round(y + ux * off))
                if lanes and opts.fill_size == "depth":
                    sz = round(base * 1.3 * (1.0 - 0.5 * abs(off) / max(half, 1)))
                elif lanes:
                    sz = rng.randint(max(min_sz, round(base * 0.75)), max(min_sz, round(base * 1.15)))
                else:
                    jitter = rng.uniform(0.65, 1.0) if opts.fill_size == "random" else 1.0
                    sz = min(SINGLE_MAX, int(2 * half * jitter))
                sz = max(min_sz, sz)
                angle = deg if opts.stroke_orient == "rotate" else 0.0
                done = 0
                for _ in range(4):  # bila tidak muat, coba lebih kecil
                    if 0 <= px < w and 0 <= py < h and paste(px, py, sz, angle, depth[y, x] / top):
                        done = sz
                        break
                    if sz <= min_sz:
                        break
                    sz = max(min_sz, int(sz * 0.82))
                placed += bool(done)
                i += max(3, int(done * 0.95)) if done else 4
    return placed
