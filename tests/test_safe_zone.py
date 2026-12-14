"""Tes zona aman (CP4): python -m unittest discover -s tests -v"""

import os
import shlex
import sys
import unittest
from unittest import mock

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agje import core, fonts
from agje.cli import build_parser, options_from_args, to_cli

S = core.S


def _have_font():
    try:
        fonts.default_font()
        return True
    except RuntimeError:
        return False


def outside_zone_mask(opts):
    """Piksel yang sepenuhnya di luar zona aman (persegi atau bulat) untuk opsi ini."""
    zone = core.safe_zone_px(opts)
    yy, xx = np.mgrid[0:S, 0:S]
    if opts.safe_zone == "square":
        inset = S / 2 - zone
        return (xx + 1 <= inset) | (xx >= S - inset) | (yy + 1 <= inset) | (yy >= S - inset)
    return np.hypot(xx + 0.5 - S / 2, yy + 0.5 - S / 2) > zone


def content_mask(img, opts):
    """Piksel yang berbeda dari warna latar tema (selisih sekecil apa pun dihitung)."""
    arr = np.asarray(img.convert("RGB")).astype(int)
    return np.abs(arr - np.array(opts.theme.bg)).sum(axis=2) > 0


class ZoneGeometryTests(unittest.TestCase):
    def test_default_margins(self):
        self.assertEqual(core.safe_margin_percent(core.Options(safe_zone="square")), 8.0)
        self.assertEqual(core.safe_margin_percent(core.Options(safe_zone="circle")), 6.0)
        self.assertEqual(core.safe_margin_percent(core.Options(safe_zone="circle", safe_margin=10)), 10.0)

    def test_zone_size(self):
        self.assertIsNone(core.safe_zone_px(core.Options()))
        self.assertAlmostEqual(core.safe_zone_px(core.Options(safe_zone="square")), S * 0.42)
        self.assertAlmostEqual(core.safe_zone_px(core.Options(safe_zone="circle")), S * 0.44)
        self.assertAlmostEqual(core.safe_zone_px(core.Options(safe_zone="circle", safe_margin=0)), S / 2)

    def test_validation(self):
        for bad in (
            core.Options(safe_zone="hexagon"),
            core.Options(safe_zone="square", safe_margin=-1),
            core.Options(safe_zone="circle", safe_margin=31),
        ):
            with self.assertRaises(ValueError):
                core.validate_safe_zone(bad)
            with self.assertRaises(ValueError):
                core.render(bad)  # gagal sebelum font dibuka
        core.validate_safe_zone(core.Options())  # mati: margin tidak diperiksa

    def test_extent(self):
        e = core.Extent()
        e.add_box(core.CX + 100, core.CY, 10)
        self.assertEqual(e.half, 110)
        e.add_disc(core.CX, core.CY - 300, 20)
        self.assertEqual(e.half, 320)
        self.assertAlmostEqual(e.radius, 320)

    def test_old_preset_has_zone_off(self):
        o = core.Options.from_dict({"mode": "vortex", "seed": 2})  # preset lama tanpa bidang zona aman
        self.assertEqual((o.safe_zone, o.safe_margin), ("off", None))
        o2 = core.Options.from_dict(core.Options(safe_zone="circle", safe_margin=7.5).to_dict())
        self.assertEqual((o2.safe_zone, o2.safe_margin), ("circle", 7.5))


class FitTests(unittest.TestCase):
    """fit_to_zone diuji tanpa font: gambar buatan dengan kotak yang memenuhi kanvas."""

    def _full_image(self, opts):
        img = Image.new("RGB", (S, S), tuple(opts.theme.bg))
        img.paste((255, 255, 255), (0, 0, S, S))
        return img

    def test_shrinks_when_content_exceeds_zone(self):
        for shape in ("square", "circle"):
            o = core.Options(safe_zone=shape)
            ext = core.Extent()
            ext.add_box(core.CX, core.CY, S / 2)  # isi memenuhi kanvas
            out = core.fit_to_zone(self._full_image(o), o, ext)
            self.assertEqual(out.size, (S, S))
            self.assertFalse((content_mask(out, o) & outside_zone_mask(o)).any(), shape)
            self.assertTrue(content_mask(out, o).any())

    def test_never_enlarges(self):
        o = core.Options(safe_zone="square")
        ext = core.Extent()
        ext.add_box(core.CX, core.CY, 100)  # isi kecil, sudah di dalam zona
        img = self._full_image(o)
        self.assertIs(core.fit_to_zone(img, o, ext), img)

    def test_empty_extent_is_untouched(self):
        o = core.Options(safe_zone="circle")
        img = self._full_image(o)
        self.assertIs(core.fit_to_zone(img, o, core.Extent()), img)


