"""Icon shape tests (CP10): python -m unittest discover -s tests -v"""

import json
import os
import shlex
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from test_safe_zone import content_mask, outside_zone_mask

from agje import core, fonts, glyphfill, shapes
from agje.cli import build_parser, load_preset, options_from_args, to_cli
from agje.export import export_image_any

S = core.S
FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")


def _have_font():
    try:
        fonts.default_font()
        return True
    except RuntimeError:
        return False


def _write_json(tmp, data, name="shape.json"):
    path = os.path.join(tmp, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return path


class BuiltinShapeTests(unittest.TestCase):
    def test_all_shapes_are_centered_and_sized(self):
        for name in shapes.SHAPE_NAMES:
            with self.subTest(name):
                m = shapes.render_shape_mask(shapes.builtin_shape(name), S, glyphfill.SPAN)
                ys, xs = np.nonzero(m)
                self.assertLessEqual(max(xs.max() - xs.min(), ys.max() - ys.min()) + 1, glyphfill.SPAN * S + 2)
                self.assertGreaterEqual(max(xs.max() - xs.min(), ys.max() - ys.min()) + 1, glyphfill.SPAN * S - 2)
                self.assertAlmostEqual((xs.max() + xs.min() + 1) / 2, S / 2, delta=2)
                self.assertAlmostEqual((ys.max() + ys.min() + 1) / 2, S / 2, delta=2)
                self.assertTrue(0.1 < m.mean() < 0.6)  # thick enough to fill, without filling the whole canvas

    def test_deterministic(self):
        for name in shapes.SHAPE_NAMES:
            a = shapes.render_shape_mask(shapes.builtin_shape(name), S, glyphfill.SPAN)
            b = shapes.render_shape_mask(shapes.builtin_shape(name), S, glyphfill.SPAN)
            self.assertTrue((a == b).all(), name)

    def test_holes_are_empty_and_body_is_filled(self):
        padlock = shapes.render_shape_mask(shapes.builtin_shape("padlock"), S, glyphfill.SPAN)
        ys, xs = np.nonzero(padlock)
        # keyhole in the middle of the padlock body, slightly below the ink box center
        cy = int(ys.min() + (ys.max() - ys.min()) * 0.66)
        cx = S // 2
        self.assertFalse(padlock[cy, cx])
        self.assertTrue(padlock[int(ys.max() - 10), cx])
        crescent = shapes.render_shape_mask(shapes.builtin_shape("crescent"), S, glyphfill.SPAN)
        row = crescent[S // 2]
        self.assertTrue(row[int(S * 0.2)])  # crescent body on the left side
        self.assertFalse(row[S // 2 :].any())  # the right side at mid height is cut by the subtracting circle

    def test_unknown_name(self):
        with self.assertRaises(ValueError):
            shapes.builtin_shape("kucing")


class CustomShapeFileTests(unittest.TestCase):
    def test_valid_file_with_hole(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_json(
                tmp,
                {
                    "polygons": [[[0, 0], [10, 0], [10, 10], [0, 10]]],
                    "holes": [[[4, 4], [6, 4], [6, 6], [4, 6]]],
                },
            )
            m = shapes.render_shape_mask(shapes.load_shape_file(path), S, 0.8)
            self.assertTrue(m[S // 2 - 150, S // 2])
            self.assertFalse(m[S // 2, S // 2])  # hole in the middle
            self.assertFalse(m[5, 5])

    def test_scale_free(self):
        a = shapes.render_shape_mask(([[(0, 0), (1, 0), (0.5, 0.9)]], []), S, 0.8)
        b = shapes.render_shape_mask(([[(0, 0), (100, 0), (50, 90)]], []), S, 0.8)
        self.assertTrue((a == b).all())

    def test_bad_files_give_clear_errors(self):
        bad = {
            "bukan objek": [1, 2, 3],
            "tanpa polygons": {"holes": []},
            "empty polygons": {"polygons": []},
            "fewer than 3 points": {"polygons": [[[0, 0], [1, 1]]]},
            "titik bukan angka": {"polygons": [[[0, 0], [1, "a"], [2, 2]]]},
            "titik tiga nilai": {"polygons": [[[0, 0, 0], [1, 1, 1], [2, 2, 2]]]},
            "polygons not a list": {"polygons": "segitiga"},
            "terlalu banyak titik": {"polygons": [[[i, i % 7] for i in range(shapes.MAX_POINTS + 1)]]},
        }
        with tempfile.TemporaryDirectory() as tmp:
            for label, data in bad.items():
                with self.subTest(label), self.assertRaises(ValueError):
                    shapes.load_shape_file(_write_json(tmp, data))
            broken = os.path.join(tmp, "rusak.json")
            with open(broken, "w", encoding="utf-8") as f:
                f.write("{ bukan json")
            with self.assertRaises(ValueError):
                shapes.load_shape_file(broken)
            with self.assertRaises(ValueError):
                shapes.load_shape_file(os.path.join(tmp, "missing.json"))

    def test_degenerate_shape_rejected(self):
        with self.assertRaises(ValueError):
            shapes.render_shape_mask(([[(1, 1), (1, 1), (1, 1)]], []), S, 0.8)

    def test_custom_without_file(self):
        with self.assertRaises(ValueError):
            shapes.resolve_shape(core.Options(shape=shapes.CUSTOM))


class OptionsAndCliTests(unittest.TestCase):
    def test_defaults_and_old_presets(self):
        o = core.Options()
        self.assertEqual((o.shape, o.shape_file), ("", ""))
        old = load_preset(os.path.join(FIXTURES, "preset-v0.7.0-eye.json"), warn=lambda _: None)
        self.assertEqual((old.shape, old.shape_file), ("", ""))

    def test_cli_roundtrip_builtin_and_custom(self):
        o = core.Options(mode="glyphfill", shape="heart", big_char="\u611b")
        cmd = to_cli(o)
        self.assertIn("--shape heart", cmd)
        self.assertNotIn("--big-char", cmd)  # the shape replaces the large character
        args = build_parser().parse_args(shlex.split(cmd)[2:])
        self.assertEqual(options_from_args(args, args.cmd).shape, "heart")
        o = core.Options(mode="glyphfill", shape=shapes.CUSTOM, shape_file="/tmp/a b.json")
        args = build_parser().parse_args(shlex.split(to_cli(o))[2:])
        o2 = options_from_args(args, args.cmd)
        self.assertEqual((o2.shape, o2.shape_file), (shapes.CUSTOM, "/tmp/a b.json"))

    def test_unknown_shape_rejected(self):
        with self.assertRaises(SystemExit), open(os.devnull, "w") as dn:
            import contextlib

            with contextlib.redirect_stderr(dn):
                build_parser().parse_args(["glyphfill", "--shape", "kucing"])
        with self.assertRaises(ValueError):
            core.render(core.Options(mode="glyphfill", shape="kucing"))

    def test_preset_roundtrip(self):
        o = core.Options(mode="glyphfill", shape="sakura", shape_file="x.json")
        o2 = core.Options.from_dict(o.to_dict())
        self.assertEqual((o2.shape, o2.shape_file), ("sakura", "x.json"))


@unittest.skipUnless(_have_font(), "no Japanese font on this system")
class RenderTests(unittest.TestCase):
    BASE = {"mode": "glyphfill", "seed": 5, "fill_attempts": 6000, "fill_size": "depth"}

    def test_filler_stays_inside_every_shape(self):
        for name in shapes.SHAPE_NAMES:
            with self.subTest(name):
                opts = core.Options(shape=name, **self.BASE)
                img = core.render(opts)
                mask = shapes.render_shape_mask(shapes.builtin_shape(name), S, glyphfill.SPAN)
                self.assertFalse((content_mask(img, opts) & ~mask).any())
                self.assertGreater(content_mask(img, opts).sum(), mask.sum() * 0.3)  # really filled

    def test_same_seed_same_picture_and_different_seed_differs(self):
        a = core.render(core.Options(shape="heart", **self.BASE))
        b = core.render(core.Options(shape="heart", **self.BASE))
        c = core.render(core.Options(shape="heart", **{**self.BASE, "seed": 6}))
        self.assertTrue((np.asarray(a) == np.asarray(b)).all())
        self.assertFalse((np.asarray(a) == np.asarray(c)).all())

    def test_shape_wins_over_big_char(self):
        a = core.render(core.Options(shape="star", big_char="\u611b", **self.BASE))
        b = core.render(core.Options(shape="star", **self.BASE))
        self.assertTrue((np.asarray(a) == np.asarray(b)).all())

    def test_custom_file_renders_inside_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = _write_json(
                tmp, {"polygons": [[[0, 0], [1, 0], [0.5, 0.9]]], "holes": [[[0.4, 0.2], [0.6, 0.2], [0.5, 0.4]]]}
            )
            opts = core.Options(shape=shapes.CUSTOM, shape_file=path, **self.BASE)
            img = core.render(opts)
            mask = shapes.render_shape_mask(shapes.load_shape_file(path), S, glyphfill.SPAN)
            self.assertFalse((content_mask(img, opts) & ~mask).any())

    def test_safe_zone_respected(self):
        for zone in ("square", "circle"):
            with self.subTest(zone):
                opts = core.Options(shape="star", safe_zone=zone, **self.BASE)
                img = core.render(opts)
                self.assertFalse((content_mask(img, opts) & outside_zone_mask(opts)).any())

    def test_silhouette_readable_at_small_sizes(self):
        """Small logo sizes: mean brightness inside the silhouette must be well above the background (gray levels)."""
        for name in ("heart", "padlock", "bolt"):
            opts = core.Options(shape=name, **self.BASE)
            img = core.render(opts)
            mask = Image.fromarray(
                (shapes.render_shape_mask(shapes.builtin_shape(name), S, glyphfill.SPAN) * 255).astype("uint8")
            )
            for size in (16, 32):
                with self.subTest(name=name, size=size):
                    small = np.asarray(export_image_any(img, size).convert("L"), float)
                    m = np.asarray(mask.resize((size, size), Image.BOX), float) / 255
                    contrast = small[m > 0.95].mean() - small[m < 0.05].mean()
                    self.assertGreater(contrast, 50)


if __name__ == "__main__":
    unittest.main()
