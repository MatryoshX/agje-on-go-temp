"""Export: PNG saving at a chosen size, and all sizes at once plus an .ico.

This module only handles images and files; it knows nothing about the GUI or CLI.
"""

import os

import numpy as np
from PIL import Image

EXPORT_SIZES = (16, 24, 32, 48, 64, 128, 256, 400, 512, 1024)  # output PNG side (px); 1024 = native render size
ICO_MAX = 256  # the .ico format holds no sizes above 256 px

SHARPEN_AMOUNT = 0.8  # unsharp mask strength after shrinking
SHARPEN_SIGMA = 0.6  # unsharp mask blur radius (px of the small image)


def validate_size(size):
    if size not in EXPORT_SIZES:
        raise ValueError(f"Export size must be one of {', '.join(map(str, EXPORT_SIZES))}, bukan {size!r}.")


def _to_linear(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def _to_srgb(x):
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)


def _is_dark(rgb):
    """True if the background, taken from the outermost pixel ring, is dark."""
    ring = np.concatenate([rgb[0], rgb[-1], rgb[1:-1, 0], rgb[1:-1, -1]])
    return np.median(ring @ (0.299, 0.587, 0.114)) < 0.5


def _resize_plane(plane, size):
    return np.asarray(Image.fromarray(plane.astype(np.float32)).resize((size, size), Image.LANCZOS))


def _blur(plane):
    """Separable Gaussian blur of a 2-D float array, edges repeated."""
    reach = 2
    kernel = np.exp(-0.5 * (np.arange(-reach, reach + 1) / SHARPEN_SIGMA) ** 2)
    kernel /= kernel.sum()
    for axis in (0, 1):
        pad = [(reach, reach) if a == axis else (0, 0) for a in (0, 1)]
        padded = np.pad(plane, pad, mode="edge")
        plane = sum(k * np.take(padded, range(i, i + plane.shape[axis]), axis) for i, k in enumerate(kernel))
    return plane


def export_image(img, size):
    """Shrink the 1024 px render to `size` and sharpen it. 1024 is returned unchanged.

    On a dark background the pixels are mixed in linear light, so thin light characters keep their
    brightness. On a light background that would wash dark ink out, so they are mixed as stored.
    Colors are weighted by alpha in both steps, so circle crop edges get no dark or light rim.
    """
    validate_size(size)
    if img.size == (size, size):
        return img
    data = np.asarray(img.convert("RGBA"), np.float32) / 255
    rgb, alpha = data[..., :3], data[..., 3]
    linear = _is_dark(rgb)
    if linear:
        rgb = _to_linear(rgb)
    raw_alpha = _resize_plane(alpha, size)
    # Divide by the unclipped alpha: color and alpha ring alike, so their ratio stays the true color.
    visible = raw_alpha >= 0.5 / 255  # anything that rounds to a non-zero alpha
    color = np.stack([_resize_plane(rgb[..., i] * alpha, size) for i in range(3)], axis=2)
    color = np.where(visible[..., None], color / np.where(visible, raw_alpha, 1)[..., None], 0)
    small_alpha = np.clip(raw_alpha, 0, 1)
    color = np.clip(color, 0, 1)
    if linear:
        color = _to_srgb(color)
    weight = np.where(visible, small_alpha, 0)
    spread = np.maximum(_blur(weight), 1e-6)
    around = np.stack([_blur(color[..., i] * weight) / spread for i in range(3)], axis=2)
    color = np.clip(color + SHARPEN_AMOUNT * (color - around), 0, 1)
    out = Image.fromarray(np.rint(color * 255).astype(np.uint8), "RGB")
    if img.mode == "RGBA":
        out.putalpha(Image.fromarray(np.rint(small_alpha * 255).astype(np.uint8)))
    return out


def sized_paths(path):
    """File names for "all sizes": result.png -> result_16.png ... result_1024.png and result.ico."""
    stem, _ = os.path.splitext(path)
    return {size: f"{stem}_{size}.png" for size in EXPORT_SIZES}, f"{stem}.ico"


def save_png(img, path, size=1024):
    validate_size(size)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    export_image(img, size).save(path, optimize=True)
    return path


def save_all(img, path):
    """Write a PNG for each size in EXPORT_SIZES and one .ico with all sizes up to ICO_MAX.

    Each size is made directly from the 1024 px render (not chained), and the .ico frames use those
    images as they are (Pillow does not resize again). Returns the files written.
    """
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    pngs, ico = sized_paths(path)
    frames = {size: export_image(img, size) for size in EXPORT_SIZES}
    for size, p in pngs.items():
        frames[size].save(p, optimize=True)
    small = [frames[size].convert("RGBA") for size in EXPORT_SIZES if size <= ICO_MAX]
    small[-1].save(ico, format="ICO", sizes=[f.size for f in small], append_images=small[:-1])
    return [*pngs.values(), ico]
