"""Tes ekspor (CP7): latar transparan dari dua render, ukuran PNG, CLI, dan preset lama."""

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


def _composite_diff(transparent_img, reference_rgb, bg):
    """Selisih per piksel antara hasil transparan yang ditempel di latar `bg` dan render biasa."""
    plate = Image.new("RGBA", transparent_img.size, tuple(bg) + (255,))
    comp = np.asarray(Image.alpha_composite(plate, transparent_img).convert("RGB"), np.int16)
    return np.abs(comp - np.asarray(reference_rgb.convert("RGB"), np.int16))


class AlphaFromPairTests(unittest.TestCase):
    def test_recovers_known_alpha_and_color(self):
        rng = np.random.default_rng(5)
        color = rng.integers(0, 256, (40, 40, 3)).astype(np.float32)
        alpha = rng.random((40, 40)).astype(np.float32)
        alpha[:5] = 1.0  # sebagian piksel utuh
        alpha[5:10] = 0.0  # sebagian benar-benar kosong
        on_black = Image.fromarray(np.rint(color * alpha[:, :, None]).astype(np.uint8))
        on_white = Image.fromarray(np.rint(color * alpha[:, :, None] + (1 - alpha[:, :, None]) * 255).astype(np.uint8))
        out = export.alpha_from_pair(on_black, on_white)
        self.assertEqual(out.mode, "RGBA")
        got = np.asarray(out.getchannel("A"), np.float32) / 255.0
        self.assertLess(np.abs(got - alpha).max(), 2 / 255 + 1e-3)
        self.assertTrue((got[:5] == 1.0).all())
        self.assertTrue((got[5:10] == 0.0).all())
        # warna asli pulih di piksel yang cukup buram (di alfa kecil, kuantisasi 8-bit membatasi ketelitian)
        solid = alpha > 0.5
        err = np.abs(np.asarray(out.convert("RGB"), np.float32) - color)[solid]
        self.assertLess(err.max(), 4.0)

    def test_size_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            export.alpha_from_pair(Image.new("RGB", (4, 4)), Image.new("RGB", (5, 5)))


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


@unittest.skipUnless(_have_font(), "tidak ada font Jepang di sistem")
class TransparentRenderTests(unittest.TestCase):
    CASES = {
        "eye": core.Options(mode="eye", seed=3, density=20000),
        "vortex": core.Options(mode="vortex", seed=2),
        "glyph_area": core.Options(mode="glyphfill", seed=2, big_char="愛", fill_attempts=8000, fill_accent=0.2),
        "glyph_stroke": core.Options(mode="glyphfill", seed=2, big_char="愛", fill_mode="stroke"),
    }

    @staticmethod
    def _transparent(o):
        t = o.copy()
        t.transparent = True
        return t

    def test_composite_on_original_background_matches_normal_render(self):
        """Bukti utama: ditempel di latar aslinya, hasil transparan sama dengan render biasa."""
        for name, o in self.CASES.items():
            with self.subTest(name):
                ref = core.render(o)
                tr = core.render(self._transparent(o))
                self.assertEqual(tr.mode, "RGBA")
                d = _composite_diff(tr, ref, o.theme.bg)
                self.assertLessEqual(d.max(), 2)
                a = np.asarray(tr.getchannel("A"))
                self.assertEqual(a.min(), 0)  # ada latar yang benar-benar tembus
                self.assertGreater(a.max(), 250)  # dan ada isi yang buram
                self.assertGreater(((a > 0) & (a < 255)).sum(), 1000)  # tepi mulus: ada alfa sebagian

    def test_works_on_any_background(self):
        """Alfa tidak bergantung pada warna latar tema: latar merah terang, bukan hitam atau putih.

        Dilonggarkan ke 8 tingkat (bukan 2) dengan alasan: vortex mencampur warna tinta menuju latar dengan
        kecerahan yang bisa lebih dari 1 lalu terpotong di 255; pada latar terang terpotongnya berbeda di
        render hitam dan putih. Pada tema bawaan yang gelap selisihnya tetap paling banyak 2 (tes lain).
        """
        o = core.Options(mode="vortex", seed=2)
        o.theme.bg = (200, 40, 40)
        d = _composite_diff(core.render(self._transparent(o)), core.render(o), o.theme.bg)
        self.assertLessEqual(d.max(), 8)
        self.assertLess(d.mean(), 0.5)

    def test_transparent_with_safe_zone_stays_inside_and_close(self):
        o = core.Options(mode="vortex", seed=2, safe_zone="circle")
        tr = core.render(self._transparent(o))
        ys, xs = np.nonzero(np.asarray(tr.getchannel("A")) > 8)
        zone = core.safe_zone_px(o)
        self.assertLessEqual(np.hypot(xs + 0.5 - core.S / 2, ys + 0.5 - core.S / 2).max(), zone + 1)
        # perkecilan 8-bit pada render biasa terpotong di 0 dan 255 sehingga tepi huruf bisa berbeda sampai
        # sekitar 20 tingkat; yang diuji: selisih rata-rata kecil dan tidak ada selisih besar
        d = _composite_diff(tr, core.render(o), o.theme.bg)
        self.assertLess(d.mean(), 0.5)
        self.assertLessEqual(d.max(), 40)

    def test_circle_and_transparent_together(self):
        o = core.Options(mode="vortex", seed=2, circle=True)
        tr = core.render(self._transparent(o))
        a = np.asarray(tr.getchannel("A"))
        yy, xx = np.mgrid[0 : core.S, 0 : core.S]
        outside = np.hypot(xx - (core.S - 1) / 2, yy - (core.S - 1) / 2) > core.S / 2 + 1
        self.assertTrue((a[outside] == 0).all())
        self.assertGreater((a[~outside] == 0).mean(), 0.2)  # di dalam bulatan latar juga tembus
        again = core.render(self._transparent(o.copy()))
        self.assertTrue(np.array_equal(np.asarray(tr), np.asarray(again)))  # deterministik per seed

    def test_opaque_default_unchanged(self):
        im = core.render(core.Options(mode="vortex", seed=2))
        self.assertEqual(im.mode, "RGB")  # tanpa transparent atau circle tetap RGB buram
        self.assertEqual(im.size, (core.S, core.S))

    def test_invalid_export_options(self):
        with self.assertRaises(ValueError):
            core.render(core.Options(mode="vortex", export_size=300))

    def test_cancel_during_transparent(self):
        class Flag:
            def is_set(self):
                return True

        with self.assertRaises(core.Cancelled):
            core.render(self._transparent(core.Options(mode="vortex")), cancel=Flag())


