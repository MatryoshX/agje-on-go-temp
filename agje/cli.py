"""Command line interface."""

import argparse
import json
import os
import shlex
import sys

from . import fonts as fontlib
from .charsets import KANJI_SETS
from .core import SAFE_ZONES, Options, dropped_fields, render
from .export import EXPORT_SIZES, save_all, save_logo_set, save_png
from .glyphfill import FILL_SIZES
from .shapes import CUSTOM, SHAPE_NAMES
from .themes import COLOR_KEYS, DEFAULT_THEME, PRESETS, get_theme, hex_to_rgb, random_theme, rgb_to_hex


# --------------------------------------------------------------------------
# Presets (save/load all settings)
# --------------------------------------------------------------------------
def save_preset(path, opts):
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"version": 1, "options": opts.to_dict()}, f, ensure_ascii=False, indent=2)


def load_preset(path, warn=None):
    """Load a preset. Presets that can no longer be rendered are rejected (ValueError); removed fields with
    non-default values are ignored and reported through warn(text) when given.
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    d = data.get("options", data)
    opts = Options.from_dict(d)
    dropped = dropped_fields(d)
    if dropped and warn:
        warn("These preset fields were removed and are ignored: " + ", ".join(dropped))
    return opts


# --------------------------------------------------------------------------
# Options -> CLI command (used by the GUI "Copy CLI" button)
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
        if o.shape == CUSTOM and o.shape_file:
            a += ["--shape-file", o.shape_file]
        elif o.shape:
            a += ["--shape", o.shape]
        elif o.big_char:
            a += ["--big-char", o.big_char[0]]
        if o.fill_accent:
            a += ["--fill-accent", f"{o.fill_accent:g}"]
        if o.outline_accent:
            a.append("--outline-accent")
    base = PRESETS.get(o.theme.name) or PRESETS[DEFAULT_THEME]
    a += ["--theme", base.name]
    for k in COLOR_KEYS:
        if tuple(getattr(o.theme, k)) != tuple(getattr(base, k)):
            a += ["--color", f"{k}={rgb_to_hex(getattr(o.theme, k))}"]
    if out:
        a += ["--out", out]
    return shlex.join(a)


# --------------------------------------------------------------------------
# Parse
# --------------------------------------------------------------------------
def _common(p):
    p.add_argument("--preset", help="load settings from a JSON file (made by the GUI); other arguments override it")
    p.add_argument("--seed", type=int, help="change to vary the layout")
    g = p.add_argument_group("font")
    g.add_argument("--font", help="path to a Japanese font file")
    g.add_argument("--font-index", type=int, help="face index in a .ttc file (see the 'fonts' command)")
    g.add_argument("--font-name", help="pick a system font by part of its name, e.g. 'Yu Gothic Bold'")
    g = p.add_argument_group("characters")
    g.add_argument("--kanji", choices=KANJI_SETS.keys())
    g.add_argument("--no-hiragana", action="store_true")
    g.add_argument("--no-katakana", action="store_true")
    g.add_argument("--no-kanji", action="store_true")
    g.add_argument("--weights", help="relative odds of hiragana,katakana,kanji, e.g. 1,1,2")
    g.add_argument("--extra-chars", help="extra characters to use")
    g = p.add_argument_group("color")
    g.add_argument("--theme", "--palette", dest="theme", help="preset: " + ", ".join(PRESETS))
    g.add_argument(
        "--random-theme", nargs="?", const=-1, type=int, metavar="SEED", help="random color theme (optional: seed)"
    )
    g.add_argument("--accent", help="accent color in hex, e.g. #BC002D")
    g.add_argument(
        "--color", action="append", metavar="KEY=#HEX", help="change one color. Keys: " + ", ".join(COLOR_KEYS)
    )
    g.add_argument("--hue", type=float, help="hue shift (degrees, -180..180)")
    g.add_argument("--sat", type=float, help="saturation multiplier (1 = unchanged)")
    g.add_argument("--bright", type=float, help="brightness multiplier (1 = unchanged)")
    p.add_argument("--circle", action="store_true", help="circle crop (corners outside the circle are transparent)")
    g = p.add_argument_group("export")
    g.add_argument(
        "--size",
        dest="export_size",
        type=int,
        choices=EXPORT_SIZES,
        help="output PNG side in px (default 1024); downscaled from the 1024 render",
    )
    g.add_argument(
        "--all-sizes",
        action="store_true",
        help="save all three sizes: NAME_1024.png, NAME_512.png, NAME_400.png (ignores --size)",
    )
    g.add_argument(
        "--logo-set",
        action="store_true",
        help="save an app logo set: NAME_16.png to NAME_1024.png and NAME.ico (ignores --size and --all-sizes)",
    )
    g = p.add_argument_group("safe zone")
    g.add_argument(
        "--safe-zone",
        choices=SAFE_ZONES,
        help="shrink content if needed to stay inside: square or circle (safe for round profile pictures)",
    )
    g.add_argument(
        "--safe-margin",
        type=float,
        metavar="PERCENT",
        help="safe zone margin, percent of canvas side (default: 8 for square, 6 for circle)",
    )
    p.add_argument("--min-size", type=int, help="smallest character size (px)")
    p.add_argument("--out", help="output file")


def build_parser():
    ap = argparse.ArgumentParser(prog="nirmana.py", description="Japanese character nirmana, 1024x1024")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sk = dict(argument_default=argparse.SUPPRESS)

    pe = sub.add_parser("eye", help="eye made of characters", **sk)
    _common(pe)
    pe.add_argument("--ornaments", choices=["none", "rings", "full"])
    pe.add_argument(
        "--density",
        "--attempts",
        dest="density",
        type=int,
        help="attempts per stage; more is denser (default 400000)",
    )
    pe.add_argument("--orb-count", type=int)
    pe.add_argument("--bg-chars", action="store_true")

    pg = sub.add_parser("glyphfill", help="large character with strokes filled by small ones", **sk)
    _common(pg)
    pg.add_argument("--big-char", help="large character (one); empty = random from all three scripts")
    pg.add_argument(
        "--shape",
        choices=SHAPE_NAMES,
        help="icon shape used as the template instead of a large character (--big-char is ignored)",
    )
    pg.add_argument(
        "--shape-file",
        help='custom shape from a JSON file {"polygons": [[[x, y], ...]], "holes": [...]}; replaces --shape',
    )
    pg.add_argument(
        "--fill-size",
        choices=FILL_SIZES,
        help="random: fill sizes vary between smallest and largest; depth: large inside the stroke, small near the edge",
    )
    pg.add_argument("--fill-max", type=int, help="largest fill size, px (default 34; smallest: --min-size)")
    pg.add_argument("--fill-attempts", type=int, help="number of placement attempts; more is denser (default 40000)")
    pg.add_argument("--fill-accent", type=float, metavar="SHARE", help="share of accent-colored fill, 0 to 0.5")
    pg.add_argument("--outline-accent", action="store_true", help="accent-colored outline on the large character")

    pf = sub.add_parser("fonts", help="list detected Japanese fonts", **sk)
    pf.add_argument("--search", help="filter by name")
    pf.add_argument("--rescan", action="store_true", help="ignore the cache and rescan")
    pf.add_argument("--all-cjk", action="store_true", help="include Korean/Chinese CJK variants")

    sub.add_parser("gui", help="open the graphical interface", **sk)
    return ap


def options_from_args(args, mode):
    ns = vars(args)
    if ns.get("preset"):
        try:
            o = load_preset(ns["preset"], warn=lambda msg: print("Warning:", msg, file=sys.stderr))
        except (ValueError, OSError) as e:
            raise SystemExit(f"Failed to load preset: {e}") from None
    else:
        o = Options()
    o.mode = mode
    t = o.theme

    # --- font ---
    if "font" in ns:
        o.font_path = ns["font"]
        o.font_index = ns.get("font_index", 0)
    elif "font_name" in ns:
        fi = fontlib.find_by_name(ns["font_name"])
        if not fi:
            raise SystemExit(f"Font '{ns['font_name']}' not found. See: python nirmana.py fonts")
        o.font_path, o.font_index = fi.path, fi.index
    elif "font_index" in ns:
        o.font_index = ns["font_index"]

    # --- color ---
    if "theme" in ns:
        try:
            t = get_theme(ns["theme"])
        except KeyError as e:
            raise SystemExit(str(e)) from None
    if "random_theme" in ns:
        seed = ns["random_theme"] if ns["random_theme"] >= 0 else ns.get("seed", 1)
        t = random_theme(seed)
    if "accent" in ns:
        t.accent = hex_to_rgb(ns["accent"])
    for item in ns.get("color", []):
        if "=" not in item:
            raise SystemExit(f"--color must be key=#hex, not {item!r}")
        k, v = item.split("=", 1)
        if k not in COLOR_KEYS:
            raise SystemExit(f"Unknown color key: {k}. Pilihan: {', '.join(COLOR_KEYS)}")
        setattr(t, k, hex_to_rgb(v))
    t = t.adjusted(ns.get("hue", 0.0), ns.get("sat", 1.0), ns.get("bright", 1.0))
    o.theme = t

    # --- other ---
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
        "big_char",
        "shape",
        "shape_file",
        "fill_size",
        "fill_max",
        "fill_attempts",
        "fill_accent",
    ]
    mapping = {"kanji": "kanji_set"}
    for k, v in ns.items():
        k2 = mapping.get(k, k)
        if k2 in simple:
            setattr(o, k2, v)
    if ns.get("shape_file"):
        o.shape = CUSTOM
    for flag, attr in (("no_hiragana", "use_hiragana"), ("no_katakana", "use_katakana"), ("no_kanji", "use_kanji")):
        if ns.get(flag):
            setattr(o, attr, False)
    for flag in ("circle", "bg_chars", "outline_accent"):
        if ns.get(flag):
            setattr(o, flag, True)
    if "weights" in ns:
        try:
            w = tuple(float(x) for x in ns["weights"].split(","))
            assert len(w) == 3
        except Exception:
            raise SystemExit("--weights needs three numbers, e.g. 1,1,2") from None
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
        print(f"\n{n} fonts listed.")
        return

    o = options_from_args(args, cmd)
    out = getattr(args, "out", None) or os.path.join("output", f"{cmd}_nirmana.png")

    def prog(frac, msg):
        if msg.startswith("Done"):
            print(msg)

    try:
        img = render(o, progress=prog)
    except (ValueError, RuntimeError) as e:
        raise SystemExit(f"Failed: {e}") from None
    if getattr(args, "logo_set", False):
        for path in save_logo_set(img, out):
            print("Saved:", path)
    elif getattr(args, "all_sizes", False):
        for path in save_all(img, out):
            print("Saved:", path)
    else:
        print("Saved:", save_png(img, out, o.export_size))


if __name__ == "__main__":
    main()
