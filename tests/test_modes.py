"""Per-design settings: theme lists (no display needed) and the GUI reset on design change."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PIL import Image

from agje.core import Options
from agje.themes import EYE_THEMES, GLYPH_COLOR_FIELDS, GLYPH_THEMES, PRESETS, get_theme

try:
    import tkinter as tk

    from agje.gui import App

    tk.Tk().destroy()
    HAVE_DISPLAY = True
except Exception:  # no tkinter or no display (CI)
    HAVE_DISPLAY = False


def _glyph_colors(name):
    t = get_theme(name)
    return tuple(getattr(t, key) for key, _ in GLYPH_COLOR_FIELDS)


class ThemeListTests(unittest.TestCase):
    def test_eye_list_is_the_original_15(self):
        self.assertEqual(len(EYE_THEMES), 15)
        self.assertEqual((EYE_THEMES[0], EYE_THEMES[-1]), ("Hinomaru", "Dusk"))

    def test_glyph_themes_all_differ(self):
        self.assertEqual(len(GLYPH_THEMES), 16)
        self.assertEqual(len({_glyph_colors(n) for n in GLYPH_THEMES}), len(GLYPH_THEMES))

    def test_every_hidden_theme_has_a_listed_twin(self):
        listed = {_glyph_colors(n) for n in GLYPH_THEMES}
        for name in set(PRESETS) - set(GLYPH_THEMES):
            self.assertIn(_glyph_colors(name), listed, name)


@unittest.skipUnless(HAVE_DISPLAY, "needs tkinter and a display")
class DesignSwitchTests(unittest.TestCase):
    def setUp(self):
        self.app = App()
        self.app.update()

    def tearDown(self):
        for job in self.app.tk.splitlist(self.app.tk.call("after", "info")):
            self.app.after_cancel(job)
        self.app.destroy()

    def _switch(self, mode):
        self.app.mode.set(mode)
        self.app._on_mode_selected()

    def _change_everything(self):
        a = self.app
        a.theme = get_theme("Neon")
        a.font_path = "some-font.ttf"
        for var, value in ((a.seed, 77), (a.hue, 40.0), (a.circle, True), (a.use_hira, False), (a.auto, False)):
            var.set(value)
        a.guide.set(False)
        a._show(Image.new("RGB", (1024, 1024)), a.collect())

    def test_switch_returns_defaults_and_drops_preview(self):
        self._change_everything()
        self._switch("glyphfill")
        self.assertEqual(self.app.collect(), Options(mode="glyphfill", safe_margin=8.0))
        self.assertIsNone(self.app.image)
        self.assertTrue(self.app.guide.get())
        self._switch("eye")
        self.assertEqual(self.app.collect(), Options(mode="eye", safe_margin=8.0))

    def test_clicking_the_active_design_keeps_settings(self):
        self._change_everything()
        self._switch("eye")
        self.assertEqual(self.app.seed.get(), 77)
        self.assertIsNotNone(self.app.image)

    def test_preset_of_the_other_design_is_applied_after_the_reset(self):
        self.app.apply_options(Options(mode="glyphfill", seed=9, theme=get_theme("Sora")))
        self.assertEqual((self.app.mode.get(), self.app.seed.get(), self.app.preset.get()), ("glyphfill", 9, "Sora"))

    def test_glyph_fill_shows_only_its_colors(self):
        self._switch("glyphfill")
        self.app.update()
        shown = {key for key, row in self.app.color_rows.items() if row[1].winfo_manager()}
        self.assertEqual(shown, {"bg", "sclera", "accent"})

    def test_render_started_before_a_switch_is_ignored(self):
        self.app._render_epoch = self.app.epoch
        self._switch("glyphfill")
        self.app.q.put(("done", Image.new("RGB", (1024, 1024))))
        self.app._poll()
        self.assertIsNone(self.app.image)

    def test_wheel_over_a_combobox_scrolls_without_changing_it(self):
        app = self.app
        app.geometry("1080x700")
        for section in app.panel.inner.winfo_children():
            if getattr(section, "opened", True) is False:
                section.toggle()
        app.update()
        box = app.theme_box
        for event, extra in (("<Button-5>", {}), ("<MouseWheel>", {"delta": -120})):
            app.panel.canvas.yview_moveto(0)
            box.event_generate(event, **extra)
            app.update()
            self.assertEqual(box.get(), "Hinomaru", event)
            self.assertGreater(app.panel.canvas.yview()[0], 0, event)


if __name__ == "__main__":
    unittest.main()
