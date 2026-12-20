"""Ekspor: penyimpanan PNG dengan ukuran pilihan (1024, 512, 400) dan set logo aplikasi (PNG 16 sampai 1024 + .ico).

Modul ini hanya mengolah gambar dan berkas; tidak tahu apa pun tentang GUI atau CLI.
"""

import os

from PIL import Image

EXPORT_SIZES = (1024, 512, 400)  # sisi PNG hasil (px); 1024 = ukuran render asli
LOGO_SIZES = (16, 24, 32, 48, 64, 128, 256, 512, 1024)  # set logo aplikasi (CP11)
ICO_MAX = 256  # format .ico tidak memuat ukuran di atas 256 px


def validate_size(size):
    if size not in EXPORT_SIZES:
        raise ValueError(f"Ukuran ekspor harus salah satu dari {', '.join(map(str, EXPORT_SIZES))}, bukan {size!r}.")


def export_image(img, size):
    """Perkecil hasil 1024 px ke ukuran pilihan (LANCZOS). Pillow memperkecil RGBA sebagai alfa-terkali,
    jadi tepi potong bulat tidak berpinggiran gelap atau terang (dijaga tes)."""
    validate_size(size)
    return export_image_any(img, size)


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


def logo_paths(path):
    """Nama berkas set logo: hasil.png -> hasil_16.png ... hasil_1024.png dan hasil.ico."""
    stem, _ = os.path.splitext(path)
    return {size: f"{stem}_{size}.png" for size in LOGO_SIZES}, f"{stem}.ico"


def save_logo_set(img, path):
    """Tulis PNG tiap ukuran di LOGO_SIZES dan satu .ico berisi semua ukuran sampai ICO_MAX.

    Tiap ukuran diperkecil langsung dari render 1024 px (LANCZOS), bukan berantai, dan bingkai .ico memakai
    gambar itu apa adanya (Pillow tidak mengecilkan ulang). Kembalikan daftar berkas yang ditulis.
    """
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    pngs, ico = logo_paths(path)
    frames = {size: export_image_any(img, size) for size in LOGO_SIZES}
    written = []
    for size, p in pngs.items():
        frames[size].save(p, optimize=True)
        written.append(p)
    small = [size for size in LOGO_SIZES if size <= ICO_MAX]
    ico_frames = [frames[size].convert("RGBA") for size in small]
    ico_frames[-1].save(ico, format="ICO", sizes=[(s, s) for s in small], append_images=ico_frames[:-1])
    written.append(ico)
    return written


def export_image_any(img, size):
    """Seperti export_image tetapi untuk ukuran apa pun (dipakai set logo)."""
    if img.size == (size, size):
        return img
    return img.resize((size, size), Image.LANCZOS)
