"""Tes glyphfill (CP5): python -m unittest discover -s tests -v"""

import os
import shlex
import sys
import unittest
from unittest import mock

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agje import core, fonts, glyphfill
from agje.cli import build_parser, options_from_args, to_cli

S = core.S


def _have_font():
    try:
        fonts.default_font()
        return True
    except RuntimeError:
        return False


def quick(**kw):
    """Opsi glyphfill yang cepat dirender (percobaan sedikit)."""
    o = core.Options()
    o.mode = "glyphfill"
    o.fill_attempts = 12000
    for k, v in kw.items():
        setattr(o, k, v)
    return o


def big_mask(ch):
    path, index = fonts.default_font()
    return glyphfill.render_big_mask(ch, core.FontCache(path, index), S)


class ShapeOpsTests(unittest.TestCase):
    def test_erode_dilate_depth(self):
        b = np.zeros((20, 20), bool)
        b[5:15, 5:15] = True  # persegi 10 x 10
        self.assertEqual(glyphfill._erode(b).sum(), 64)  # 8 x 8
        self.assertEqual(glyphfill._dilate(b).sum(), 144)  # 12 x 12
        d = glyphfill.depth_map(b, 10)
        self.assertEqual(d.max(), 5)
        self.assertEqual(d[5, 5], 1)  # piksel di tepi
        self.assertEqual(d[0, 0], 0)  # di luar bentuk
        self.assertEqual(glyphfill.depth_map(b, 2).max(), 3)  # dipotong pada limit

    def test_erode_at_canvas_edge(self):
        b = np.ones((6, 6), bool)  # menyentuh tepi kanvas: tepi dianggap kosong
        self.assertEqual(glyphfill._erode(b).sum(), 16)


@unittest.skipUnless(_have_font(), "tidak ada font Jepang")
class BigGlyphTests(unittest.TestCase):
    def test_centered_and_sized(self):
        for ch in "愛あア":
            m = big_mask(ch)
            ys, xs = np.nonzero(m)
            side = max(xs.max() - xs.min() + 1, ys.max() - ys.min() + 1)
            self.assertLessEqual(abs(side - glyphfill.SPAN * S), 3, ch)
            self.assertLessEqual(abs((xs.max() + xs.min() + 1) / 2 - S / 2), 3, ch)
            self.assertLessEqual(abs((ys.max() + ys.min() + 1) / 2 - S / 2), 3, ch)

    def test_char_missing_in_font_is_rejected(self):
        with self.assertRaises(ValueError):
            core.render(quick(big_char="\ue000"))


