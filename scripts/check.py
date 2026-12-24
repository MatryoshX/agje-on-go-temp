#!/usr/bin/env python3
"""Layer 1 check (automatic, no typing).

Runs: format, lint, compile, tests, version consistency, git hygiene and a render test.
Layer 2 (the GUI on your own computer) stays manual, see docs/ROADMAP.md.

Usage (from any folder):
    python scripts/check.py           # all checks
    python scripts/check.py --fast    # without the render test (faster)

Exit code 0 when there is no [GAGAL]. Checks that cannot run (e.g. no Japanese font)
are marked [LEWAT] and do not count as failures.

"""

import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

results = []


def report(status, message):
    """status: OK, GAGAL or LEWAT. ASCII-only output so it is safe on the Windows console."""
    line = f"[{status}]".ljust(8) + message
    print(line, flush=True)
    results.append((status, message))


def run(cmd, message, hint=""):
    """Run a command in the project folder; show the tail of its output on failure."""
    try:
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        report("GAGAL", f"{message} (perintah tidak ditemukan{'; ' + hint if hint else ''})")
        return False
    ok = proc.returncode == 0
    report("OK" if ok else "GAGAL", message)
    if not ok:
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-15:]
        for line in tail:
            print("        " + line)
    return ok


def check_version():
    """The version in native/Directory.Build.props must match the top CHANGELOG.md entry."""
    props = (ROOT / "native" / "Directory.Build.props").read_text(encoding="utf-8")
    version = re.search(r"<Version>([^<]+)</Version>", props).group(1)
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m = re.search(r"^## (\d+\.\d+\.\d+)", text, re.M)
    top = m.group(1) if m else None
    report("OK" if top == version else "GAGAL", f"versi native {version} sama dengan CHANGELOG ({top})")


def check_native():
    """Run the C# core tests when a .NET 10 SDK is installed."""
    try:
        sdks = subprocess.run(["dotnet", "--list-sdks"], capture_output=True, text=True).stdout
    except FileNotFoundError:
        sdks = ""
    if not any(line.startswith("10.") for line in sdks.splitlines()):
        report("LEWAT", "tes native (.NET SDK 10 tidak ditemukan)")
        return
    run(["dotnet", "run", "--project", "native/Agje.Tests"], "tes native")


def check_git_hygiene():
    """Output files, private fonts and secrets must not be tracked by git."""
    try:
        proc = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    except FileNotFoundError:
        report("LEWAT", "kebersihan git (git tidak terpasang)")
        return
    if proc.returncode != 0:
        report("LEWAT", "kebersihan git (bukan repo git)")
        return
    bad = [
        f
        for f in proc.stdout.splitlines()
        if f.startswith("output/")
        or f == ".env"
        or f.endswith(".key")
        or (f.startswith("fonts/") and f != "fonts/README.md")
    ]
    report("OK" if not bad else "GAGAL", "tidak ada hasil, font pribadi, atau rahasia yang ter-track git")
    for f in bad:
        print("        ter-track:", f)


def check_render():
    """Render eye and glyphfill to a temp folder and make sure a 1024x1024 PNG appears."""
    from agje import core, fonts

    try:
        fonts.default_font()
    except RuntimeError:
        report("LEWAT", "uji render (tidak ada font Jepang di sistem)")
        return
    from PIL import Image

    for mode, extra in (("eye", ["--density", "30000"]), ("glyphfill", ["--fill-attempts", "8000"])):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / f"{mode}.png"
            proc = subprocess.run(
                [sys.executable, "nirmana.py", mode, *extra, "--out", str(out)],
                cwd=ROOT,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            ok = proc.returncode == 0 and out.exists()
            if ok:
                with Image.open(out) as im:
                    ok = im.size == (core.S, core.S)
            report("OK" if ok else "GAGAL", f"render {mode} lewat CLI menghasilkan PNG 1024x1024")
            if not ok:
                for line in (proc.stdout + proc.stderr).strip().splitlines()[-10:]:
                    print("        " + line)


def check_export():
    """Render a circle-cropped glyphfill at 512 via the CLI: RGBA 512x512 with fully transparent corners."""
    from agje import fonts

    try:
        fonts.default_font()
    except RuntimeError:
        report("LEWAT", "uji ekspor (tidak ada font Jepang di sistem)")
        return
    from PIL import Image

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "t.png"
        cmd = [
            sys.executable,
            "nirmana.py",
            "glyphfill",
            "--big-char",
            "\u611b",
            "--fill-attempts",
            "8000",
            "--circle",
            "--size",
            "512",
            "--out",
            str(out),
        ]
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        ok = proc.returncode == 0 and out.exists()
        if ok:
            with Image.open(out) as im:
                ok = im.size == (512, 512) and im.mode == "RGBA" and im.getchannel("A").getextrema()[0] == 0
        report("OK" if ok else "GAGAL", "ekspor bulat 512 px lewat CLI menghasilkan PNG RGBA dengan sudut tembus")
        if not ok:
            for line in (proc.stdout + proc.stderr).strip().splitlines()[-10:]:
                print("        " + line)


def check_shapes():
    """Render an icon-shaped glyphfill (heart) via the CLI in all sizes: PNG 16 to 1024 and .ico up to 256."""
    from agje import fonts
    from agje.export import EXPORT_SIZES, ICO_MAX

    try:
        fonts.default_font()
    except RuntimeError:
        report("LEWAT", "uji bentuk ikon dan semua ukuran (tidak ada font Jepang di sistem)")
        return
    from PIL import Image

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "ikon.png"
        cmd = [sys.executable, "nirmana.py", "glyphfill", "--shape", "heart", "--fill-attempts", "8000"]
        cmd += ["--all-sizes", "--out", str(out)]
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        ok = proc.returncode == 0 and all((Path(tmp) / f"ikon_{n}.png").exists() for n in EXPORT_SIZES)
        if ok:
            with Image.open(Path(tmp) / "ikon.ico") as ico:
                ok = sorted(ico.info["sizes"]) == sorted((n, n) for n in EXPORT_SIZES if n <= ICO_MAX)
        report("OK" if ok else "GAGAL", "bentuk ikon (hati) lewat CLI menghasilkan semua ukuran PNG dan .ico")
        if not ok:
            for line in (proc.stdout + proc.stderr).strip().splitlines()[-10:]:
                print("        " + line)


def main():
    ap = argparse.ArgumentParser(description="Pemeriksaan otomatis proyek (lapis 1)")
    ap.add_argument("--fast", action="store_true", help="lewati uji render")
    args = ap.parse_args()

    py = sys.executable
    hint = "pip install -r requirements-dev.txt"
    run([py, "-m", "ruff", "format", "--check", "."], "ruff format --check bersih", hint)
    run([py, "-m", "ruff", "check", "."], "ruff check bersih", hint)
    run(
        [py, "-m", "compileall", "-q", "agje", "scripts", "tests", "gui.py", "nirmana.py"],
        "semua berkas Python terkompilasi",
    )
    run([py, "-m", "unittest", "discover", "-s", "tests"], "tes unit lulus")
    check_version()
    check_native()
    check_git_hygiene()
    if args.fast:
        report("LEWAT", "uji render (--fast)")
    else:
        check_render()
        check_export()
        check_shapes()

    failed = [m for s, m in results if s == "GAGAL"]
    print()
    print("=" * 14, "RINGKASAN", "=" * 14)
    for status, message in results:
        print(f"[{status}]".ljust(8) + message)
    print("-" * 40)
    if failed:
        print(f"{len(failed)} pemeriksaan GAGAL.")
        return 1
    print("Semua pemeriksaan lulus.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
