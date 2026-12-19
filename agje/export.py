"""Ekspor: penyimpanan PNG dengan ukuran pilihan (1024, 512, 400).

Modul ini hanya mengolah gambar dan berkas; tidak tahu apa pun tentang GUI atau CLI.
"""

import os

from PIL import Image

EXPORT_SIZES = (1024, 512, 400)  # sisi PNG hasil (px); 1024 = ukuran render asli


def validate_size(size):
    if size not in EXPORT_SIZES:
        raise ValueError(f"Ukuran ekspor harus salah satu dari {', '.join(map(str, EXPORT_SIZES))}, bukan {size!r}.")


def export_image(img, size):
    """Perkecil hasil 1024 px ke ukuran pilihan (LANCZOS). Pillow memperkecil RGBA sebagai alfa-terkali,
    jadi tepi potong bulat tidak berpinggiran gelap atau terang (dijaga tes)."""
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
