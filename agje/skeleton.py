"""Garis tengah goresan (CP6): penipisan bentuk huruf dan penelusurannya menjadi jalur.

Backend "a": algoritma Zhang-Suen sendiri (numpy). Backend "b": `scikit-image` metode Lee (ekstra opsional;
metode bawaannya untuk 2D juga Zhang, jadi tidak akan berbeda dari A).
"""

import importlib.util

import numpy as np

BACKENDS = ("a", "b")
MIN_PATH = 4  # jalur lebih pendek dari ini (px) diabaikan
INSTALL_HINT = "pip install -r requirements-extra.txt"
# 8 tetangga searah jarum jam mulai dari atas: P2..P9 pada Zhang-Suen
RING = ((-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1))


def has_skimage():
    return importlib.util.find_spec("skimage") is not None


def thin_zhang_suen(mask):
    """Tipiskan topeng boolean menjadi garis selebar satu piksel. Hanya piksel isi yang diperiksa tiap putaran."""
    img = np.pad(mask.astype(np.uint8), 1)
    ys, xs = np.nonzero(img)
    changed = True
    while changed:
        changed = False
        for step in (0, 1):
            p = [img[ys + dy, xs + dx] for dy, dx in RING]
            count = sum(p)
            turns = sum(((p[i] == 0) & (p[(i + 1) % 8] == 1)).astype(np.uint8) for i in range(8))
            n, e, s, w = p[0], p[2], p[4], p[6]
            if step == 0:
                side = ((n & e & s) == 0) & ((e & s & w) == 0)
            else:
                side = ((n & e & w) == 0) & ((n & s & w) == 0)
            drop = (count >= 2) & (count <= 6) & (turns == 1) & side
            if drop.any():
                img[ys[drop], xs[drop]] = 0
                ys, xs = ys[~drop], xs[~drop]
                changed = True
    return img[1:-1, 1:-1].astype(bool)


def skeletonize(mask, backend="a"):
    if backend == "a":
        return thin_zhang_suen(mask)
    if backend != "b":
        raise ValueError(f"Backend penipisan tidak dikenal: {backend!r}. Pilihan: {', '.join(BACKENDS)}")
    if not has_skimage():
        raise ValueError(f"Backend B butuh scikit-image. Pasang dengan: {INSTALL_HINT}")
    from skimage.morphology import skeletonize as sk_skeletonize

    return sk_skeletonize(mask, method="lee") > 0


def trace_paths(skel):
    """Ubah garis satu piksel menjadi daftar jalur [(x, y), ...], terpanjang lebih dulu.

    Tiap piksel dipakai sekali. Di persimpangan jalur memilih tetangga yang paling lurus.
    """
    ys, xs = np.nonzero(skel)
    left = set(zip(xs.tolist(), ys.tolist(), strict=True))

    def neighbours(p):
        return [(p[0] + dx, p[1] + dy) for dy, dx in RING if (p[0] + dx, p[1] + dy) in left]

    # mulai dari ujung garis (tetangga paling sedikit), sisanya (lingkaran tertutup) belakangan
    order = sorted(left, key=lambda p: (len(neighbours(p)), p[1], p[0]))
    paths = []
    for start in order:
        if start not in left:
            continue
        left.remove(start)
        path = [start]
        while True:
            cur = path[-1]
            near = neighbours(cur)
            if not near:
                break
            back = path[-6] if len(path) >= 6 else path[0]
            hx, hy = cur[0] - back[0], cur[1] - back[1]

            def score(q, cur=cur, hx=hx, hy=hy):
                dx, dy = q[0] - cur[0], q[1] - cur[1]
                return ((dx * hx + dy * hy) / (dx * dx + dy * dy) ** 0.5, -(abs(dx) + abs(dy)))

            nxt = max(near, key=score)
            left.remove(nxt)
            path.append(nxt)
        if len(path) >= MIN_PATH:
            paths.append(path)
    paths.sort(key=len, reverse=True)
    return paths