@unittest.skipUnless(_have_font(), "tidak ada font Jepang")
class RenderTests(unittest.TestCase):
    def test_fill_stays_inside_big_glyph(self):
        # Tiap piksel yang berbeda dari latar harus berada di dalam huruf besar (dilebihkan 1 px untuk tepi antialias).
        for fs in glyphfill.FILL_SIZES:
            for ch in ("愛", "ほ"):
                o = quick(big_char=ch, fill_size=fs, seed=4)
                img = np.asarray(core.render(o).convert("RGB")).astype(int)
                differs = (np.abs(img - np.array(o.theme.bg)).sum(axis=2)) > 0
                allowed = glyphfill._dilate(big_mask(ch))
                self.assertFalse((differs & ~allowed).any(), (fs, ch))
                self.assertTrue(differs.sum() > 5000, (fs, ch))

    def test_fillers_do_not_overlap(self):
        # Direkam lewat paste: tinta (alfa > 100) tiap pengisi tidak boleh menimpa tinta pengisi lain.
        seen = np.zeros((S, S), int)
        orig = Image.Image.paste

        def spy(img, im, box=None, mask=None):
            if mask is not None:
                a = np.asarray(mask) > 100
                seen[box[1] : box[1] + a.shape[0], box[0] : box[0] + a.shape[1]] += a
            return orig(img, im, box, mask)

        for fs in glyphfill.FILL_SIZES:
            seen[:] = 0
            with mock.patch.object(Image.Image, "paste", spy):
                core.render(quick(big_char="愛", seed=6, fill_size=fs))
            self.assertGreater(seen.sum(), 5000, fs)
            self.assertEqual(seen.max(), 1, fs)

    def test_big_glyph_is_readable(self):
        # Sebagian besar bentuk huruf harus terisi (jauh lebih terang daripada bayangan redupnya).
        o = quick(big_char="愛", seed=2)
        img = np.asarray(core.render(o).convert("L")).astype(int)
        m = big_mask("愛")
        under = int(round(np.asarray(core.render(o).convert("L"))[m].min()))
        lit = (img[m] > under + 40).mean()
        self.assertGreater(lit, 0.25)

    def test_deterministic_per_seed(self):
        a = core.render(quick(big_char="愛", seed=7)).tobytes()
        b = core.render(quick(big_char="愛", seed=7)).tobytes()
        c = core.render(quick(big_char="愛", seed=8)).tobytes()
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_random_big_char_deterministic(self):
        a = core.render(quick(seed=11)).tobytes()
        self.assertEqual(a, core.render(quick(seed=11)).tobytes())

    def test_depth_mode_differs_from_random(self):
        a = core.render(quick(big_char="愛", seed=3, fill_size="random")).tobytes()
        b = core.render(quick(big_char="愛", seed=3, fill_size="depth")).tobytes()
        self.assertNotEqual(a, b)

    def test_accent_options_use_accent_color(self):
        base = quick(big_char="愛", seed=5)
        acc = tuple(base.theme.accent)

        def count(o):
            arr = np.asarray(core.render(o).convert("RGB")).astype(int)
            return int((np.abs(arr - np.array(acc)).sum(axis=2) < 6).sum())

        self.assertEqual(count(base), 0)  # aksen mati: tidak ada piksel berwarna aksen penuh
        outline = quick(big_char="愛", seed=5, outline_accent=True)
        self.assertGreater(count(outline), 2000)  # garis tepi
        fills = quick(big_char="愛", seed=5, fill_accent=0.4)
        self.assertGreater(count(fills), 300)  # sebagian pengisi

    def test_safe_zone_respected(self):
        o = quick(big_char="和", seed=1, safe_zone="circle")
        img = np.asarray(core.render(o).convert("RGB")).astype(int)
        differs = (np.abs(img - np.array(o.theme.bg)).sum(axis=2)) > 0
        yy, xx = np.mgrid[0:S, 0:S]
        outside = np.hypot(xx + 0.5 - S / 2, yy + 0.5 - S / 2) > core.safe_zone_px(o)
        self.assertFalse((differs & outside).any())

    def test_circle_output_is_rgba(self):
        self.assertEqual(core.render(quick(big_char="愛", circle=True)).mode, "RGBA")

    def test_validation(self):
        for kw in ({"fill_size": "x"}, {"fill_accent": 0.9}, {"fill_max": 3}):
            with self.assertRaises(ValueError):
                core.render(quick(**kw))


class OptionsAndCliTests(unittest.TestCase):
    def test_old_preset_gets_defaults(self):
        o = core.Options.from_dict({"mode": "vortex", "seed": 3})  # preset sebelum CP5
        d = core.Options()
        self.assertEqual(
            (o.big_char, o.fill_size, o.fill_max, o.fill_accent), (d.big_char, d.fill_size, d.fill_max, d.fill_accent)
        )

    def test_preset_roundtrip(self):
        o = quick(big_char="和", fill_size="depth", fill_accent=0.2, outline_accent=True, fill_max=50)
        self.assertEqual(core.Options.from_dict(o.to_dict()).to_dict(), o.to_dict())

    def test_cli_roundtrip(self):
        o = quick(big_char="和", fill_size="depth", fill_accent=0.15, outline_accent=True, fill_max=40, seed=9)
        args = build_parser().parse_args(shlex.split(to_cli(o))[2:])
        o2 = options_from_args(args, "glyphfill")
        for k in ("big_char", "fill_size", "fill_max", "fill_attempts", "fill_accent", "outline_accent", "seed"):
            self.assertEqual(getattr(o, k), getattr(o2, k), k)

    def test_cli_rejects_bad_fill_size(self):
        with self.assertRaises(SystemExit):
            build_parser().parse_args(["glyphfill", "--fill-size", "x"])

    def test_other_modes_unchanged_by_new_options(self):
        # opsi glyphfill tidak boleh memengaruhi perintah CLI mode lain
        self.assertNotIn("--fill", to_cli(core.Options()))


if __name__ == "__main__":
    unittest.main()
