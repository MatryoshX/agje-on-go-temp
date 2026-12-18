"""Antarmuka baris perintah."""

import argparse
import json
import os
import shlex

from . import fonts as fontlib
from .charsets import KANJI_SETS
from .core import SAFE_ZONES, Options, render
from .export import EXPORT_SIZES, save_all, save_png
from .glyphfill import FILL_MODES, FILL_SIZES
from .skeleton import BACKENDS
from .strokefill import STROKE_LAYOUTS, STROKE_ORIENTS
from .themes import COLOR_KEYS, DEFAULT_THEME, PRESETS, get_theme, hex_to_rgb, random_theme, rgb_to_hex


# --------------------------------------------------------------------------
# Preset (simpan/muat semua pengaturan)
# --------------------------------------------------------------------------
def save_preset(path, opts):
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 1, "options": opts.to_dict()}, f, ensure_ascii=False, indent=2)


def load_preset(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return Options.from_dict(data.get("options", data))


# --------------------------------------------------------------------------
# Options -> perintah CLI (dipakai tombol "Salin perintah" di GUI)
# --------------------------------------------------------------------------
def to_cli(o, out=None):
    d = Options()
    a = ["python", "nirmana.py", o.mode, "--seed", str(o.seed)]
    if o.font_path:
        a += ["--font", o.font_path, "--font-index", str(o.font_index)]
    if o.kanji_set != d.kanji_set:
        a += ["--kanji", o.kanji_set]
    for flag, val in (
        ("--no-hiragana", not o.use_hiragana),
        ("--no-katakana", not o.use_katakana),
        ("--no-kanji", not o.use_kanji),
        ("--circle", o.circle),
        ("--transparent", o.transparent),
    ):
        if val:
            a.append(flag)
    if tuple(o.weights) != tuple(d.weights):
        a += ["--weights", ",".join(f"{w:g}" for w in o.weights)]
    if o.extra_chars:
        a += ["--extra-chars", o.extra_chars]
    if o.min_size:
        a += ["--min-size", str(o.min_size)]
    if o.export_size != d.export_size:
        a += ["--size", str(o.export_size)]
    if o.safe_zone != "off":
        a += ["--safe-zone", o.safe_zone]
        if o.safe_margin is not None:
            a += ["--safe-margin", f"{o.safe_margin:g}"]
    if o.mode == "eye":
        a += ["--ornaments", o.ornaments, "--density", str(o.density), "--orb-count", str(o.orb_count)]
        if o.bg_chars:
            a.append("--bg-chars")
    elif o.mode == "glyphfill":
        a += ["--fill-size", o.fill_size, "--fill-max", str(o.fill_max), "--fill-attempts", str(o.fill_attempts)]
        if o.big_char:
            a += ["--big-char", o.big_char[0]]
        if o.fill_accent:
            a += ["--fill-accent", f"{o.fill_accent:g}"]
        if o.outline_accent:
            a.append("--outline-accent")
        if o.fill_mode == "stroke":
            a += ["--fill-mode", "stroke", "--stroke-layout", o.stroke_layout]
            a += ["--stroke-orient", o.stroke_orient, "--skeleton", o.skeleton]
    else:
        a += [
            "--arms",
            str(o.arms),
            "--twist",
            f"{o.twist:g}",
            "--gap",
            f"{o.gap:g}",
            "--outer-radius",
            f"{o.outer_radius:g}",
            "--core-char",
            o.core_char,
        ]
        if o.upright:
            a.append("--upright")
    base = PRESETS.get(o.theme.name) or PRESETS[DEFAULT_THEME]
    a += ["--theme", base.name]
    for k in COLOR_KEYS:
        if tuple(getattr(o.theme, k)) != tuple(getattr(base, k)):
            a += ["--color", f"{k}={rgb_to_hex(getattr(o.theme, k))}"]
    if [tuple(c) for c in o.theme.arms] != [tuple(c) for c in base.arms]:
        for c in o.theme.arms:
            a += ["--arm-color", rgb_to_hex(c)]
    if out:
        a += ["--out", out]
    return shlex.join(a)


# --------------------------------------------------------------------------
# Parser
# --------------------------------------------------------------------------
def _common(p):
    p.add_argument("--preset", help="muat pengaturan dari file JSON (dibuat GUI), argumen lain menimpa")
    p.add_argument("--seed", type=int, help="ganti untuk variasi susunan")
    g = p.add_argument_group("font")
    g.add_argument("--font", help="path file font Jepang")
    g.add_argument("--font-index", type=int, help="indeks face di file .ttc (lihat perintah 'fonts')")
    g.add_argument("--font-name", help="pilih font dari daftar sistem lewat potongan nama, mis. 'Yu Gothic Bold'")
    g = p.add_argument_group("karakter")
    g.add_argument("--kanji", choices=KANJI_SETS.keys())
    g.add_argument("--no-hiragana", action="store_true")
    g.add_argument("--no-katakana", action="store_true")
    g.add_argument("--no-kanji", action="store_true")
    g.add_argument("--weights", help="peluang relatif hiragana,katakana,kanji, mis. 1,1,2")
    g.add_argument("--extra-chars", help="karakter tambahan untuk dipakai")
    g = p.add_argument_group("warna")
    g.add_argument("--theme", "--palette", dest="theme", help="preset: " + ", ".join(PRESETS))
    g.add_argument(
        "--random-theme", nargs="?", const=-1, type=int, metavar="SEED", help="tema warna acak (opsional: seed)"
    )
    g.add_argument("--accent", help="warna aksen hex, mis. #BC002D")
    g.add_argument(
        "--color", action="append", metavar="KUNCI=#HEX", help="ubah satu warna. Kunci: " + ", ".join(COLOR_KEYS)
    )
    g.add_argument("--arm-color", action="append", metavar="#HEX", help="warna lengan vortex (boleh berulang)")
    g.add_argument("--hue", type=float, help="geser hue (derajat, -180..180)")
    g.add_argument("--sat", type=float, help="pengali saturasi (1 = tetap)")
    g.add_argument("--bright", type=float, help="pengali kecerahan (1 = tetap)")
    p.add_argument("--circle", action="store_true", help="potong bulat (PNG transparan)")
    g = p.add_argument_group("ekspor")
    g.add_argument(
        "--transparent",
        action="store_true",
        help="latar transparan (dirender dua kali, jadi sekitar dua kali lebih lama); boleh bersama --circle",
    )
    g.add_argument(
        "--size",
        dest="export_size",
        type=int,
        choices=EXPORT_SIZES,
        help="sisi PNG hasil dalam px (bawaan 1024); diperkecil dari render 1024",
    )
    g.add_argument(
        "--all-sizes",
        action="store_true",
        help="simpan ketiga ukuran sekaligus: NAMA_1024.png, NAMA_512.png, NAMA_400.png (mengabaikan --size)",
    )
    g = p.add_argument_group("zona aman")
    g.add_argument(
        "--safe-zone",
        choices=SAFE_ZONES,
        help="perkecil isi bila perlu agar tidak melewati zona: square (persegi) atau circle (bulat, aman untuk foto profil bulat)",
    )
    g.add_argument(
        "--safe-margin",
        type=float,
        metavar="PERSEN",
        help="margin zona aman, persen dari sisi kanvas (bawaan: 8 untuk square, 6 untuk circle)",
    )
    p.add_argument("--min-size", type=int, help="ukuran karakter terkecil (px)")
    p.add_argument("--out", help="file hasil")


def build_parser():
    ap = argparse.ArgumentParser(prog="nirmana.py", description="Nirmana karakter Jepang 1024x1024")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sk = dict(argument_default=argparse.SUPPRESS)

    pe = sub.add_parser("eye", help="mata dari karakter", **sk)
    _common(pe)
    pe.add_argument("--ornaments", choices=["none", "rings", "full"])
    pe.add_argument(
        "--density",
        "--attempts",
        dest="density",
        type=int,
        help="percobaan per tahap; makin besar makin padat (bawaan 400000)",
    )
    pe.add_argument("--orb-count", type=int)
    pe.add_argument("--bg-chars", action="store_true")

    pv = sub.add_parser("vortex", help="pusaran spiral dengan kesan masuk ke dalam", **sk)
    _common(pv)
    pv.add_argument("--arms", type=int)
    pv.add_argument("--twist", type=float)
    pv.add_argument("--gap", type=float)
    pv.add_argument("--outer-radius", type=float)
    pv.add_argument("--upright", action="store_true")
    pv.add_argument("--core-char", help="karakter di pusat ('' untuk mematikan)")

    pg = sub.add_parser("glyphfill", help="huruf besar yang goresannya diisi huruf kecil", **sk)
    _common(pg)
    pg.add_argument("--big-char", help="huruf besar (satu karakter); kosong = acak dari ketiga jenis huruf")
    pg.add_argument(
        "--fill-size",
        choices=FILL_SIZES,
        help="random: ukuran pengisi acak antara terkecil dan terbesar; depth: besar di dalam goresan, kecil di dekat tepi",
    )
    pg.add_argument("--fill-max", type=int, help="ukuran pengisi terbesar, px (bawaan 34; yang terkecil: --min-size)")
    pg.add_argument(
        "--fill-attempts", type=int, help="jumlah percobaan penempatan; makin besar makin padat (bawaan 40000)"
    )
    pg.add_argument("--fill-accent", type=float, metavar="PORSI", help="porsi pengisi berwarna aksen, 0 sampai 0,5")
    pg.add_argument("--outline-accent", action="store_true", help="garis tepi huruf besar berwarna aksen")

    pg.add_argument("--fill-mode", choices=FILL_MODES, help="area: sebar acak (bawaan); stroke: ikuti goresan")
    pg.add_argument("--stroke-layout", choices=STROKE_LAYOUTS, help="single: satu deret; lanes: beberapa lajur")
    pg.add_argument("--stroke-orient", choices=STROKE_ORIENTS, help="rotate: ikut arah goresan; upright: tegak")
    pg.add_argument("--skeleton", choices=BACKENDS, help="penipisan: a (bawaan) atau b (butuh scikit-image)")

    pf = sub.add_parser("fonts", help="daftar font Jepang yang terdeteksi", **sk)
    pf.add_argument("--search", help="filter nama")
    pf.add_argument("--rescan", action="store_true", help="abaikan cache, pindai ulang")
    pf.add_argument("--all-cjk", action="store_true", help="sertakan varian CJK Korea/China")

    sub.add_parser("gui", help="buka antarmuka grafis", **sk)
    return ap


def options_from_args(args, mode):
    ns = vars(args)
    o = load_preset(ns["preset"]) if ns.get("preset") else Options()
    o.mode = mode
    t = o.theme

    # --- font ---
    if "font" in ns:
        o.font_path = ns["font"]
        o.font_index = ns.get("font_index", 0)
    elif "font_name" in ns:
        fi = fontlib.find_by_name(ns["font_name"])
        if not fi:
            raise SystemExit(f"Font '{ns['font_name']}' tidak ditemukan. Lihat: python nirmana.py fonts")
        o.font_path, o.font_index = fi.path, fi.index
    elif "font_index" in ns:
        o.font_index = ns["font_index"]

    # --- warna ---
    if "theme" in ns:
        try:
            t = get_theme(ns["theme"])
        except KeyError as e:
            raise SystemExit(str(e)) from None
    if "random_theme" in ns:
        seed = ns["random_theme"] if ns["random_theme"] >= 0 else ns.get("seed", 1)
        t = random_theme(seed)
    if "accent" in ns:
        new, old = hex_to_rgb(ns["accent"]), tuple(t.accent)
        t.accent = new
        if tuple(t.core_glow) == old:
            t.core_glow = new
        t.arms = [new if tuple(c) == old else c for c in t.arms]
    for item in ns.get("color", []):
        if "=" not in item:
            raise SystemExit(f"--color harus berbentuk kunci=#hex, bukan {item!r}")
        k, v = item.split("=", 1)
        if k not in COLOR_KEYS:
            raise SystemExit(f"Kunci warna tidak dikenal: {k}. Pilihan: {', '.join(COLOR_KEYS)}")
        setattr(t, k, hex_to_rgb(v))
    if ns.get("arm_color"):
        t.arms = [hex_to_rgb(c) for c in ns["arm_color"]]
    t = t.adjusted(ns.get("hue", 0.0), ns.get("sat", 1.0), ns.get("bright", 1.0))
    o.theme = t

    # --- lainnya ---
    simple = [
        "seed",
        "kanji_set",
        "extra_chars",
        "min_size",
        "export_size",
        "safe_zone",
        "safe_margin",
        "ornaments",
        "density",
        "orb_count",
        "arms",
        "twist",
        "gap",
        "outer_radius",
        "core_char",
        "big_char",
        "fill_size",
        "fill_max",
        "fill_attempts",
        "fill_accent",
        "fill_mode",
        "stroke_layout",
        "stroke_orient",
        "skeleton",
    ]
    mapping = {"kanji": "kanji_set"}
    for k, v in ns.items():
        k2 = mapping.get(k, k)
        if k2 in simple:
            setattr(o, k2, v)
    for flag, attr in (("no_hiragana", "use_hiragana"), ("no_katakana", "use_katakana"), ("no_kanji", "use_kanji")):
        if ns.get(flag):
            setattr(o, attr, False)
    for flag in ("circle", "transparent", "bg_chars", "upright", "outline_accent"):
        if ns.get(flag):
            setattr(o, flag, True)
    if "weights" in ns:
        try:
            w = tuple(float(x) for x in ns["weights"].split(","))
            assert len(w) == 3
        except Exception:
            raise SystemExit("--weights harus tiga angka, mis. 1,1,2") from None
        o.weights = w
    return o


def main(argv=None):
    args = build_parser().parse_args(argv)
    cmd = args.cmd

    if cmd == "gui":
        from .gui import run

        return run()

    if cmd == "fonts":
        infos = fontlib.scan_fonts(
            use_cache=not getattr(args, "rescan", False), include_other_cjk=getattr(args, "all_cjk", False)
        )
        q = getattr(args, "search", "").lower()
        n = 0
        for f in infos:
            if q and q not in f"{f.family} {f.style}".lower():
                continue
            n += 1
            print(
                f"{f.family} {f.style}".strip().ljust(46),
                f"kanji {round(f.kanji * 100):3d}%",
                f"index={f.index}",
                f.path,
            )
        print(f"\n{n} font ditampilkan.")
        return

    o = options_from_args(args, cmd)
    out = getattr(args, "out", None) or os.path.join("output", f"{cmd}_nirmana.png")

    def prog(frac, msg):
        if msg.startswith("Selesai"):
            print(msg)

    try:
        img = render(o, progress=prog)
    except (ValueError, RuntimeError) as e:
        raise SystemExit(f"Gagal: {e}") from None
    if getattr(args, "all_sizes", False):
        for path in save_all(img, out):
            print("Tersimpan:", path)
    else:
        print("Tersimpan:", save_png(img, out, o.export_size))


if __name__ == "__main__":
    main()
