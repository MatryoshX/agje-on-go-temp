"""Tes mode ikuti goresan (CP6). Yang diuji sifat hasilnya, bukan kesamaan piksel."""

import os
import shlex
import sys
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agje import core, fonts, glyphfill, skeleton
from agje.cli import build_parser, options_from_args, to_cli


def _have_font():
    try:
        fonts.default_font()
        return True
    except RuntimeError:
        return False


BACKENDS = ["a"] + (["b"] if skeleton.has_skimage() else [])


def shape():
    """Huruf L tebal plus satu kotak terpisah: dua komponen."""
    m = np.zeros((120, 160), bool)
    m[10:100, 10:34] = True
    m[76:100, 10:100] = True
    m[20:44, 120:150] = True
    return m


def components(b):
    left = set(zip(*np.nonzero(b), strict=True))
    n = 0
    while left:
        n += 1
        todo = [left.pop()]
        while todo:
            y, x = todo.pop()
            for dy, dx in skeleton.RING:
                if (y + dy, x + dx) in left:
                    left.remove((y + dy, x + dx))
                    todo.append((y + dy, x + dx))
    return n


class SkeletonTest(unittest.TestCase):
    def test_inside_thin_and_connected(self):
        m = shape()
        for backend in BACKENDS:
            with self.subTest(backend=backend):
                s = skeleton.skeletonize(m, backend)
                self.assertFalse((s & ~m).any())
                self.assertEqual(components(s), 2)
                self.assertFalse((s[:-1, :-1] & s[1:, :-1] & s[:-1, 1:] & s[1:, 1:]).any())

    def test_trace_uses_each_pixel_once(self):
        s = skeleton.skeletonize(shape(), "a")
        pts = [p for path in skeleton.trace_paths(s) for p in path]
        self.assertEqual(len(pts), len(set(pts)))
        self.assertTrue(all(s[y, x] for x, y in pts))
        self.assertGreater(len(pts), 0.9 * s.sum())

    def test_missing_skimage_has_clear_message(self):
        with mock.patch.object(skeleton, "has_skimage", return_value=False):
            with self.assertRaisesRegex(ValueError, "requirements-extra"):
                skeleton.skeletonize(shape(), "b")


@unittest.skipUnless(_have_font(), "tidak ada font Jepang")
class StrokeRenderTest(unittest.TestCase):
    def opts(self, **kw):
        base = dict(mode="glyphfill", fill_mode="stroke", big_char="十")
        return core.Options.from_dict({**base, **kw})

    def test_every_combination_stays_inside_glyph(self):
        o = self.opts()
        path, index = fonts.default_font()
        mask = glyphfill.render_big_mask("愛", core.FontCache(path, index), core.S)
        bg = np.array(o.theme.bg)
        underlay = np.array(glyphfill._mix(tuple(o.theme.bg), tuple(o.theme.sclera), glyphfill.UNDERLAY))
        for layout in ("single", "lanes"):
            for orient in ("rotate", "upright"):
                for backend in BACKENDS:
                    with self.subTest(layout=layout, orient=orient, backend=backend):
                        stats = {}
                        o = self.opts(big_char="愛", stroke_layout=layout, stroke_orient=orient, skeleton=backend)
                        a = np.asarray(core.render(o, stats=stats)).astype(int)
                        expected = np.where(mask[..., None], underlay, bg)
                        stray = (np.abs(a - expected).sum(axis=2) > 0) & ~mask
                        self.assertEqual(int(stray.sum()), 0)
                        self.assertGreater(stats["placed"], 3)

    def test_same_seed_same_image(self):
        o = self.opts(stroke_layout="lanes")
        self.assertEqual(core.render(o).tobytes(), core.render(o).tobytes())

    def test_invalid_choice_rejected(self):
        with self.assertRaises(ValueError):
            core.render(self.opts(stroke_layout="x"))

    def test_cli_roundtrip_and_old_preset(self):
        o = self.opts(stroke_layout="lanes", stroke_orient="upright", skeleton="b")
        args = build_parser().parse_args(shlex.split(to_cli(o))[2:])
        back = options_from_args(args, "glyphfill")
        for name in ("fill_mode", "stroke_layout", "stroke_orient", "skeleton"):
            self.assertEqual(getattr(back, name), getattr(o, name))
        self.assertEqual(core.Options.from_dict({"mode": "glyphfill"}).fill_mode, "area")

    @unittest.skipUnless(skeleton.has_skimage(), "scikit-image tidak terpasang")
    def test_compare_returns_both(self):
        results = core.compare_backends(self.opts())
        self.assertEqual([r[0] for r in results], ["a", "b"])


if __name__ == "__main__":
    unittest.main()
