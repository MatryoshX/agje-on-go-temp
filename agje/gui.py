"""Simple graphical interface (Tkinter). Run: python gui.py"""

import os
import queue
import random
import sys
import threading
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk

from PIL import Image, ImageDraw, ImageTk

from . import fonts as fontlib
from .charsets import KANJI_SETS
from .cli import load_preset, save_preset, to_cli
from .core import SAFE_DEFAULT_MARGIN, Cancelled, Options, S, render, safe_zone_px
from .export import EXPORT_SIZES, save_all, save_png, sized_paths
from .shapes import CUSTOM, load_shape_file
from .themes import (
    COLOR_FIELDS,
    DEFAULT_THEME,
    GLYPH_COLOR_FIELDS,
    get_theme,
    hex_to_rgb,
    random_theme,
    rgb_to_hex,
    theme_names,
)

PREVIEW = 460
PANEL_WIDTH = 430
SAMPLE_WIDTH = 340
SAMPLE_TEXT = "あいう アイウ 漢字 峠 渦"
FILL_SIZE_LABELS = {"random": "Random (smallest to largest)", "depth": "By stroke depth"}
SHAPE_LABELS = {
    "": "Large character",
    "heart": "Heart",
    "star": "Star",
    "shield": "Shield",
    "padlock": "Padlock",
    "sakura": "Sakura",
    "crescent": "Crescent",
    "house": "House",
    "drop": "Drop",
    "cloud": "Cloud",
    "bolt": "Bolt",
    CUSTOM: "From JSON file",
}


def d_fill_size():
    """Default fill size (from Options), used when the GUI choice is unknown."""
    return Options().fill_size


class Slider(ttk.Frame):
    """Label + slider + value, bound to tk.IntVar / tk.DoubleVar."""

    def __init__(self, parent, text, var, lo, hi, step=1, fmt="{:.0f}"):
        super().__init__(parent)
        self.var, self.step, self.fmt, self._lock = var, step, fmt, False
        self.is_int = isinstance(var, tk.IntVar)
        self.columnconfigure(1, weight=1)
        ttk.Label(self, text=text, width=19).grid(row=0, column=0, sticky="w")
        self.scale = ttk.Scale(self, from_=lo, to=hi, orient="horizontal", length=150, command=self._moved)
        self.scale.grid(row=0, column=1, sticky="ew", padx=4)
        self.val = ttk.Label(self, width=7, anchor="e")
        self.val.grid(row=0, column=2)
        var.trace_add("write", lambda *_: self._sync())
        self._sync()

    def _moved(self, raw):
        if self._lock:
            return
        v = round(float(raw) / self.step) * self.step
        self._lock = True
        try:
            self.var.set(int(v) if self.is_int else round(v, 4))
        finally:
            self._lock = False
        self.val.config(text=self.fmt.format(self.var.get()))

    def _sync(self):
        if self._lock:
            return
        self._lock = True
        try:
            v = self.var.get()
            self.scale.set(v)
            self.val.config(text=self.fmt.format(v))
        except tk.TclError:
            pass
        finally:
            self._lock = False


class Swatch(tk.Label):
    """Clickable color box."""

    def __init__(self, parent, color, command):
        super().__init__(parent, width=7, relief="ridge", bd=2, cursor="hand2")
        self.bind("<Button-1>", lambda e: command())
        self.set(color)

    def set(self, color):
        self.color = tuple(color)
        self.config(bg=rgb_to_hex(self.color))


class Section(ttk.Frame):
    """Collapsible block: a header button shows or hides `body`."""

    def __init__(self, parent, title, opened=True):
        super().__init__(parent)
        self.title, self.opened = title, opened
        self.header = ttk.Button(self, command=self.toggle)
        self.header.pack(fill="x")
        self.body = ttk.Frame(self, padding=(2, 6, 2, 4))
        self._apply()

    def toggle(self):
        self.opened = not self.opened
        self._apply()

    def _apply(self):
        self.header.config(text=("▾  " if self.opened else "▸  ") + self.title)
        if self.opened:
            self.body.pack(fill="x")
        else:
            self.body.pack_forget()


