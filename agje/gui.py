"""Antarmuka grafis sederhana (Tkinter). Jalankan: python gui.py"""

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
from .core import SAFE_DEFAULT_MARGIN, Cancelled, Options, S, compare_backends, render, safe_zone_px
from .export import EXPORT_SIZES, save_all, save_png, sized_paths
from .skeleton import INSTALL_HINT, has_skimage
from .themes import COLOR_FIELDS, DEFAULT_THEME, PRESETS, get_theme, hex_to_rgb, random_theme, rgb_to_hex

PREVIEW = 460
THUMB = 118
N_VARIANTS = 6
STROKE_LABELS = {
    "fill_mode": ("Cara mengisi", {"area": "Isi area (acak)", "stroke": "Ikuti goresan"}),
    "stroke_layout": ("Susunan", {"single": "Satu deret", "lanes": "Beberapa lajur"}),
    "stroke_orient": ("Arah huruf", {"rotate": "Ikut arah goresan", "upright": "Selalu tegak"}),
    "skeleton": ("Penipisan", {"a": "A (bawaan)", "b": "B (scikit-image)"}),
}
COMPARE = 430
SAMPLE_TEXT = "あいう アイウ 漢字 峠 渦"
FILL_SIZE_LABELS = {"random": "Acak (terkecil sampai terbesar)", "depth": "Menurut kedalaman goresan"}


def d_fill_size():
    """Nilai bawaan ukuran pengisi (dari Options), dipakai bila pilihan di GUI tidak dikenal."""
    return Options().fill_size


