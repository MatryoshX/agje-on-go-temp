"""Export tests: PNG sizes, circle crop, CLI and old presets (fixtures from v0.6.0)."""

import contextlib
import io
import json
import os
import shlex
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
from PIL import Image, ImageDraw

from agje import core, export, fonts
from agje.cli import build_parser, load_preset, main, options_from_args, to_cli


def _have_font():
    try:
        fonts.default_font()
        return True
    except RuntimeError:
        return False


class ExportImageTests(unittest.TestCase):
    def test_sizes_and_validation(self):
        img = Image.new("RGB", (core.S, core.S), (10, 20, 30))
        for size in export.EXPORT_SIZES:
            self.assertEqual(export.export_image(img, size).size, (size, size))
        self.assertIs(export.export_image(img, 1024), img)  # 1024 is not changed at all
        for bad in (0, 20, 2048, "512", None):
            with self.assertRaises(ValueError):
                export.export_image(img, bad)

    def test_rgba_has_no_dark_fringe(self):
        # white disc on a transparent background: after shrinking, the edge must not turn gray or dark
        img = Image.new("RGBA", (core.S, core.S), (0, 0, 0, 0))
        mask = Image.new("L", img.size, 0)
        ImageDraw.Draw(mask).ellipse((200, 200, 800, 800), fill=255)
        img.paste((255, 255, 255, 255), mask=mask)
        small = np.asarray(export.export_image(img, 400), np.int16)
        visible = small[:, :, 3] > 0
        self.assertGreater(visible.sum(), 1000)
        self.assertGreaterEqual(small[:, :, :3][visible].min(), 250)

    def test_every_listed_size(self):
        self.assertEqual(export.EXPORT_SIZES, (16, 24, 32, 48, 64, 128, 256, 400, 512, 1024))

    def test_circle_edge_keeps_its_color(self):
        """Sharpening and resizing must not add a dark or light rim around a transparent edge."""
        for hidden in ((0, 0, 0), (255, 255, 255)):
            img = Image.new("RGBA", (core.S, core.S), (*hidden, 0))
            mask = Image.new("L", img.size, 0)
            ImageDraw.Draw(mask).ellipse((0, 0, core.S - 1, core.S - 1), fill=255)
            img.paste((150, 40, 60, 255), mask=mask)
            for size in export.EXPORT_SIZES:
                a = np.asarray(export.export_image(img, size), np.int16)
                seen = a[:, :, :3][a[:, :, 3] > 8]
                self.assertLessEqual(np.abs(seen - (150, 40, 60)).max(), 2, (hidden, size))


def _dots(bg, ink):
    """Fine dot pattern (6 px dots on a 14 px grid) inside a plain margin, like small fill characters."""
    img = Image.new("RGB", (core.S, core.S), bg)
    d = ImageDraw.Draw(img)
    for y in range(128, 896, 14):
        for x in range(128, 896, 14):
            d.rectangle((x, y, x + 5, y + 5), fill=ink)
    return img


def _gray(im):
    return np.asarray(im.convert("L"), np.float32)


def _edges(im):
    g = _gray(im)
    return np.abs(np.diff(g, axis=0)).mean() + np.abs(np.diff(g, axis=1)).mean()