class ScrollPanel(ttk.Frame):
    """Vertically scrollable area; put widgets in `inner`."""

    WHEEL = ("<MouseWheel>", "<Button-4>", "<Button-5>")

    def __init__(self, parent, width):
        super().__init__(parent)
        self.rowconfigure(0, weight=1)
        bg = ttk.Style().lookup("TFrame", "background")
        self.canvas = tk.Canvas(self, width=width, highlightthickness=0, yscrollincrement=20)
        if bg:
            self.canvas.config(bg=bg)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.config(yscrollcommand=sb.set)
        self.canvas.grid(row=0, column=0, sticky="ns")
        sb.grid(row=0, column=1, sticky="ns")
        self.inner = ttk.Frame(self.canvas, padding=(0, 0, 6, 0))
        item = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: (self.canvas.itemconfig(item, width=e.width), self._resize()))
        self.inner.bind("<Configure>", lambda e: self._resize())
        for event in self.WHEEL:
            self.bind_all(event, self._on_wheel, add="+")
            # the default wheel binding of these widgets changes their value while the user only scrolls
            for cls in ("TCombobox", "TSpinbox"):
                self.bind_class(cls, event, self._wheel_instead)

    def _resize(self):
        height = self.inner.winfo_reqheight()
        self.canvas.config(scrollregion=(0, 0, 0, height))
        if height <= self.canvas.winfo_height():
            self.canvas.yview_moveto(0)

    def _scroll(self, e):
        if self.inner.winfo_reqheight() > self.canvas.winfo_height():
            up = e.num == 4 or e.delta > 0
            self.canvas.yview_scroll(-3 if up else 3, "units")

    def _wheel_instead(self, e):
        self._scroll(e)
        return "break"

    def _on_wheel(self, e):
        path = str(e.widget)
        # lists (font list, drop-down list of a combobox) scroll themselves
        if path.startswith(str(self)) and "popdown" not in path and not isinstance(e.widget, tk.Listbox):
            self._scroll(e)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Avatar Generator: Japan Edition")
        self.geometry("1180x780")
        self.minsize(1080, 700)
        if sys.platform.startswith("linux"):
            try:
                ttk.Style().theme_use("clam")
            except tk.TclError:
                pass

        self.theme = get_theme(DEFAULT_THEME)
        self.fonts, self.font_view = [], []
        self.font_path, self.font_index = "", 0
        self.image = None
        self.image_opts = None  # settings used for self.image (basis for guide lines)
        self._render_opts = None
        self.photo = None
        self.q = queue.Queue()
        self.cancel = threading.Event()
        self.busy = False
        self._auto_job = None
        self._pending = False
        self._building = True
        self.current_mode = "eye"
        self.epoch = 0  # raised when a running render must be discarded
        self._render_epoch = 0

        self._make_vars()
        self._build()
        self._building = False
        self._on_mode()
        self.after(60, self._poll)
        self.protocol("WM_DELETE_WINDOW", self._quit)
        self._scan_fonts_async(use_cache=True)
        self._set_status("Ready. Press 'Create preview'.")

    # ------------------------------------------------------------------ vars
    def _make_vars(self):
        d = Options()
        V = self
        V.mode = tk.StringVar(value="eye")
        V.seed = tk.IntVar(value=d.seed)
        V.circle = tk.BooleanVar(value=d.circle)
        V.export_size = tk.StringVar(value=str(d.export_size))  # does not trigger a new render: used only when saving
        V.min_size = tk.IntVar(value=d.min_size)
        V.safe_zone = tk.StringVar(value=d.safe_zone)
        V.safe_margin = tk.DoubleVar(value=SAFE_DEFAULT_MARGIN["square"])
        V.guide = tk.BooleanVar(value=True)
        V.ornaments = tk.StringVar(value=d.ornaments)
        V.density = tk.IntVar(value=d.density)
        V.orb_count = tk.IntVar(value=d.orb_count)
        V.bg_chars = tk.BooleanVar(value=d.bg_chars)
        V.big_char = tk.StringVar(value=d.big_char)
        V.shape = tk.StringVar(value=SHAPE_LABELS[d.shape])
        V.shape_file = tk.StringVar(value=d.shape_file)
        V.fill_size = tk.StringVar(value=FILL_SIZE_LABELS[d.fill_size])
        V.fill_max = tk.IntVar(value=d.fill_max)
        V.fill_attempts = tk.IntVar(value=d.fill_attempts)
        V.fill_accent = tk.DoubleVar(value=d.fill_accent * 100)  # percent in the GUI, 0..1 share in Options
        V.outline_accent = tk.BooleanVar(value=d.outline_accent)
        V.use_hira = tk.BooleanVar(value=True)
        V.use_kata = tk.BooleanVar(value=True)
        V.use_kanji = tk.BooleanVar(value=True)
        V.kanji_set = tk.StringVar(value=d.kanji_set)
        V.w_hira = tk.DoubleVar(value=1.0)
        V.w_kata = tk.DoubleVar(value=1.0)
        V.w_kanji = tk.DoubleVar(value=1.0)
        V.extra = tk.StringVar(value="")
        V.preset = tk.StringVar(value=DEFAULT_THEME)
        V.hue = tk.DoubleVar(value=0.0)
        V.sat = tk.DoubleVar(value=1.0)
        V.bright = tk.DoubleVar(value=1.0)
        V.auto = tk.BooleanVar(value=False)
        V.font_search = tk.StringVar(value="")
        self._auto_vars = [
            V.mode,
            V.seed,
            V.circle,
            V.min_size,
            V.safe_zone,
            V.safe_margin,
            V.ornaments,
            V.density,
            V.orb_count,
            V.bg_chars,
            V.big_char,
            V.shape,
            V.shape_file,
            V.fill_size,
            V.fill_max,
            V.fill_attempts,
            V.fill_accent,
            V.outline_accent,
            V.use_hira,
            V.use_kata,
            V.use_kanji,
            V.kanji_set,
            V.w_hira,
            V.w_kata,
            V.w_kanji,
            V.extra,
            V.hue,
            V.sat,
            V.bright,
        ]
        for v in self._auto_vars:
            v.trace_add("write", lambda *_: self._changed())
        V.guide.trace_add("write", lambda *_: self._draw_preview())  # display only, no new render

    # ------------------------------------------------------------------- UI
    def _build(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        left = ttk.Frame(self, padding=(8, 8, 4, 8))
        left.grid(row=0, column=0, sticky="ns")
        right = ttk.Frame(self, padding=(4, 8, 8, 8))
        right.grid(row=0, column=1, sticky="nsew")

        self.panel = ScrollPanel(left, PANEL_WIDTH)
        self.panel.pack(fill="y", expand=True)
        self._build_design(self.panel.inner)
        self._build_right(right)

    def _build_design(self, parent):
        row = ttk.Frame(parent)
        row.pack(fill="x")
        ttk.Label(row, text="Design:").pack(side="left")
        for text, val in (("Eye", "eye"), ("Glyph fill", "glyphfill")):
            ttk.Radiobutton(row, text=text, variable=self.mode, value=val, command=self._on_mode_selected).pack(
                side="left", padx=8
            )
        head = ttk.Frame(parent)
        head.pack(fill="x")
        self.sec_mode = Section(parent, "Eye options")
        sec_font = Section(parent, "Font & characters", opened=False)
        sec_color = Section(parent, "Color", opened=False)
        sec_output = Section(parent, "Output & safe zone")
        for sec in (self.sec_mode, sec_font, sec_color, sec_output):
            sec.pack(fill="x", pady=(6, 0))
        self._build_mode_options(self.sec_mode.body)
        self._build_font(sec_font.body)
        self._build_color(sec_color.body)
        self._build_output(sec_output.body)

        f = head
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(3, 0))
        ttk.Label(row, text="Seed (layout):").pack(side="left")
        ttk.Spinbox(row, from_=0, to=999999, textvariable=self.seed, width=8).pack(side="left", padx=6)
        ttk.Button(row, text="Random seed", command=self._random_seed).pack(side="left")

    def _build_output(self, f):
        ttk.Checkbutton(f, text="Circle crop (transparent PNG)", variable=self.circle).pack(anchor="w", pady=(3, 0))
        eb = ttk.LabelFrame(f, text="Export", padding=8)
        eb.pack(fill="x", pady=(3, 0))
        er = ttk.Frame(eb)
        er.pack(fill="x")
        ttk.Label(er, text="Saved size (px):").pack(side="left")
        ttk.Combobox(
            er, textvariable=self.export_size, values=[str(n) for n in EXPORT_SIZES], width=6, state="readonly"
        ).pack(side="left", padx=6)
        zb = ttk.LabelFrame(f, text="Safe zone (content is not cut off)", padding=8)
        zb.pack(fill="x", pady=(3, 0))
        r = ttk.Frame(zb)
        r.pack(fill="x")
        for text, val in (("Off", "off"), ("Square", "square"), ("Circle", "circle")):
            ttk.Radiobutton(r, text=text, variable=self.safe_zone, value=val, command=self._on_safe_zone).pack(
                side="left", padx=(0, 10)
            )
        Slider(zb, "Margin (% of side)", self.safe_margin, 0, 20, 0.5, "{:.1f}").pack(fill="x", pady=(4, 0))
        ttk.Checkbutton(zb, text="Guides (blue: crop, yellow: zone)", variable=self.guide).pack(anchor="w")
        Slider(f, "Min size (0 = auto)", self.min_size, 0, 14).pack(fill="x", pady=(3, 0))

    def _build_mode_options(self, f):
        self.eye_box = ttk.Frame(f)
        r = ttk.Frame(self.eye_box)
        r.pack(fill="x")
        ttk.Label(r, text="Outer ornaments:").pack(side="left")
        ttk.Combobox(r, textvariable=self.ornaments, values=["none", "rings", "full"], width=8, state="readonly").pack(
            side="left", padx=6
        )
        Slider(self.eye_box, "Density", self.density, 100000, 800000, 50000, "{:,.0f}").pack(fill="x", pady=2)
        Slider(self.eye_box, "Orb count", self.orb_count, 0, 40).pack(fill="x", pady=2)
        ttk.Checkbutton(self.eye_box, text="Fill background with faint characters", variable=self.bg_chars).pack(
            anchor="w"
        )
        ttk.Label(self.eye_box, text="none = plain, rings = rings + orbs, full = + rays", foreground="gray").pack(
            anchor="w"
        )

        self.glyph_box = ttk.Frame(f)
        r = ttk.Frame(self.glyph_box)
        r.pack(fill="x")
        ttk.Label(r, text="Large character:").pack(side="left")
        ttk.Entry(r, textvariable=self.big_char, width=4).pack(side="left", padx=6)
        ttk.Label(r, text="(empty = random)", foreground="gray").pack(side="left")
        r = ttk.Frame(self.glyph_box)
        r.pack(fill="x", pady=(4, 0))
        ttk.Label(r, text="Template:").pack(side="left")
        ttk.Combobox(r, textvariable=self.shape, values=list(SHAPE_LABELS.values()), width=16, state="readonly").pack(
            side="left", padx=6
        )
        ttk.Button(r, text="Load JSON", command=self.load_shape_file).pack(side="left")
        r = ttk.Frame(self.glyph_box)
        r.pack(fill="x", pady=(4, 0))
        ttk.Label(r, text="Fill size:").pack(side="left")
        ttk.Combobox(
            r, textvariable=self.fill_size, values=list(FILL_SIZE_LABELS.values()), width=30, state="readonly"
        ).pack(side="left", padx=6)
        Slider(self.glyph_box, "Largest fill (px)", self.fill_max, 12, 80).pack(fill="x", pady=2)
        Slider(self.glyph_box, "Attempts (density)", self.fill_attempts, 10000, 150000, 10000, "{:,.0f}").pack(
            fill="x", pady=2
        )
        Slider(self.glyph_box, "Accented fill (%)", self.fill_accent, 0, 50, 1).pack(fill="x", pady=2)
        ttk.Checkbutton(self.glyph_box, text="Accented outline on large character", variable=self.outline_accent).pack(
            anchor="w"
        )
        ttk.Label(self.glyph_box, text="Smallest: the 'Min size' slider (0 = 6 px).", foreground="gray").pack(
            anchor="w"
        )

    def _build_font(self, f):
        ttk.Label(f, text="Japanese fonts on this system", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        r = ttk.Frame(f)
        r.pack(fill="x", pady=(4, 2))
        ttk.Label(r, text="Search:").pack(side="left")
        e = ttk.Entry(r, textvariable=self.font_search)
        e.pack(side="left", fill="x", expand=True, padx=6)
        self.font_search.trace_add("write", lambda *_: self._filter_fonts())

        lf = ttk.Frame(f)
        lf.pack(fill="both", expand=False)
        self.font_list = tk.Listbox(lf, height=9, exportselection=False, activestyle="none")
        sb = ttk.Scrollbar(lf, orient="vertical", command=self.font_list.yview)
        self.font_list.config(yscrollcommand=sb.set)
        self.font_list.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.font_list.bind("<<ListboxSelect>>", self._on_font_select)

        self.font_info = ttk.Label(f, text="Scanning fonts...", foreground="gray", wraplength=SAMPLE_WIDTH)
        self.font_info.pack(anchor="w", pady=(4, 2))
        self.font_sample = tk.Label(f, bg="#15151c", height=3)
        self.font_sample.pack(fill="x")
        r = ttk.Frame(f)
        r.pack(fill="x", pady=4)
        ttk.Button(r, text="Rescan", command=lambda: self._scan_fonts_async(False)).pack(side="left")
        ttk.Button(r, text="Add font folder", command=self._add_font_dir).pack(side="left", padx=6)

        ttk.Separator(f).pack(fill="x", pady=6)
        ttk.Label(f, text="Characters", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        ttk.Checkbutton(f, text="Hiragana (46 basic)", variable=self.use_hira).pack(anchor="w")
        ttk.Checkbutton(f, text="Katakana (46 basic)", variable=self.use_kata).pack(anchor="w")
        r = ttk.Frame(f)
        r.pack(fill="x")
        ttk.Checkbutton(r, text="Kanji:", variable=self.use_kanji).pack(side="left")
        ttk.Combobox(r, textvariable=self.kanji_set, values=list(KANJI_SETS), width=12, state="readonly").pack(
            side="left", padx=6
        )
        Slider(f, "Hiragana ratio", self.w_hira, 0, 5, 0.5, "{:.1f}").pack(fill="x")
        Slider(f, "Katakana ratio", self.w_kata, 0, 5, 0.5, "{:.1f}").pack(fill="x")
        Slider(f, "Kanji ratio", self.w_kanji, 0, 5, 0.5, "{:.1f}").pack(fill="x")
        r = ttk.Frame(f)
        r.pack(fill="x", pady=(4, 0))
        ttk.Label(r, text="Extra characters:").pack(side="left")
        ttk.Entry(r, textvariable=self.extra).pack(side="left", fill="x", expand=True, padx=6)
        ttk.Label(f, text="Characters missing from the font are skipped automatically.", foreground="gray").pack(
            anchor="w"
        )

    def _build_color(self, f):
        r = ttk.Frame(f)
        r.pack(fill="x")
        ttk.Label(r, text="Preset:").pack(side="left")
        cb = ttk.Combobox(r, textvariable=self.preset, values=theme_names("eye"), width=19, state="readonly")
        cb.pack(side="left", padx=6)
        self.theme_box = cb
        cb.bind("<<ComboboxSelected>>", lambda e: self._apply_preset())
        ttk.Button(r, text="Random theme", command=self._random_theme).pack(side="left")

        grid = ttk.LabelFrame(f, text="Color (click a box to change)", padding=6)
        grid.pack(fill="x", pady=8)
        self.swatches, self.color_rows = {}, {}
        for i, (key, label) in enumerate(COLOR_FIELDS):
            name = ttk.Label(grid, text=label, width=24)
            name.grid(row=i, column=0, sticky="w", pady=1)
            sw = Swatch(grid, getattr(self.theme, key), lambda k=key: self._pick_color(k))
            sw.grid(row=i, column=1, padx=6, pady=1)
            hx = ttk.Label(grid, text="", width=9, foreground="gray")
            hx.grid(row=i, column=2)
            self.swatches[key] = (sw, hx)
            self.color_rows[key] = (name, sw, hx)

        adj = ttk.LabelFrame(f, text="Adjust all colors", padding=6)
        adj.pack(fill="x", pady=8)
        Slider(adj, "Hue shift (degrees)", self.hue, -180, 180, 5).pack(fill="x")
        Slider(adj, "Saturation", self.sat, 0, 2, 0.05, "{:.2f}").pack(fill="x")
        Slider(adj, "Brightness", self.bright, 0.3, 1.6, 0.05, "{:.2f}").pack(fill="x")
        ttk.Button(adj, text="Reset adjustments", command=self._reset_adjust).pack(anchor="e", pady=(4, 0))
        self._refresh_swatches()

    def _build_right(self, right):
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)
        holder = ttk.Frame(right, width=PREVIEW, height=PREVIEW)
        holder.grid(row=0, column=0)
        holder.grid_propagate(False)
        holder.columnconfigure(0, weight=1)
        holder.rowconfigure(0, weight=1)
        self.preview = tk.Label(holder, bg="#2b2b2b", text="No preview yet", fg="#aaaaaa")
        self.preview.grid(row=0, column=0, sticky="nsew")

        self.pbar = ttk.Progressbar(right, maximum=1.0)
        self.pbar.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self.status = ttk.Label(right, text="", anchor="w")
        self.status.grid(row=2, column=0, sticky="ew")

        bar = ttk.Frame(right)
        bar.grid(row=3, column=0, sticky="ew", pady=6)
        self.btn_gen = ttk.Button(bar, text="Create preview", command=self.generate)
        self.btn_gen.pack(side="left")
        self.btn_cancel = ttk.Button(bar, text="Cancel", command=self._cancel, state="disabled")
        self.btn_cancel.pack(side="left", padx=4)
        ttk.Checkbutton(bar, text="Auto-preview", variable=self.auto).pack(side="left", padx=8)
        ttk.Button(bar, text="Save PNG", command=self.save_png).pack(side="right")
        ttk.Button(bar, text="All sizes + .ico", command=self.save_all_sizes).pack(side="right", padx=4)
        pr = ttk.Frame(right)
        pr.grid(row=4, column=0, sticky="w", pady=(6, 0))
        ttk.Button(pr, text="Load preset", command=self.load_preset).pack(side="left")
        ttk.Button(pr, text="Save preset", command=self.save_preset).pack(side="left", padx=4)
        ttk.Button(pr, text="Copy CLI", command=self.copy_cli).pack(side="left")

    # --------------------------------------------------------------- helpers
    def _set_status(self, msg):
        self.status.config(text=msg)

    def _on_mode_selected(self):
        """Switching the design returns every setting to the default of the chosen design."""
        mode = self.mode.get()
        if mode != self.current_mode:  # clicking the active design again keeps the settings
            self.apply_options(Options(mode=mode))
            self._set_status("Settings returned to defaults. Press 'Create preview'.")

    def _on_mode(self):
        """Show what belongs to the current design; a design change also drops the preview and view settings."""
        mode = self.mode.get()
        if mode != self.current_mode:
            self.current_mode = mode
            self._discard_preview()
            self.auto.set(False)
            self.guide.set(True)
            self.font_search.set("")
        eye = mode == "eye"
        self.eye_box.pack_forget()
        self.glyph_box.pack_forget()
        (self.eye_box if eye else self.glyph_box).pack(fill="x")
        self.sec_mode.title = "Eye options" if eye else "Glyph fill options"
        self.sec_mode._apply()
        self.theme_box.config(values=theme_names(mode))
        labels = dict(COLOR_FIELDS if eye else GLYPH_COLOR_FIELDS)
        for key, row in self.color_rows.items():
            for widget in row:
                widget.grid() if key in labels else widget.grid_remove()
            if key in labels:
                row[0].config(text=labels[key])

    def _discard_preview(self):
        """Remove the shown image and stop or ignore a render of the previous design."""
        self.epoch += 1
        self.cancel.set()
        self._pending = False
        if self._auto_job:
            self.after_cancel(self._auto_job)
            self._auto_job = None
        self.image = self.image_opts = self.photo = None
        self.preview.config(image="", text="No preview yet")
        self.pbar["value"] = 0

    def _on_safe_zone(self):
        """Change the zone shape: margin returns to that shape's default (8 square, 6 circle)."""
        shape = self.safe_zone.get()
        if shape in SAFE_DEFAULT_MARGIN:
            self.safe_margin.set(SAFE_DEFAULT_MARGIN[shape])

    def _random_seed(self):
        self.seed.set(random.randint(1, 99999))

    def _changed(self):
        if self._building or not self.auto.get():
            return
        if self._auto_job:
            self.after_cancel(self._auto_job)
        self._auto_job = self.after(800, self._auto_fire)

    def _auto_fire(self):
        self._auto_job = None
        if self.busy:
            self._pending = True
        else:
            self.generate()

    # ---------------------------------------------------------------- fonts
    def _scan_fonts_async(self, use_cache=True):
        self.font_info.config(text="Scanning fonts...")

        def work():
            infos = fontlib.scan_fonts(use_cache=use_cache, progress=lambda f, n: self.q.put(("fontprog", f, n)))
            self.q.put(("fonts", infos))

        threading.Thread(target=work, daemon=True).start()

    def _filter_fonts(self):
        q = self.font_search.get().lower().strip()
        self.font_view = [f for f in self.fonts if q in f"{f.family} {f.style}".lower()]
        self.font_list.delete(0, "end")
        self.font_list.insert("end", "(Automatic)")
        for f in self.font_view:
            self.font_list.insert("end", f.label)
        self._select_current_font()

    def _select_current_font(self):
        self.font_list.selection_clear(0, "end")
        idx = 0
        for i, f in enumerate(self.font_view):
            if f.path == self.font_path and f.index == self.font_index:
                idx = i + 1
                break
        self.font_list.selection_set(idx)
        self.font_list.see(idx)

    def _on_font_select(self, _e=None):
        sel = self.font_list.curselection()
        if not sel:
            return
        i = sel[0]
        if i == 0:
            self.font_path, self.font_index = "", 0
        else:
            fi = self.font_view[i - 1]
            self.font_path, self.font_index = fi.path, fi.index
        self._update_font_sample()
        self._changed()

    def _update_font_sample(self):
        try:
            if self.font_path:
                path, idx = self.font_path, self.font_index
                fi = next((f for f in self.fonts if f.path == path and f.index == idx), None)
                info = os.path.basename(path)
                if fi:
                    info += f" | kanji {round(fi.kanji * 100)}% | kana {round(fi.kana * 100)}%"
                self.font_info.config(text=info)
            else:
                path, idx = fontlib.default_font()
                self.font_info.config(text="Automatic: " + os.path.basename(path))
            im = Image.new("RGB", (SAMPLE_WIDTH, 56), "#15151c")
            ImageDraw.Draw(im).text(
                (SAMPLE_WIDTH / 2, 28),
                SAMPLE_TEXT,
                font=fontlib.load_pil_font(path, idx, 30),
                fill="#f0f0f5",
                anchor="mm",
            )
            self._sample_photo = ImageTk.PhotoImage(im)
            self.font_sample.config(image=self._sample_photo, height=56)
        except Exception as e:  # broken or missing font
            self.font_info.config(text=f"Cannot open font: {e}")

    def _add_font_dir(self):
        d = filedialog.askdirectory(title="Choose a folder with fonts (.ttf/.otf/.ttc)")
        if d:
            fontlib.add_font_dir(d)
            self._scan_fonts_async(use_cache=True)

    # --------------------------------------------------------------- colors
    def _refresh_swatches(self):
        for key, (sw, hx) in self.swatches.items():
            c = getattr(self.theme, key)
            sw.set(c)
            hx.config(text=rgb_to_hex(c))

    def _pick_color(self, key):
        cur = rgb_to_hex(getattr(self.theme, key))
        rgb, hx = colorchooser.askcolor(color=cur, title="Choose color", parent=self)
        if hx:
            setattr(self.theme, key, hex_to_rgb(hx))
            self._refresh_swatches()
            self._changed()

    def _apply_preset(self):
        self.theme = get_theme(self.preset.get())
        self._refresh_swatches()
        self._changed()

    def _random_theme(self):
        self.theme = random_theme(random.randint(1, 99999))
        self.preset.set("")
        self._refresh_swatches()
        self._changed()

    def _reset_adjust(self):
        self.hue.set(0.0)
        self.sat.set(1.0)
        self.bright.set(1.0)

    # -------------------------------------------------------------- options
    def collect(self):
        o = Options()
        o.mode = self.mode.get()
        o.seed = int(self.seed.get())
        o.font_path, o.font_index = self.font_path, self.font_index
        o.kanji_set = self.kanji_set.get()
        o.use_hiragana, o.use_katakana, o.use_kanji = self.use_hira.get(), self.use_kata.get(), self.use_kanji.get()
        o.weights = (self.w_hira.get(), self.w_kata.get(), self.w_kanji.get())
        o.extra_chars = self.extra.get()
        o.theme = self.theme.adjusted(self.hue.get(), self.sat.get(), self.bright.get()).copy()
        o.circle = self.circle.get()
        o.export_size = int(self.export_size.get())
        o.min_size = int(self.min_size.get())
        o.safe_zone = self.safe_zone.get()
        o.safe_margin = float(self.safe_margin.get())
        o.ornaments = self.ornaments.get()
        o.density = int(self.density.get())
        o.orb_count = int(self.orb_count.get())
        o.bg_chars = self.bg_chars.get()
        o.big_char = self.big_char.get().strip()[:1]
        o.shape = next((k for k, v in SHAPE_LABELS.items() if v == self.shape.get()), "")
        o.shape_file = self.shape_file.get()
        o.fill_size = next((k for k, v in FILL_SIZE_LABELS.items() if v == self.fill_size.get()), d_fill_size())
        o.fill_max = int(self.fill_max.get())
        o.fill_attempts = int(self.fill_attempts.get())
        o.fill_accent = float(self.fill_accent.get()) / 100.0
        o.outline_accent = self.outline_accent.get()
        return o

    def apply_options(self, o):
        self._building = True
        try:
            self.mode.set(o.mode)
            self.seed.set(o.seed)
            self.font_path, self.font_index = o.font_path, o.font_index
            self.kanji_set.set(o.kanji_set)
            self.use_hira.set(o.use_hiragana)
            self.use_kata.set(o.use_katakana)
            self.use_kanji.set(o.use_kanji)
            self.w_hira.set(o.weights[0])
            self.w_kata.set(o.weights[1])
            self.w_kanji.set(o.weights[2])
            self.extra.set(o.extra_chars)
            self.theme = o.theme.copy()
            self.preset.set(o.theme.name if o.theme.name in theme_names(o.mode) else "")
            self._reset_adjust()
            self.circle.set(o.circle)
            self.export_size.set(str(o.export_size))
            self.min_size.set(o.min_size)
            self.safe_zone.set(o.safe_zone)
            self.safe_margin.set(
                o.safe_margin if o.safe_margin is not None else SAFE_DEFAULT_MARGIN.get(o.safe_zone, 8.0)
            )
            self.ornaments.set(o.ornaments)
            self.density.set(o.density)
            self.orb_count.set(o.orb_count)
            self.bg_chars.set(o.bg_chars)
            self.big_char.set(o.big_char)
            self.shape.set(SHAPE_LABELS.get(o.shape, SHAPE_LABELS[""]))
            self.shape_file.set(o.shape_file)
            self.fill_size.set(FILL_SIZE_LABELS.get(o.fill_size, FILL_SIZE_LABELS[d_fill_size()]))
            self.fill_max.set(o.fill_max)
            self.fill_attempts.set(o.fill_attempts)
            self.fill_accent.set(round(o.fill_accent * 100))
            self.outline_accent.set(o.outline_accent)
        finally:
            self._building = False
        self._on_mode()
        self._refresh_swatches()
        self._select_current_font()
        self._update_font_sample()

    # ------------------------------------------------------------ rendering
    def _set_busy(self, busy):
        self.busy = busy
        self.btn_gen.config(state="disabled" if busy else "normal")
        self.btn_cancel.config(state="normal" if busy else "disabled")

    def _progress_cb(self, frac, msg):
        self.q.put(("progress", frac, msg))

    def generate(self):
        if self.busy:
            return
        try:
            o = self.collect()
        except tk.TclError:
            messagebox.showerror("Invalid input", "A number field is empty or wrong.")
            return
        self._render_opts = o
        self._render_epoch = self.epoch
        self.cancel.clear()
        self._set_busy(True)
        self._set_status("Starting...")

        def work():
            try:
                img = render(o, progress=self._progress_cb, cancel=self.cancel)
                self.q.put(("done", img))
            except Cancelled:
                self.q.put(("cancelled",))
            except Exception as e:
                self.q.put(("error", str(e)))

        threading.Thread(target=work, daemon=True).start()

    def _cancel(self):
        self.cancel.set()
        self._set_status("Cancelling...")

    def _flatten(self, img, size):
        """Image for display; RGBA is pasted on a gray background."""
        im = img.resize((size, size), Image.LANCZOS)
        if im.mode == "RGBA":
            bg = Image.new("RGBA", im.size, "#2b2b2b")
            im = Image.alpha_composite(bg, im)
        return im.convert("RGB")

    def _show(self, img, opts):
        self.image, self.image_opts = img, opts
        self._draw_preview()

    def _draw_preview(self):
        if self.image is None:
            return
        im = self._flatten(self.image, PREVIEW)
        if self.guide.get():
            self._draw_guides(im, self.image_opts)
        self.photo = ImageTk.PhotoImage(im)
        self.preview.config(image=self.photo, text="")

    @staticmethod
    def _draw_guides(im, o):
        """Guide lines only on the display copy; self.image and PNG files are unchanged."""
        k, c = PREVIEW / S, PREVIEW / 2
        d = ImageDraw.Draw(im)
        d.ellipse((0, 0, PREVIEW - 1, PREVIEW - 1), outline="#00d5ff")  # platform circle crop edge
        zone = safe_zone_px(o)
        if zone is not None:
            box = (c - zone * k, c - zone * k, c + zone * k, c + zone * k)
            (d.rectangle if o.safe_zone == "square" else d.ellipse)(box, outline="#ffd400")

    def _poll(self):
        try:
            while True:
                msg = self.q.get_nowait()
                kind = msg[0]
                stale = self._render_epoch != self.epoch
                if stale and kind == "progress":
                    continue
                if stale and kind in ("done", "cancelled", "error"):
                    self._finish("Settings returned to defaults. Press 'Create preview'.")
                elif kind == "progress":
                    self.pbar["value"] = msg[1]
                    self._set_status(msg[2])
                elif kind == "done":
                    self._show(msg[1], self._render_opts)
                    self._finish("Done. Adjust options and create again, or save the PNG.")
                elif kind == "cancelled":
                    self._finish("Cancelled.")
                elif kind == "error":
                    self._finish("Failed.")
                    messagebox.showerror("Could not create image", msg[1])
                elif kind == "fontprog":
                    self.font_info.config(text=f"Scanning fonts... {round(msg[1] * 100)}%")
                elif kind == "fonts":
                    self.fonts = msg[1]
                    self._filter_fonts()
                    self._update_font_sample()
                    self.font_info.config(
                        text=self.font_info.cget("text") + f"  |  {len(self.fonts)} Japanese fonts found"
                    )
        except queue.Empty:
            pass
        self.after(60, self._poll)

    def _finish(self, status):
        self._set_busy(False)
        self.pbar["value"] = 0
        self._set_status(status)
        if self._pending:
            self._pending = False
            self.generate()

    # ------------------------------------------------------------------ I/O
    def save_png(self):
        if self.image is None:
            messagebox.showinfo("No image yet", "Create a preview first.")
            return
        size = int(self.export_size.get())
        p = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png")],
            initialfile=f"{self.mode.get()}_{self.seed.get()}.png",
        )
        if p:
            save_png(self.image, p, size)
            self._set_status(f"Saved ({size} px): {p}")

    def save_all_sizes(self):
        """Save every size of the shown image (NAME_16.png to NAME_1024.png) and NAME.ico."""
        if self.image is None:
            messagebox.showinfo("No image yet", "Create a preview first.")
            return
        p = filedialog.asksaveasfilename(
            title="Base file name (size is appended)",
            defaultextension=".png",
            filetypes=[("PNG", "*.png")],
            initialfile=f"{self.mode.get()}_{self.seed.get()}.png",
        )
        if not p:
            return
        pngs, ico = sized_paths(p)
        existing = [q for q in (*pngs.values(), ico) if os.path.exists(q)]
        if existing and not messagebox.askyesno(
            "Overwrite file?",
            "These files exist and will be overwritten:\n" + "\n".join(map(os.path.basename, existing)),
        ):
            return
        done = save_all(self.image, p)
        self._set_status(f"Saved {len(done)} files: {os.path.basename(ico)} and a PNG per size")

    def load_shape_file(self):
        """Choose a custom shape JSON file; it is checked first so format errors show at once."""
        p = filedialog.askopenfilename(filetypes=[("JSON shape", "*.json"), ("All files", "*.*")])
        if not p:
            return
        try:
            load_shape_file(p)
        except ValueError as e:
            messagebox.showerror("Invalid shape", str(e))
            return
        self.shape_file.set(p)
        self.shape.set(SHAPE_LABELS[CUSTOM])

    def copy_cli(self):
        cmd = to_cli(self.collect())
        self.clipboard_clear()
        self.clipboard_append(cmd)
        self._set_status("CLI command copied to clipboard.")

    def save_preset(self):
        p = filedialog.asksaveasfilename(
            defaultextension=".json", filetypes=[("Preset JSON", "*.json")], initialfile="preset.json"
        )
        if p:
            save_preset(p, self.collect())
            self._set_status(f"Preset saved: {p}")

    def load_preset(self):
        p = filedialog.askopenfilename(filetypes=[("Preset JSON", "*.json")])
        if p:
            try:
                notes = []
                self.apply_options(load_preset(p, warn=notes.append))
                self._set_status(f"Preset loaded: {os.path.basename(p)}")
                if notes:
                    messagebox.showwarning("Old preset", "\n".join(notes))
            except Exception as e:
                messagebox.showerror("Invalid preset", str(e))

    def _quit(self):
        self.cancel.set()
        self.destroy()


def run():
    App().mainloop()


if __name__ == "__main__":
    run()
