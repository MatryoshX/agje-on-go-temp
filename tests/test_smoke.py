"""Smoke test: python -m unittest discover -s tests -v"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agje import core, fonts
from agje.charsets import HIRAGANA, JINMEI, JOYO, KATAKANA
from agje.cli import build_parser, options_from_args, to_cli
from agje.themes import OLD_NAMES, PRESETS, Theme, get_theme, random_theme


def _have_font():
    try:
        fonts.default_font()
        return True
    except RuntimeError:
        return False


class CharsetTests(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(HIRAGANA), 46)
        self.assertEqual(len(KATAKANA), 46)
        self.assertEqual(len(JOYO), 2136)
        self.assertEqual(len(JINMEI), 862)
        self.assertFalse(set(JOYO) & set(JINMEI))


class ThemeTests(unittest.TestCase):
    def test_roundtrip_and_adjust(self):
        for t in list(PRESETS.values()) + [random_theme(3)]:
            t2 = Theme.from_dict(t.to_dict())
            self.assertEqual(t.to_dict(), t2.to_dict())


class OptionsTests(unittest.TestCase):
    def test_options_roundtrip(self):
        o = core.Options(mode="glyphfill", seed=9)
        self.assertEqual(core.Options.from_dict(o.to_dict()).to_dict(), o.to_dict())

    def test_cli_roundtrip(self):
        o = core.Options(mode="eye", seed=4)
        o.theme = PRESETS["Neon"].copy()
        o.theme.accent = (1, 2, 3)
        import shlex

        argv = shlex.split(to_cli(o))[2:]
        args = build_parser().parse_args(argv)
        o2 = options_from_args(args, args.cmd)
        self.assertEqual(o2.theme.to_dict()["accent"], "#010203")
        self.assertEqual(o2.seed, 4)


@unittest.skipUnless(_have_font(), "no Japanese font on this system")
class RenderTests(unittest.TestCase):
    def test_eye_circle(self):
        im = core.render(core.Options(mode="eye", density=20000, circle=True))
        self.assertEqual(im.size, (1024, 1024))
        self.assertEqual(im.mode, "RGBA")

    def test_eye_fast(self):
        im = core.render(core.Options(mode="eye", density=20000))
        self.assertEqual(im.size, (1024, 1024))

    def test_no_characters(self):
        o = core.Options(use_hiragana=False, use_katakana=False, use_kanji=False)
        with self.assertRaises(ValueError):
            core.render(o)


if __name__ == "__main__":
    unittest.main()


class OldThemeNameTests(unittest.TestCase):
    def test_old_preset_names_still_work(self):
        for old, new in OLD_NAMES.items():
            self.assertEqual(get_theme(old).name, get_theme(new).name)