class SmallSizeQualityTests(unittest.TestCase):
    DARK = _dots((8, 8, 12), (230, 230, 230))
    LIGHT = _dots((236, 228, 212), (30, 30, 30))

    def test_sharper_than_plain_lanczos(self):
        for name, img in (("dark", self.DARK), ("light", self.LIGHT)):
            for size in (128, 256, 400, 512):
                plain = img.resize((size, size), Image.LANCZOS)
                out = export.export_image(img, size)
                self.assertGreater(_edges(out), _edges(plain) * 1.05, (name, size))

    def test_dark_background_is_mixed_in_linear_light(self):
        """Thin light ink on dark keeps its brightness (sRGB averaging would dim it)."""
        plain = self.DARK.resize((64, 64), Image.LANCZOS)
        out = export.export_image(self.DARK, 64)
        self.assertGreater(_gray(out)[16:48, 16:48].mean(), _gray(plain)[16:48, 16:48].mean() + 10)

    def test_light_background_is_not_washed_out(self):
        plain = self.LIGHT.resize((64, 64), Image.LANCZOS)
        out = export.export_image(self.LIGHT, 64)
        self.assertLess(abs(_gray(out)[16:48, 16:48].mean() - _gray(plain)[16:48, 16:48].mean()), 4)

    def test_save_all_writes_every_size_and_ico(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = export.save_all(self.DARK, os.path.join(tmp, "a.png"))
            self.assertEqual(len(written), len(export.EXPORT_SIZES) + 1)
            for size in export.EXPORT_SIZES:
                with Image.open(os.path.join(tmp, f"a_{size}.png")) as im:
                    self.assertEqual(im.size, (size, size))
            with Image.open(os.path.join(tmp, "a.ico")) as ico:
                expect = sorted((s, s) for s in export.EXPORT_SIZES if s <= export.ICO_MAX)
                self.assertEqual(sorted(ico.info["sizes"]), expect)


FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
SMALL = {"mode": "glyphfill", "seed": 2, "big_char": "\u611b", "fill_attempts": 8000}


@unittest.skipUnless(_have_font(), "no Japanese font on this system")
class CircleRenderTests(unittest.TestCase):
    def test_default_is_opaque_rgb(self):
        im = core.render(core.Options(**SMALL))
        self.assertEqual((im.mode, im.size), ("RGB", (core.S, core.S)))

    def test_circle_makes_corners_transparent_and_inside_opaque(self):
        im = core.render(core.Options(circle=True, **SMALL))
        a = np.asarray(im.getchannel("A"))
        yy, xx = np.mgrid[0 : core.S, 0 : core.S]
        r = np.hypot(xx - (core.S - 1) / 2, yy - (core.S - 1) / 2)
        self.assertTrue((a[r > core.S / 2 + 1] == 0).all())
        self.assertTrue((a[r < core.S / 2 - 2] == 255).all())  # the background inside the circle stays opaque

    def test_invalid_export_size(self):
        with self.assertRaises(ValueError):
            core.render(core.Options(export_size=300, **SMALL))


class CliAndPresetTests(unittest.TestCase):
    def test_to_cli_roundtrip(self):
        o = core.Options(mode="glyphfill", seed=4, export_size=512, circle=True)
        argv = shlex.split(to_cli(o))[2:]
        args = build_parser().parse_args(argv)
        o2 = options_from_args(args, args.cmd)
        self.assertTrue(o2.circle)
        self.assertEqual(o2.export_size, 512)
        plain = to_cli(core.Options(mode="glyphfill"))  # defaults are not written
        self.assertNotIn("--size", plain)

    def test_bad_size_rejected_by_parser(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            build_parser().parse_args(["glyphfill", "--size", "300"])

    def test_removed_flags_rejected_by_parser(self):
        for flag in (
            ["--transparent"],
            ["--fill-mode", "stroke"],
            ["--skeleton", "a"],
            ["--stroke-layout", "lanes"],
            ["--logo-set"],
        ):
            with self.subTest(flag), self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                build_parser().parse_args(["glyphfill", *flag])

    def test_old_preset_without_new_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "lama.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"version": 1, "options": {"mode": "eye", "seed": 7, "circle": True}}, f)
            o = load_preset(path)
            self.assertEqual((o.seed, o.circle), (7, True))
            self.assertEqual(o.export_size, 1024)

    def test_v060_area_preset_loads_silently(self):
        """Fixtures made by v0.6.0 code: they hold every old field with its default."""
        notes = []
        o = load_preset(os.path.join(FIXTURES, "preset-v0.6.0-area.json"), warn=notes.append)
        self.assertEqual((o.mode, o.seed, o.big_char, o.circle, o.export_size), ("glyphfill", 9, "\u611b", True, 512))
        self.assertEqual(notes, [])

    def test_v060_transparent_preset_warns_and_drops_field(self):
        notes = []
        o = load_preset(os.path.join(FIXTURES, "preset-v0.6.0-transparent.json"), warn=notes.append)
        self.assertEqual((o.mode, o.seed, o.circle), ("eye", 4, True))
        self.assertFalse(hasattr(o, "transparent"))
        self.assertEqual(len(notes), 1)
        self.assertIn("transparent", notes[0])

    def test_v060_stroke_preset_rejected(self):
        with self.assertRaises(ValueError) as cm:
            load_preset(os.path.join(FIXTURES, "preset-v0.6.0-stroke.json"))
        self.assertIn("follow strokes", str(cm.exception))

    def test_v070_eye_preset_loads_silently(self):
        """Fixtures made by v0.7.0 code: they hold vortex fields (arms, twist, ...) that are now ignored."""
        notes = []
        o = load_preset(os.path.join(FIXTURES, "preset-v0.7.0-eye.json"), warn=notes.append)
        self.assertEqual((o.mode, o.seed, o.circle, o.theme.name), ("eye", 6, True, "Sakura"))
        self.assertFalse(hasattr(o, "arms"))
        self.assertFalse(hasattr(o.theme, "arms"))
        self.assertEqual(notes, [])

    def test_v070_vortex_preset_rejected(self):
        with self.assertRaises(ValueError) as cm:
            load_preset(os.path.join(FIXTURES, "preset-v0.7.0-vortex.json"))
        self.assertIn("vortex", str(cm.exception))

    def test_cli_rejects_vortex_command_and_flags(self):
        for argv in (["vortex"], ["eye", "--arm-color", "#fff"], ["eye", "--arms", "9"], ["glyphfill", "--upright"]):
            with self.subTest(argv), self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                build_parser().parse_args(argv)

    def test_cli_preset_handling(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            args = build_parser().parse_args(
                ["eye", "--preset", os.path.join(FIXTURES, "preset-v0.6.0-transparent.json")]
            )
            o = options_from_args(args, "eye")
        self.assertEqual(o.seed, 4)
        self.assertIn("Warning:", err.getvalue())
        args = build_parser().parse_args(["glyphfill", "--preset", os.path.join(FIXTURES, "preset-v0.6.0-stroke.json")])
        with self.assertRaises(SystemExit) as cm:
            options_from_args(args, "glyphfill")
        self.assertIn("follow strokes", str(cm.exception))

    def test_options_roundtrip(self):
        o = core.Options(export_size=400)
        self.assertEqual(core.Options.from_dict(o.to_dict()).export_size, 400)


@unittest.skipUnless(_have_font(), "no Japanese font on this system")
class CliSaveTests(unittest.TestCase):
    def _run(self, argv):
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            main(argv)
        return buf.getvalue()

    ARGS = ["glyphfill", "--big-char", "\u611b", "--fill-attempts", "8000"]

    def test_size_option_writes_that_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "a.png")
            self._run([*self.ARGS, "--size", "512", "--out", out])
            with Image.open(out) as im:
                self.assertEqual(im.size, (512, 512))

    def test_all_sizes(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "b.png")
            text = self._run([*self.ARGS, "--circle", "--all-sizes", "--out", out])
            self.assertEqual(text.count("Saved:"), len(export.EXPORT_SIZES) + 1)
            self.assertFalse(os.path.exists(out))  # only size-named files
            for size in export.EXPORT_SIZES:
                with Image.open(os.path.join(tmp, f"b_{size}.png")) as im:
                    self.assertEqual((im.size, im.mode), ((size, size), "RGBA"))
                    self.assertEqual(im.getchannel("A").getextrema()[0], 0)  # circle crop corners are transparent
            self.assertTrue(os.path.exists(os.path.join(tmp, "b.ico")))

    def test_all_sizes_same_picture(self):
        """All sizes come from one render: the 512 version equals the shrunk 1024."""
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "c.png")
            self._run([*self.ARGS, "--all-sizes", "--out", out])
            with Image.open(os.path.join(tmp, "c_1024.png")) as big, Image.open(os.path.join(tmp, "c_512.png")) as mid:
                expect = export.export_image(big.convert("RGB"), 512)
                self.assertEqual(np.abs(np.asarray(mid, np.int16) - np.asarray(expect, np.int16)).max(), 0)


@unittest.skipUnless(_have_font(), "no Japanese font on this system")
class IcoTests(unittest.TestCase):
    """All sizes: a PNG per size and one .ico with all sizes up to 256 px."""

    def _save(self, tmp, **kw):
        img = core.render(core.Options(**{**SMALL, **kw}))
        return export.save_all(img, os.path.join(tmp, "logo.png"))

    def test_png_sizes_and_ico_contents(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = self._save(tmp)
            self.assertEqual(len(written), len(export.EXPORT_SIZES) + 1)
            for size in export.EXPORT_SIZES:
                with Image.open(os.path.join(tmp, f"logo_{size}.png")) as im:
                    self.assertEqual(im.size, (size, size))
            with Image.open(os.path.join(tmp, "logo.ico")) as ico:
                expect = sorted((s, s) for s in export.EXPORT_SIZES if s <= export.ICO_MAX)
                self.assertEqual(sorted(ico.info["sizes"]), expect)
                self.assertNotIn((512, 512), ico.info["sizes"])  # .ico holds nothing above 256 px

    def test_ico_frames_are_the_exported_pngs(self):
        """.ico frames equal the PNG of that size (made from 1024), not resized again by Pillow."""
        with tempfile.TemporaryDirectory() as tmp:
            self._save(tmp)
            with Image.open(os.path.join(tmp, "logo.ico")) as ico:
                for size in (16, 32, 256):
                    ico.size = (size, size)
                    frame = np.asarray(ico.convert("RGBA"), np.int16)
                    with Image.open(os.path.join(tmp, f"logo_{size}.png")) as png:
                        self.assertEqual(np.abs(frame - np.asarray(png.convert("RGBA"), np.int16)).max(), 0, size)

    def test_circle_keeps_transparent_corners_in_ico(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._save(tmp, circle=True)
            with Image.open(os.path.join(tmp, "logo.ico")) as ico:
                ico.size = (64, 64)
                self.assertEqual(ico.convert("RGBA").getchannel("A").getextrema()[0], 0)


if __name__ == "__main__":
    unittest.main()
