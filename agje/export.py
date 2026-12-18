"""Ekspor (CP7): latar transparan dari dua render dan penyimpanan dengan ukuran pilihan.

Modul ini hanya mengolah gambar dan berkas; tidak tahu apa pun tentang GUI atau CLI.
"""

import os

import numpy as np
from PIL import Image

EXPORT_SIZES = (1024, 512, 400)  # sisi PNG hasil (px); 1024 = ukuran render asli


def validate_size(size):
    if size not in EXPORT_SIZES:
        raise ValueError(f"Ukuran ekspor harus salah satu dari {', '.join(map(str, EXPORT_SIZES))}, bukan {size!r}.")


def alpha_from_pair(on_black, on_white):
    """Gambar RGBA dari dua render identik yang hanya berbeda warna latarnya (hitam dan putih).

    Piksel = a*C + (1-a)*latar, jadi (putih - hitam) = (1-a)*255 pada tiap kanal; dari situ alfa = 1 - selisih/255
    dan warna asli C = piksel-di-latar-hitam / a. Berlaku untuk tepi huruf yang mulus (antialias) dan bagian
    yang setengah tembus, bukan hanya piksel utuh.
    """
    b = np.asarray(on_black.convert("RGB"), np.float32)
    w = np.asarray(on_white.convert("RGB"), np.float32)
    if b.shape != w.shape:
        raise ValueError("Kedua render harus berukuran sama.")
    alpha = np.clip(1.0 - (w - b).mean(axis=2) / 255.0, 0.0, 1.0)
    visible = alpha >= 0.5 / 255
    color = np.where(visible[:, :, None], b / np.maximum(alpha, 1e-3)[:, :, None], 0.0)
    out = np.dstack([np.clip(color, 0, 255), alpha * 255.0])
    return Image.fromarray(np.rint(out).astype(np.uint8), "RGBA")


def export_image(img, size):
    """Perkecil hasil 1024 px ke ukuran pilihan (LANCZOS). Pillow memperkecil RGBA sebagai alfa-terkali,
    jadi tepi transparan tidak berpinggiran gelap atau terang (dijaga tes)."""
    validate_size(size)
    if img.size == (size, size):
        return img
    return img.resize((size, size), Image.LANCZOS)


def sized_paths(path):
    """Nama berkas untuk 'simpan semua ukuran': hasil.png -> hasil_1024.png, hasil_512.png, hasil_400.png."""
    stem, _ = os.path.splitext(path)
    return {size: f"{stem}_{size}.png" for size in EXPORT_SIZES}


def save_png(img, path, size=1024):
    validate_size(size)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    export_image(img, size).save(path, optimize=True)
    return path


def save_all(img, path):
    """Simpan ketiga ukuran dari satu hasil render. Kembalikan daftar berkas yang ditulis."""
    return [save_png(img, p, size) for size, p in sized_paths(path).items()]
