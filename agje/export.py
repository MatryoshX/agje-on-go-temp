"""Export: PNG saving at a chosen size (1024, 512, 400) and app logo sets (PNG 16 to 1024 + .ico).

This module only handles images and files; it knows nothing about the GUI or CLI.
"""

import os

from PIL import Image

EXPORT_SIZES = (1024, 512, 400)  # output PNG side (px); 1024 = native render size
LOGO_SIZES = (16, 24, 32, 48, 64, 128, 256, 512, 1024)  # app logo set (CP11)
ICO_MAX = 256  # the .ico format holds no sizes above 256 px


def validate_size(size):
    if size not in EXPORT_SIZES:
        raise ValueError(f"Export size must be one of {', '.join(map(str, EXPORT_SIZES))}, bukan {size!r}.")


def export_image(img, size):
    """Resize the 1024 px result to the chosen size (LANCZOS). Pillow resizes RGBA premultiplied,
    so circle crop edges get no dark or light fringe (covered by a test).
    """
    validate_size(size)
    return export_image_any(img, size)


def sized_paths(path):
    """File names for "save all sizes": result.png -> result_1024.png, result_512.png, result_400.png."""
    stem, _ = os.path.splitext(path)
    return {size: f"{stem}_{size}.png" for size in EXPORT_SIZES}


def save_png(img, path, size=1024):
    validate_size(size)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    export_image(img, size).save(path, optimize=True)
    return path


def save_all(img, path):
    """Save all three sizes from one render. Returns the files written."""
    return [save_png(img, p, size) for size, p in sized_paths(path).items()]


def logo_paths(path):
    """Logo set file names: result.png -> result_16.png ... result_1024.png and result.ico."""
    stem, _ = os.path.splitext(path)
    return {size: f"{stem}_{size}.png" for size in LOGO_SIZES}, f"{stem}.ico"


def save_logo_set(img, path):
    """Write a PNG for each size in LOGO_SIZES and one .ico with all sizes up to ICO_MAX.

    Each size is resized directly from the 1024 px render (LANCZOS), not chained, and the .ico frames
    use those images as they are (Pillow does not resize again). Returns the files written.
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
    """Like export_image but for any size (used by logo sets)."""
    if img.size == (size, size):
        return img
    return img.resize((size, size), Image.LANCZOS)