class CliAndPresetTests(unittest.TestCase):
    def test_to_cli_roundtrip(self):
        o = core.Options(mode="vortex", seed=4, transparent=True, export_size=512, circle=True)
        argv = shlex.split(to_cli(o))[2:]
        args = build_parser().parse_args(argv)
        o2 = options_from_args(args, args.cmd)
        self.assertTrue(o2.transparent)
        self.assertTrue(o2.circle)
        self.assertEqual(o2.export_size, 512)
        # bawaan tidak ikut ditulis
        plain = to_cli(core.Options(mode="vortex"))
        self.assertNotIn("--transparent", plain)
        self.assertNotIn("--size", plain)

    def test_bad_size_rejected_by_parser(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            build_parser().parse_args(["vortex", "--size", "300"])

    def test_old_preset_without_new_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "lama.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"version": 1, "options": {"mode": "eye", "seed": 7, "circle": True}}, f)
            o = load_preset(path)
            self.assertEqual((o.seed, o.circle), (7, True))
            self.assertFalse(o.transparent)
            self.assertEqual(o.export_size, 1024)

    def test_options_roundtrip_includes_new_fields(self):
        o = core.Options(transparent=True, export_size=400)
        o2 = core.Options.from_dict(o.to_dict())
        self.assertEqual((o2.transparent, o2.export_size), (True, 400))


@unittest.skipUnless(_have_font(), "tidak ada font Jepang di sistem")
class CliSaveTests(unittest.TestCase):
    def _run(self, argv):
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            main(argv)
        return buf.getvalue()

    def test_size_option_writes_that_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "a.png")
            self._run(["vortex", "--size", "512", "--out", out])
            with Image.open(out) as im:
                self.assertEqual(im.size, (512, 512))

    def test_all_sizes_and_transparent(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "b.png")
            text = self._run(["vortex", "--transparent", "--all-sizes", "--out", out])
            self.assertEqual(text.count("Tersimpan:"), 3)
            self.assertFalse(os.path.exists(out))  # hanya berkas bernama ukuran
            for size in export.EXPORT_SIZES:
                with Image.open(os.path.join(tmp, f"b_{size}.png")) as im:
                    self.assertEqual(im.size, (size, size))
                    self.assertEqual(im.mode, "RGBA")
                    self.assertEqual(im.getchannel("A").getextrema()[0], 0)  # ada piksel tembus penuh

    def test_all_sizes_same_picture(self):
        """Ketiga ukuran berasal dari satu render: versi 512 sama dengan 1024 yang diperkecil."""
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "c.png")
            self._run(["vortex", "--all-sizes", "--out", out])
            with Image.open(os.path.join(tmp, "c_1024.png")) as big, Image.open(os.path.join(tmp, "c_512.png")) as mid:
                expect = export.export_image(big.convert("RGB"), 512)
                self.assertEqual(np.abs(np.asarray(mid, np.int16) - np.asarray(expect, np.int16)).max(), 0)


if __name__ == "__main__":
    unittest.main()