class Slider(ttk.Frame):
    """Label + slider + nilai, terhubung ke tk.IntVar / tk.DoubleVar."""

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
    """Kotak warna yang bisa diklik."""

    def __init__(self, parent, color, command):
        super().__init__(parent, width=7, relief="ridge", bd=2, cursor="hand2")
        self.bind("<Button-1>", lambda e: command())
        self.set(color)

    def set(self, color):
        self.color = tuple(color)
        self.config(bg=rgb_to_hex(self.color))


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
        self.image_opts = None  # pengaturan yang dipakai untuk self.image (dasar garis panduan)
        self._render_opts = None
        self.photo = None
        self.thumbs = [None] * N_VARIANTS
        self.variants = [None] * N_VARIANTS
        self.q = queue.Queue()
        self.cancel = threading.Event()
        self.busy = False
        self._auto_job = None
        self._pending = False
        self._building = True

        self._make_vars()
        self._build()
        self._building = False
        self._on_mode()
        self.after(60, self._poll)
        self.protocol("WM_DELETE_WINDOW", self._quit)
        self._scan_fonts_async(use_cache=True)
        self._set_status("Siap. Tekan 'Buat preview'.")

    # ------------------------------------------------------------------ vars
    def _make_vars(self):
        d = Options()
        V = self
        V.mode = tk.StringVar(value="eye")
        V.seed = tk.IntVar(value=d.seed)
        V.circle = tk.BooleanVar(value=d.circle)
        V.transparent = tk.BooleanVar(value=d.transparent)
        V.export_size = tk.StringVar(value=str(d.export_size))  # tidak memicu render ulang: hanya saat menyimpan
        V.min_size = tk.IntVar(value=d.min_size)
        V.safe_zone = tk.StringVar(value=d.safe_zone)
        V.safe_margin = tk.DoubleVar(value=SAFE_DEFAULT_MARGIN["square"])
        V.guide = tk.BooleanVar(value=True)
        V.ornaments = tk.StringVar(value=d.ornaments)
        V.density = tk.IntVar(value=d.density)
        V.orb_count = tk.IntVar(value=d.orb_count)
        V.bg_chars = tk.BooleanVar(value=d.bg_chars)
        V.arms = tk.IntVar(value=d.arms)
        V.twist = tk.DoubleVar(value=d.twist)
        V.gap = tk.DoubleVar(value=d.gap)
        V.outer_radius = tk.IntVar(value=int(d.outer_radius))
        V.upright = tk.BooleanVar(value=d.upright)
        V.core_char = tk.StringVar(value=d.core_char)
        V.big_char = tk.StringVar(value=d.big_char)
        V.fill_size = tk.StringVar(value=FILL_SIZE_LABELS[d.fill_size])
        V.fill_max = tk.IntVar(value=d.fill_max)
        V.fill_attempts = tk.IntVar(value=d.fill_attempts)
        V.fill_accent = tk.DoubleVar(value=d.fill_accent * 100)  # persen di GUI, porsi 0..1 di Options
        V.outline_accent = tk.BooleanVar(value=d.outline_accent)
        V.stroke_vars = {k: tk.StringVar(value=labels[getattr(d, k)]) for k, (_, labels) in STROKE_LABELS.items()}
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
        V.variant_kind = tk.StringVar(value="Susunan (seed acak)")
        V.font_search = tk.StringVar(value="")
        self._auto_vars = [
            V.mode,
            V.seed,
            V.circle,
            V.transparent,
            V.min_size,
            V.safe_zone,
            V.safe_margin,
            V.ornaments,
            V.density,
            V.orb_count,
            V.bg_chars,
            V.arms,
            V.twist,
            V.gap,
            V.outer_radius,
            V.upright,
            V.core_char,
            V.big_char,
            V.fill_size,
            V.fill_max,
            V.fill_attempts,
            V.fill_accent,
            V.outline_accent,
            *V.stroke_vars.values(),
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
        V.guide.trace_add("write", lambda *_: self._draw_preview())  # hanya tampilan, tanpa render ulang

    # ------------------------------------------------------------------- UI
    def _build(self):
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        left = ttk.Frame(self, padding=(8, 8, 4, 8))
        left.grid(row=0, column=0, sticky="ns")
        right = ttk.Frame(self, padding=(4, 8, 8, 8))
        right.grid(row=0, column=1, sticky="nsew")

        nb = ttk.Notebook(left, width=400)
        nb.pack(fill="both", expand=True)
        self.nb = nb
        self.tab_design = ttk.Frame(nb, padding=8)
        self.tab_font = ttk.Frame(nb, padding=8)
        self.tab_color = ttk.Frame(nb, padding=8)
        nb.add(self.tab_design, text=" Desain ")
        nb.add(self.tab_font, text=" Font & Karakter ")
        nb.add(self.tab_color, text=" Warna ")
        self.tab_stroke = ttk.Frame(nb, padding=8)
        nb.add(self.tab_stroke, text=" Goresan ")
        self._build_design()
        self._build_font()
        self._build_color()
        self._build_stroke(self.tab_stroke)
        self._build_right(right)
        pr = ttk.Frame(left)
        pr.pack(fill="x", pady=(6, 0))
        ttk.Button(pr, text="Muat preset...", command=self.load_preset).pack(side="left")
        ttk.Button(pr, text="Simpan preset...", command=self.save_preset).pack(side="left", padx=4)

    def _build_design(self):
        f = self.tab_design
        row = ttk.Frame(f)
        row.pack(fill="x")
        ttk.Label(row, text="Desain:").pack(side="left")
        ttk.Radiobutton(row, text="Mata", variable=self.mode, value="eye", command=self._on_mode).pack(
            side="left", padx=8
        )
        ttk.Radiobutton(row, text="Vortex", variable=self.mode, value="vortex", command=self._on_mode).pack(
            side="left", padx=(0, 8)
        )
        ttk.Radiobutton(row, text="Isi huruf", variable=self.mode, value="glyphfill", command=self._on_mode).pack(
            side="left"
        )

        row = ttk.Frame(f)
        row.pack(fill="x", pady=(10, 0))
        ttk.Label(row, text="Seed (susunan):").pack(side="left")
        ttk.Spinbox(row, from_=0, to=999999, textvariable=self.seed, width=8).pack(side="left", padx=6)
        ttk.Button(row, text="Acak seed", command=self._random_seed).pack(side="left")

        ttk.Checkbutton(f, text="Potong bulat (PNG transparan)", variable=self.circle).pack(anchor="w", pady=(8, 0))
        eb = ttk.LabelFrame(f, text="Ekspor", padding=8)
        eb.pack(fill="x", pady=(8, 0))
        ttk.Checkbutton(eb, text="Latar transparan (render dua kali, lebih lambat)", variable=self.transparent).pack(
            anchor="w"
        )
        er = ttk.Frame(eb)
        er.pack(fill="x", pady=(4, 0))
        ttk.Label(er, text="Ukuran saat disimpan (px):").pack(side="left")
        ttk.Combobox(
            er, textvariable=self.export_size, values=[str(n) for n in EXPORT_SIZES], width=6, state="readonly"
        ).pack(side="left", padx=6)
        zb = ttk.LabelFrame(f, text="Zona aman (isi tidak terpotong)", padding=8)
        zb.pack(fill="x", pady=(8, 0))
        r = ttk.Frame(zb)
        r.pack(fill="x")
        for text, val in (("Mati", "off"), ("Persegi", "square"), ("Bulat", "circle")):
            ttk.Radiobutton(r, text=text, variable=self.safe_zone, value=val, command=self._on_safe_zone).pack(
                side="left", padx=(0, 10)
            )
        Slider(zb, "Margin (% sisi)", self.safe_margin, 0, 20, 0.5, "{:.1f}").pack(fill="x", pady=(4, 0))
        ttk.Checkbutton(zb, text="Garis panduan di preview", variable=self.guide).pack(anchor="w")
        ttk.Label(
            zb,
            text="Biru = batas potong bulat, kuning = zona aman. Garis hanya di tampilan, tidak ikut tersimpan.",
            foreground="gray",
            wraplength=350,
        ).pack(anchor="w")
        Slider(f, "Karakter terkecil (px)", self.min_size, 0, 14).pack(fill="x", pady=(8, 0))
        ttk.Label(f, text="0 = otomatis (mata 7, vortex 5, isi huruf 6)", foreground="gray").pack(anchor="w")

        self.eye_box = ttk.LabelFrame(f, text="Opsi mata", padding=8)
        r = ttk.Frame(self.eye_box)
        r.pack(fill="x")
        ttk.Label(r, text="Ornamen luar:").pack(side="left")
        ttk.Combobox(r, textvariable=self.ornaments, values=["none", "rings", "full"], width=8, state="readonly").pack(
            side="left", padx=6
        )
        Slider(self.eye_box, "Kepadatan", self.density, 100000, 800000, 50000, "{:,.0f}").pack(fill="x", pady=2)
        Slider(self.eye_box, "Jumlah orb", self.orb_count, 0, 40).pack(fill="x", pady=2)
        ttk.Checkbutton(self.eye_box, text="Isi latar dengan karakter redup", variable=self.bg_chars).pack(anchor="w")
        ttk.Label(self.eye_box, text="none = polos, rings = cincin + orb, full = + sinar", foreground="gray").pack(
            anchor="w"
        )

        self.vortex_box = ttk.LabelFrame(f, text="Opsi vortex", padding=8)
        Slider(self.vortex_box, "Jumlah lengan", self.arms, 3, 24).pack(fill="x", pady=2)
        Slider(self.vortex_box, "Putaran (twist)", self.twist, 0.08, 0.40, 0.01, "{:.2f}").pack(fill="x", pady=2)
        Slider(self.vortex_box, "Jarak antar lengan", self.gap, 0.8, 2.0, 0.05, "{:.2f}").pack(fill="x", pady=2)
        Slider(self.vortex_box, "Radius luar", self.outer_radius, 400, 760, 10).pack(fill="x", pady=2)
        ttk.Checkbutton(self.vortex_box, text="Karakter tegak (tidak mengikuti spiral)", variable=self.upright).pack(
            anchor="w"
        )
        r = ttk.Frame(self.vortex_box)
        r.pack(fill="x", pady=(4, 0))
        ttk.Label(r, text="Karakter pusat:").pack(side="left")
        ttk.Entry(r, textvariable=self.core_char, width=4).pack(side="left", padx=6)
        ttk.Label(r, text="(kosong = tanpa)", foreground="gray").pack(side="left")

        self.glyph_box = ttk.LabelFrame(f, text="Opsi isi huruf", padding=8)
        r = ttk.Frame(self.glyph_box)
        r.pack(fill="x")
        ttk.Label(r, text="Huruf besar:").pack(side="left")
        ttk.Entry(r, textvariable=self.big_char, width=4).pack(side="left", padx=6)
        ttk.Label(r, text="(kosong = acak)", foreground="gray").pack(side="left")
        r = ttk.Frame(self.glyph_box)
        r.pack(fill="x", pady=(4, 0))
        ttk.Label(r, text="Ukuran pengisi:").pack(side="left")
        ttk.Combobox(
            r, textvariable=self.fill_size, values=list(FILL_SIZE_LABELS.values()), width=30, state="readonly"
        ).pack(side="left", padx=6)
        Slider(self.glyph_box, "Pengisi terbesar (px)", self.fill_max, 12, 80).pack(fill="x", pady=2)
        Slider(self.glyph_box, "Percobaan (kepadatan)", self.fill_attempts, 10000, 150000, 10000, "{:,.0f}").pack(
            fill="x", pady=2
        )
        Slider(self.glyph_box, "Pengisi beraksen (%)", self.fill_accent, 0, 50, 1).pack(fill="x", pady=2)
        ttk.Checkbutton(self.glyph_box, text="Garis tepi huruf besar beraksen", variable=self.outline_accent).pack(
            anchor="w"
        )
        ttk.Label(self.glyph_box, text="Terkecil: slider 'Karakter terkecil' (0 = 6 px).", foreground="gray").pack(
            anchor="w"
        )

    def _build_stroke(self, f):
        ttk.Label(f, text="Berlaku untuk desain 'Isi huruf'.", foreground="gray").pack(anchor="w", pady=(0, 6))
        for key, (title, labels) in STROKE_LABELS.items():
            r = ttk.Frame(f)
            r.pack(fill="x", pady=2)
            ttk.Label(r, text=f"{title}:", width=13).pack(side="left")
            ttk.Combobox(
                r, textvariable=self.stroke_vars[key], values=list(labels.values()), width=22, state="readonly"
            ).pack(side="left")
        self.btn_cmp = ttk.Button(f, text="Bandingkan A dan B", command=self.compare)
        self.btn_cmp.pack(anchor="w", pady=8)
        note = "Di mode goresan, 'Percobaan' tidak dipakai; 'Pengisi terbesar' hanya untuk lajur."
        ttk.Label(f, text=note, foreground="gray", wraplength=360).pack(anchor="w")

    def _build_font(self):
        f = self.tab_font
        ttk.Label(f, text="Font Jepang di sistem", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        r = ttk.Frame(f)
        r.pack(fill="x", pady=(4, 2))
        ttk.Label(r, text="Cari:").pack(side="left")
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

        self.font_info = ttk.Label(f, text="Memindai font...", foreground="gray", wraplength=370)
        self.font_info.pack(anchor="w", pady=(4, 2))
        self.font_sample = tk.Label(f, bg="#15151c", height=3)
        self.font_sample.pack(fill="x")
        r = ttk.Frame(f)
        r.pack(fill="x", pady=4)
        ttk.Button(r, text="Pindai ulang", command=lambda: self._scan_fonts_async(False)).pack(side="left")
        ttk.Button(r, text="Tambah folder font...", command=self._add_font_dir).pack(side="left", padx=6)

        ttk.Separator(f).pack(fill="x", pady=6)
        ttk.Label(f, text="Karakter", font=("TkDefaultFont", 10, "bold")).pack(anchor="w")
        ttk.Checkbutton(f, text="Hiragana (46 dasar)", variable=self.use_hira).pack(anchor="w")
        ttk.Checkbutton(f, text="Katakana (46 dasar)", variable=self.use_kata).pack(anchor="w")
        r = ttk.Frame(f)
        r.pack(fill="x")
        ttk.Checkbutton(r, text="Kanji:", variable=self.use_kanji).pack(side="left")
        ttk.Combobox(r, textvariable=self.kanji_set, values=list(KANJI_SETS), width=12, state="readonly").pack(
            side="left", padx=6
        )
        Slider(f, "Proporsi hiragana", self.w_hira, 0, 5, 0.5, "{:.1f}").pack(fill="x")
        Slider(f, "Proporsi katakana", self.w_kata, 0, 5, 0.5, "{:.1f}").pack(fill="x")
        Slider(f, "Proporsi kanji", self.w_kanji, 0, 5, 0.5, "{:.1f}").pack(fill="x")
        r = ttk.Frame(f)
        r.pack(fill="x", pady=(4, 0))
        ttk.Label(r, text="Karakter tambahan:").pack(side="left")
        ttk.Entry(r, textvariable=self.extra).pack(side="left", fill="x", expand=True, padx=6)
        ttk.Label(f, text="Karakter yang tidak ada di font otomatis dilewati.", foreground="gray").pack(anchor="w")

    def _build_color(self):
        f = self.tab_color
        r = ttk.Frame(f)
        r.pack(fill="x")
        ttk.Label(r, text="Preset:").pack(side="left")
        cb = ttk.Combobox(r, textvariable=self.preset, values=list(PRESETS), width=16, state="readonly")
        cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", lambda e: self._apply_preset())
        ttk.Button(r, text="Tema acak", command=self._random_theme).pack(side="left")

        grid = ttk.LabelFrame(f, text="Warna (klik kotak untuk mengubah)", padding=6)
        grid.pack(fill="x", pady=8)
        self.swatches = {}
        for i, (key, label) in enumerate(COLOR_FIELDS):
            rr, cc = divmod(i, 1)
            ttk.Label(grid, text=label, width=24).grid(row=i, column=0, sticky="w", pady=1)
            sw = Swatch(grid, getattr(self.theme, key), lambda k=key: self._pick_color(k))
            sw.grid(row=i, column=1, padx=6, pady=1)
            hx = ttk.Label(grid, text="", width=9, foreground="gray")
            hx.grid(row=i, column=2)
            self.swatches[key] = (sw, hx)

        arms = ttk.LabelFrame(f, text="Warna lengan vortex", padding=6)
        arms.pack(fill="x")
        self.arms_row = ttk.Frame(arms)
        self.arms_row.pack(side="left")
        ttk.Button(arms, text="+", width=3, command=self._add_arm).pack(side="left", padx=(8, 2))
        ttk.Button(arms, text="-", width=3, command=self._del_arm).pack(side="left")

        adj = ttk.LabelFrame(f, text="Penyesuaian semua warna", padding=6)
        adj.pack(fill="x", pady=8)
        Slider(adj, "Geser hue (derajat)", self.hue, -180, 180, 5).pack(fill="x")
        Slider(adj, "Saturasi", self.sat, 0, 2, 0.05, "{:.2f}").pack(fill="x")
        Slider(adj, "Kecerahan", self.bright, 0.3, 1.6, 0.05, "{:.2f}").pack(fill="x")
        ttk.Button(adj, text="Reset penyesuaian", command=self._reset_adjust).pack(anchor="e", pady=(4, 0))
        self._refresh_swatches()

    def _build_right(self, right):
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=1)
        holder = ttk.Frame(right, width=PREVIEW, height=PREVIEW)
        holder.grid(row=0, column=0)
        holder.grid_propagate(False)
        holder.columnconfigure(0, weight=1)
        holder.rowconfigure(0, weight=1)
        self.preview = tk.Label(holder, bg="#2b2b2b", text="Belum ada preview", fg="#aaaaaa")
        self.preview.grid(row=0, column=0, sticky="nsew")

        self.pbar = ttk.Progressbar(right, maximum=1.0)
        self.pbar.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self.status = ttk.Label(right, text="", anchor="w")
        self.status.grid(row=2, column=0, sticky="ew")

        bar = ttk.Frame(right)
        bar.grid(row=3, column=0, sticky="ew", pady=6)
        self.btn_gen = ttk.Button(bar, text="Buat preview", command=self.generate)
        self.btn_gen.pack(side="left")
        self.btn_cancel = ttk.Button(bar, text="Batalkan", command=self._cancel, state="disabled")
        self.btn_cancel.pack(side="left", padx=4)
        ttk.Checkbutton(bar, text="Auto-preview", variable=self.auto).pack(side="left", padx=8)
        ttk.Button(bar, text="Simpan PNG...", command=self.save_png).pack(side="right")
        ttk.Button(bar, text="Semua ukuran...", command=self.save_all_sizes).pack(side="right", padx=4)
        ttk.Button(bar, text="Salin CLI", command=self.copy_cli).pack(side="right")
        gal = ttk.LabelFrame(right, text="Galeri variasi (klik untuk memakai)", padding=6)
        gal.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        top = ttk.Frame(gal)
        top.pack(fill="x")
        ttk.Combobox(
            top,
            textvariable=self.variant_kind,
            state="readonly",
            width=22,
            values=["Susunan (seed acak)", "Warna (tema acak)"],
        ).pack(side="left")
        self.btn_var = ttk.Button(top, text=f"Buat {N_VARIANTS} variasi", command=self.generate_variants)
        self.btn_var.pack(side="left", padx=6)
        strip = ttk.Frame(gal)
        strip.pack(fill="x", pady=(6, 0))
        self.thumb_labels = []
        for i in range(N_VARIANTS):
            lb = tk.Label(strip, bg="#2b2b2b", cursor="hand2", bd=0)
            lb.grid(row=0, column=i, padx=2)
            lb.bind("<Button-1>", lambda e, i=i: self._pick_variant(i))
            self.thumb_labels.append(lb)
        self._blank_thumbs()

    def _blank_thumbs(self):
        blank = ImageTk.PhotoImage(Image.new("RGB", (THUMB, THUMB), "#2b2b2b"))
        self._blank = blank
        for lb in self.thumb_labels:
            lb.config(image=blank)

    # --------------------------------------------------------------- helpers
    def _set_status(self, msg):
        self.status.config(text=msg)

    def _on_mode(self):
        boxes = {"eye": self.eye_box, "vortex": self.vortex_box, "glyphfill": self.glyph_box}
        for box in boxes.values():
            box.pack_forget()
        boxes[self.mode.get()].pack(fill="x", pady=10)

    def _on_safe_zone(self):
        """Ganti bentuk zona: margin kembali ke bawaan bentuk itu (8 persegi, 6 bulat)."""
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
        self.font_info.config(text="Memindai font...")

        def work():
            infos = fontlib.scan_fonts(use_cache=use_cache, progress=lambda f, n: self.q.put(("fontprog", f, n)))
            self.q.put(("fonts", infos))

        threading.Thread(target=work, daemon=True).start()

    def _filter_fonts(self):
        q = self.font_search.get().lower().strip()
        self.font_view = [f for f in self.fonts if q in f"{f.family} {f.style}".lower()]
        self.font_list.delete(0, "end")
        self.font_list.insert("end", "(Otomatis)")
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
                    info += f"  |  kanji {round(fi.kanji * 100)}%  |  kana {round(fi.kana * 100)}%"
                self.font_info.config(text=info)
            else:
                path, idx = fontlib.default_font()
                self.font_info.config(text="Otomatis: " + os.path.basename(path))
            im = Image.new("RGB", (370, 56), "#15151c")
            ImageDraw.Draw(im).text(
                (185, 28), SAMPLE_TEXT, font=fontlib.load_pil_font(path, idx, 30), fill="#f0f0f5", anchor="mm"
            )
            self._sample_photo = ImageTk.PhotoImage(im)
            self.font_sample.config(image=self._sample_photo, height=56)
        except Exception as e:  # font rusak / tidak ada
            self.font_info.config(text=f"Font tidak bisa dibuka: {e}")

    def _add_font_dir(self):
        d = filedialog.askdirectory(title="Pilih folder berisi font (.ttf/.otf/.ttc)")
        if d:
            fontlib.add_font_dir(d)
            self._scan_fonts_async(use_cache=True)

    # --------------------------------------------------------------- colors
    def _refresh_swatches(self):
        for key, (sw, hx) in self.swatches.items():
            c = getattr(self.theme, key)
            sw.set(c)
            hx.config(text=rgb_to_hex(c))
        for w in self.arms_row.winfo_children():
            w.destroy()
        for i, c in enumerate(self.theme.arms):
            Swatch(self.arms_row, c, lambda i=i: self._pick_arm(i)).pack(side="left", padx=2)

    def _pick_color(self, key):
        cur = rgb_to_hex(getattr(self.theme, key))
        rgb, hx = colorchooser.askcolor(color=cur, title="Pilih warna", parent=self)
        if hx:
            setattr(self.theme, key, hex_to_rgb(hx))
            self._refresh_swatches()
            self._changed()

    def _pick_arm(self, i):
        cur = rgb_to_hex(self.theme.arms[i])
        rgb, hx = colorchooser.askcolor(color=cur, title="Warna lengan", parent=self)
        if hx:
            self.theme.arms[i] = hex_to_rgb(hx)
            self._refresh_swatches()
            self._changed()

    def _add_arm(self):
        if len(self.theme.arms) < 8:
            self.theme.arms.append(self.theme.accent)
            self._refresh_swatches()
            self._changed()

    def _del_arm(self):
        if len(self.theme.arms) > 1:
            self.theme.arms.pop()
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
        o.transparent = self.transparent.get()
        o.export_size = int(self.export_size.get())
        o.min_size = int(self.min_size.get())
        o.safe_zone = self.safe_zone.get()
        o.safe_margin = float(self.safe_margin.get())
        o.ornaments = self.ornaments.get()
        o.density = int(self.density.get())
        o.orb_count = int(self.orb_count.get())
        o.bg_chars = self.bg_chars.get()
        o.arms = int(self.arms.get())
        o.twist = float(self.twist.get())
        o.gap = float(self.gap.get())
        o.outer_radius = float(self.outer_radius.get())
        o.upright = self.upright.get()
        o.core_char = self.core_char.get()
        o.big_char = self.big_char.get().strip()[:1]
        o.fill_size = next((k for k, v in FILL_SIZE_LABELS.items() if v == self.fill_size.get()), d_fill_size())
        o.fill_max = int(self.fill_max.get())
        o.fill_attempts = int(self.fill_attempts.get())
        o.fill_accent = float(self.fill_accent.get()) / 100.0
        o.outline_accent = self.outline_accent.get()
        for key, (_, labels) in STROKE_LABELS.items():
            chosen = self.stroke_vars[key].get()
            setattr(o, key, next(k for k, v in labels.items() if v == chosen))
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
            self.preset.set(o.theme.name if o.theme.name in PRESETS else "")
            self._reset_adjust()
            self.circle.set(o.circle)
            self.transparent.set(o.transparent)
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
            self.arms.set(o.arms)
            self.twist.set(o.twist)
            self.gap.set(o.gap)
            self.outer_radius.set(int(o.outer_radius))
            self.upright.set(o.upright)
            self.core_char.set(o.core_char)
            self.big_char.set(o.big_char)
            self.fill_size.set(FILL_SIZE_LABELS.get(o.fill_size, FILL_SIZE_LABELS[d_fill_size()]))
            self.fill_max.set(o.fill_max)
            self.fill_attempts.set(o.fill_attempts)
            self.fill_accent.set(round(o.fill_accent * 100))
            self.outline_accent.set(o.outline_accent)
            for key, (_, labels) in STROKE_LABELS.items():
                self.stroke_vars[key].set(labels.get(getattr(o, key), next(iter(labels.values()))))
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
        self.btn_var.config(state="disabled" if busy else "normal")
        self.btn_cmp.config(state="disabled" if busy else "normal")
        self.btn_cancel.config(state="normal" if busy else "disabled")

    def _progress_cb(self, frac, msg):
        self.q.put(("progress", frac, msg))

    def generate(self):
        if self.busy:
            return
        try:
            o = self.collect()
        except tk.TclError:
            messagebox.showerror("Input tidak valid", "Ada kolom angka yang kosong atau salah.")
            return
        self._render_opts = o
        self.cancel.clear()
        self._set_busy(True)
        self._set_status("Memulai...")

        def work():
            try:
                img = render(o, progress=self._progress_cb, cancel=self.cancel)
                self.q.put(("done", img))
            except Cancelled:
                self.q.put(("cancelled",))
            except Exception as e:
                self.q.put(("error", str(e)))

        threading.Thread(target=work, daemon=True).start()

    def generate_variants(self):
        if self.busy:
            return
        try:
            base = self.collect()
        except tk.TclError:
            messagebox.showerror("Input tidak valid", "Ada kolom angka yang kosong atau salah.")
            return
        by_color = self.variant_kind.get().startswith("Warna")
        self.cancel.clear()
        self._set_busy(True)
        self.variants = [None] * N_VARIANTS
        self._blank_thumbs()

        def work():
            try:
                for i in range(N_VARIANTS):
                    o = base.copy()
                    if i > 0:
                        if by_color:
                            o.theme = random_theme(random.randint(1, 99999))
                        else:
                            o.seed = random.randint(1, 99999)
                    img = render(
                        o,
                        progress=lambda f, m, i=i: self._progress_cb(
                            (i + f) / N_VARIANTS, f"Variasi {i + 1}/{N_VARIANTS}: {m}"
                        ),
                        cancel=self.cancel,
                    )
                    self.q.put(("variant", i, img, o))
                self.q.put(("variants_done",))
            except Cancelled:
                self.q.put(("cancelled",))
            except Exception as e:
                self.q.put(("error", str(e)))

        threading.Thread(target=work, daemon=True).start()

    def compare(self):
        """Render dengan backend A dan B, lalu tampilkan berdampingan di jendela baru."""
        if self.busy:
            return
        if not has_skimage():
            messagebox.showinfo("scikit-image belum terpasang", f"Backend B bersifat opsional. Pasang: {INSTALL_HINT}")
            return
        try:
            o = self.collect()
        except tk.TclError:
            messagebox.showerror("Input tidak valid", "Ada kolom angka yang kosong atau salah.")
            return
        self.cancel.clear()
        self._set_busy(True)

        def work():
            try:
                self.q.put(("compared", compare_backends(o, progress=self._progress_cb, cancel=self.cancel)))
            except Cancelled:
                self.q.put(("cancelled",))
            except Exception as e:
                self.q.put(("error", str(e)))

        threading.Thread(target=work, daemon=True).start()

    def _show_comparison(self, results):
        win = tk.Toplevel(self)
        win.title("Perbandingan backend A dan B")
        win.photos = []
        for col, (backend, img, st) in enumerate(results):
            win.photos.append(ImageTk.PhotoImage(self._flatten(img, COMPARE)))
            tk.Label(win, image=win.photos[-1], bd=0).grid(row=0, column=col, padx=4, pady=4)
            text = (
                f"Backend {backend.upper()}: penipisan {st['skeleton_seconds']:.2f} dtk, total {st['total_seconds']:.1f} dtk\n"
                f"garis tengah {st['skeleton_px']} px, {st['paths']} jalur, {st['placed']} karakter"
            )
            ttk.Label(win, text=text, justify="center").grid(row=1, column=col, pady=(0, 8))

    def _cancel(self):
        self.cancel.set()
        self._set_status("Membatalkan...")

    def _flatten(self, img, size):
        """Gambar untuk ditampilkan; RGBA ditempel di latar abu-abu."""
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
        """Garis panduan hanya pada salinan tampilan; self.image dan berkas PNG tidak berubah."""
        k, c = PREVIEW / S, PREVIEW / 2
        d = ImageDraw.Draw(im)
        d.ellipse((0, 0, PREVIEW - 1, PREVIEW - 1), outline="#00d5ff")  # batas potong bulat platform
        zone = safe_zone_px(o)
        if zone is not None:
            box = (c - zone * k, c - zone * k, c + zone * k, c + zone * k)
            (d.rectangle if o.safe_zone == "square" else d.ellipse)(box, outline="#ffd400")

    def _pick_variant(self, i):
        v = self.variants[i]
        if not v:
            return
        img, o = v
        self.apply_options(o)
        self._show(img, o)
        self._set_status(f"Variasi {i + 1} dipakai (seed {o.seed}).")

    def _poll(self):
        try:
            while True:
                msg = self.q.get_nowait()
                kind = msg[0]
                if kind == "progress":
                    self.pbar["value"] = msg[1]
                    self._set_status(msg[2])
                elif kind == "done":
                    self._show(msg[1], self._render_opts)
                    self._finish("Selesai. Atur opsi lalu buat lagi, atau simpan PNG.")
                elif kind == "variant":
                    _, i, img, o = msg
                    self.variants[i] = (img, o)
                    self.thumbs[i] = ImageTk.PhotoImage(self._flatten(img, THUMB))
                    self.thumb_labels[i].config(image=self.thumbs[i])
                    if i == 0:
                        self._show(img, o)
                elif kind == "variants_done":
                    self._finish("Variasi selesai. Klik salah satu untuk memakainya.")
                elif kind == "compared":
                    self._show_comparison(msg[1])
                    self._finish("Perbandingan selesai. Pilih backend di 'Penipisan' untuk memakainya.")
                elif kind == "cancelled":
                    self._finish("Dibatalkan.")
                elif kind == "error":
                    self._finish("Gagal.")
                    messagebox.showerror("Gagal membuat gambar", msg[1])
                elif kind == "fontprog":
                    self.font_info.config(text=f"Memindai font... {round(msg[1] * 100)}%")
                elif kind == "fonts":
                    self.fonts = msg[1]
                    self._filter_fonts()
                    self._update_font_sample()
                    self.font_info.config(
                        text=self.font_info.cget("text") + f"  |  {len(self.fonts)} font Jepang ditemukan"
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
            messagebox.showinfo("Belum ada gambar", "Buat preview dulu.")
            return
        size = int(self.export_size.get())
        p = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png")],
            initialfile=f"{self.mode.get()}_{self.seed.get()}.png",
        )
        if p:
            save_png(self.image, p, size)
            self._set_status(f"Tersimpan ({size} px): {p}")

    def save_all_sizes(self):
        """Simpan ketiga ukuran dari gambar yang tampil: NAMA_1024.png, NAMA_512.png, NAMA_400.png."""
        if self.image is None:
            messagebox.showinfo("Belum ada gambar", "Buat preview dulu.")
            return
        p = filedialog.asksaveasfilename(
            title="Nama dasar berkas (ukuran ditambahkan di belakangnya)",
            defaultextension=".png",
            filetypes=[("PNG", "*.png")],
            initialfile=f"{self.mode.get()}_{self.seed.get()}.png",
        )
        if not p:
            return
        existing = [q for q in sized_paths(p).values() if os.path.exists(q)]
        if existing and not messagebox.askyesno(
            "Timpa berkas?", "Berkas ini sudah ada dan akan ditimpa:\n" + "\n".join(map(os.path.basename, existing))
        ):
            return
        done = save_all(self.image, p)
        self._set_status("Tersimpan: " + ", ".join(os.path.basename(q) for q in done))

    def copy_cli(self):
        cmd = to_cli(self.collect())
        self.clipboard_clear()
        self.clipboard_append(cmd)
        self._set_status("Perintah CLI disalin ke clipboard.")

    def save_preset(self):
        p = filedialog.asksaveasfilename(
            defaultextension=".json", filetypes=[("Preset JSON", "*.json")], initialfile="preset.json"
        )
        if p:
            save_preset(p, self.collect())
            self._set_status(f"Preset tersimpan: {p}")

    def load_preset(self):
        p = filedialog.askopenfilename(filetypes=[("Preset JSON", "*.json")])
        if p:
            try:
                self.apply_options(load_preset(p))
                self._set_status(f"Preset dimuat: {os.path.basename(p)}")
            except Exception as e:
                messagebox.showerror("Preset tidak valid", str(e))

    def _quit(self):
        self.cancel.set()
        self.destroy()


def run():
    App().mainloop()


if __name__ == "__main__":
    run()