@unittest.skipUnless(_have_font(), "tidak ada font Jepang di sistem")
class RenderSafeZoneTests(unittest.TestCase):
    CASES = (
        ("eye", {"density": 30000}),
        ("eye", {"density": 30000, "bg_chars": True}),
        ("vortex", {}),
        ("vortex", {"outer_radius": 760, "upright": True}),
    )

    def test_no_content_outside_zone(self):
        for mode, extra in self.CASES:
            for shape in ("square", "circle"):
                for margin in (None, 15.0):
                    o = core.Options(mode=mode, safe_zone=shape, safe_margin=margin, **extra)
                    img = core.render(o)
                    content = content_mask(img, o)
                    label = f"{mode} {extra} {shape} margin={margin}"
                    self.assertTrue(content.sum() > 500, f"gambar hampir kosong: {label}")
                    self.assertFalse((content & outside_zone_mask(o)).any(), label)

    def _extent_of(self, opts):
        """Render lalu kembalikan objek Extent yang dipakai (dimata-matai)."""
        made = []

        class Spy(core.Extent):
            def __init__(self):
                super().__init__()
                made.append(self)

        with mock.patch.object(core, "Extent", Spy):
            core.render(opts)
        return made[-1]

    def test_vortex_drops_characters_touching_canvas_edge(self):
        """Mode zona aman tidak memotong huruf di tepi kanvas; tanpa zona aman, vortex bawaan memang memotong."""
        safe = self._extent_of(core.Options(mode="vortex", safe_zone="circle"))
        self.assertGreater(safe.radius, 300)
        self.assertLessEqual(safe.radius, S / 2)
        off = self._extent_of(core.Options(mode="vortex"))
        self.assertGreater(off.radius, S / 2)

    def test_eye_background_field_is_bounded(self):
        """Karakter latar mata dibatasi ke cincin luar, jadi isi tidak mengecil menjadi persegi kecil."""
        o = core.Options(mode="eye", density=30000, bg_chars=True, safe_zone="circle")
        self.assertLessEqual(self._extent_of(o).radius, core.BG_FIELD_RADIUS + 25)
        o.safe_zone = "off"
        self.assertGreater(self._extent_of(o).radius, core.BG_FIELD_RADIUS + 100)

    def test_off_does_not_shrink(self):
        """Tanpa zona aman, vortex tetap menyentuh tepi kanvas seperti sebelum CP4."""
        o = core.Options(mode="vortex")
        content = content_mask(core.render(o), o)
        self.assertTrue(content[:, 0].any() and content[:, -1].any() and content[0, :].any() and content[-1, :].any())

    def test_deterministic(self):
        o = core.Options(mode="vortex", safe_zone="circle", seed=4)
        self.assertEqual(core.render(o).tobytes(), core.render(o.copy()).tobytes())

    def test_circle_crop_combines(self):
        o = core.Options(mode="vortex", safe_zone="circle", circle=True)
        im = core.render(o)
        self.assertEqual((im.size, im.mode), ((S, S), "RGBA"))


class CliSafeZoneTests(unittest.TestCase):
    def _parse(self, argv):
        args = build_parser().parse_args(argv)
        return options_from_args(args, args.cmd)

    def test_flags(self):
        o = self._parse(["vortex", "--safe-zone", "circle", "--safe-margin", "5"])
        self.assertEqual((o.safe_zone, o.safe_margin), ("circle", 5.0))
        o = self._parse(["eye"])
        self.assertEqual((o.safe_zone, o.safe_margin), ("off", None))

    def test_roundtrip_to_cli(self):
        for zone, margin in (("square", None), ("circle", 7.5)):
            o = core.Options(mode="eye", seed=3, safe_zone=zone, safe_margin=margin)
            o2 = self._parse(shlex.split(to_cli(o))[2:])
            self.assertEqual((o2.safe_zone, o2.safe_margin), (zone, margin))
        self.assertNotIn("--safe-zone", to_cli(core.Options()))


if __name__ == "__main__":
    unittest.main()
