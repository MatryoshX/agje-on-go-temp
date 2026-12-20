"""Tes ekspor: ukuran PNG, potong bulat, CLI, dan preset lama (fixture dari v0.6.0)."""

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
from PIL import Image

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
        self.assertIs(export.export_image(img, 1024), img)  # 1024 tidak diubah sama sekali
        for bad in (0, 256, 2048, "512", None):
            with self.assertRaises(ValueError):
                export.export_image(img, bad)

    def test_rgba_has_no_dark_fringe(self):
        # bulatan putih berlatar transparan: setelah diperkecil, tepi tidak boleh menjadi abu-abu atau gelap
        img = Image.new("RGBA", (core.S, core.S), (0, 0, 0, 0))
        mask = Image.new("L", img.size, 0)
        from PIL import ImageDraw

        ImageDraw.Draw(mask).ellipse((200, 200, 800, 800), fill=255)
        img.paste((255, 255, 255, 255), mask=mask)
        small = np.asarray(export.export_image(img, 400), np.int16)
        visible = small[:, :, 3] > 0
        self.assertGreater(visible.sum(), 1000)
        self.assertGreaterEqual(small[:, :, :3][visible].min(), 250)

    def test_sized_paths(self):
        paths = export.sized_paths(os.path.join("a", "b", "hasil.png"))
        self.assertEqual(
            list(paths.values()),
            [os.path.join("a", "b", f"hasil_{n}.png") for n in (1024, 512, 400)],
        )


FIXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures")
SMALL = {"mode": "glyphfill", "seed": 2, "big_char": "\u611b", "fill_attempts": 8000}


@unittest.skipUnless(_have_font(), "tidak ada font Jepang di sistem")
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
        self.assertTrue((a[r < core.S / 2 - 2] == 255).all())  # latar di dalam lingkaran tetap buram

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
        plain = to_cli(core.Options(mode="glyphfill"))  # bawaan tidak ikut ditulis
        self.assertNotIn("--size", plain)

    def test_bad_size_rejected_by_parser(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            build_parser().parse_args(["glyphfill", "--size", "300"])

    def test_removed_flags_rejected_by_parser(self):
        for flag in (["--transparent"], ["--fill-mode", "stroke"], ["--skeleton", "a"], ["--stroke-layout", "lanes"]):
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
        """Fixture dibuat oleh kode v0.6.0: memuat semua bidang lama dengan nilai bawaannya."""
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
        self.assertIn("ikuti goresan", str(cm.exception))

    def test_v070_eye_preset_loads_silently(self):
        """Fixture dibuat oleh kode v0.7.0: memuat bidang vortex (arms, twist, ...) yang kini diabaikan."""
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
        self.assertIn("Peringatan:", err.getvalue())
        args = build_parser().parse_args(["glyphfill", "--preset", os.path.join(FIXTURES, "preset-v0.6.0-stroke.json")])
        with self.assertRaises(SystemExit) as cm:
            options_from_args(args, "glyphfill")
        self.assertIn("ikuti goresan", str(cm.exception))

    def test_options_roundtrip(self):
        o = core.Options(export_size=400)
        self.assertEqual(core.Options.from_dict(o.to_dict()).export_size, 400)


@unittest.skipUnless(_have_font(), "tidak ada font Jepang di sistem")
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
            self.assertEqual(text.count("Tersimpan:"), 3)
            self.assertFalse(os.path.exists(out))  # hanya berkas bernama ukuran
            for size in export.EXPORT_SIZES:
                with Image.open(os.path.join(tmp, f"b_{size}.png")) as im:
                    self.assertEqual((im.size, im.mode), ((size, size), "RGBA"))
                    self.assertEqual(im.getchannel("A").getextrema()[0], 0)  # sudut potong bulat tembus

    def test_all_sizes_same_picture(self):
        """Ketiga ukuran berasal dari satu render: versi 512 sama dengan 1024 yang diperkecil."""
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "c.png")
            self._run([*self.ARGS, "--all-sizes", "--out", out])
            with Image.open(os.path.join(tmp, "c_1024.png")) as big, Image.open(os.path.join(tmp, "c_512.png")) as mid:
                expect = export.export_image(big.convert("RGB"), 512)
                self.assertEqual(np.abs(np.asarray(mid, np.int16) - np.asarray(expect, np.int16)).max(), 0)


@unittest.skipUnless(_have_font(), "tidak ada font Jepang di sistem")
class LogoSetTests(unittest.TestCase):
    """Set logo aplikasi (CP11): PNG tiap ukuran dan satu .ico berisi semua ukuran sampai 256 px."""

    def _save(self, tmp, **kw):
        img = core.render(core.Options(**{**SMALL, **kw}))
        return export.save_logo_set(img, os.path.join(tmp, "logo.png"))

    def test_png_sizes_and_ico_contents(self):
        with tempfile.TemporaryDirectory() as tmp:
            written = self._save(tmp)
            self.assertEqual(len(written), len(export.LOGO_SIZES) + 1)
            for size in export.LOGO_SIZES:
                with Image.open(os.path.join(tmp, f"logo_{size}.png")) as im:
                    self.assertEqual(im.size, (size, size))
            with Image.open(os.path.join(tmp, "logo.ico")) as ico:
                expect = sorted((s, s) for s in export.LOGO_SIZES if s <= export.ICO_MAX)
                self.assertEqual(sorted(ico.info["sizes"]), expect)
                self.assertNotIn((512, 512), ico.info["sizes"])  # .ico tidak memuat di atas 256 px

    def test_ico_frames_are_the_exported_pngs(self):
        """Bingkai .ico sama dengan PNG ukurannya (diperkecil LANCZOS dari 1024), bukan dikecilkan ulang oleh Pillow."""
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

    def test_cli_logo_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "k.png")
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                main(
                    [
                        "glyphfill",
                        "--big-char",
                        "\u611b",
                        "--fill-attempts",
                        "6000",
                        "--logo-set",
                        "--size",
                        "512",
                        "--out",
                        out,
                    ]
                )
            self.assertEqual(buf.getvalue().count("Tersimpan:"), len(export.LOGO_SIZES) + 1)
            self.assertTrue(os.path.exists(os.path.join(tmp, "k.ico")))
            self.assertFalse(os.path.exists(out))  # hanya berkas bernama ukuran


class LogoPathTests(unittest.TestCase):
    def test_logo_paths(self):
        pngs, ico = export.logo_paths(os.path.join("x", "hasil.png"))
        self.assertEqual(pngs[16], os.path.join("x", "hasil_16.png"))
        self.assertEqual(pngs[1024], os.path.join("x", "hasil_1024.png"))
        self.assertEqual(ico, os.path.join("x", "hasil.ico"))
        self.assertEqual(tuple(pngs), export.LOGO_SIZES)


if __name__ == "__main__":
    unittest.main()
