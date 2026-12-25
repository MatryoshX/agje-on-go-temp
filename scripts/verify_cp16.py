"""CP16: bandingkan daftar font versi Python dengan versi native.

Cara menjalankan (dari folder proyek, venv aktif): python scripts/verify_cp16.py
"""

import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINE = re.compile(r"^(.*?)\s+kanji\s+(\d+)% index=(\d+) (.+)$")


def font_list(cmd):
    env = dict(os.environ, PYTHONUTF8="1")
    proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        sys.exit(f"[GAGAL] perintah gagal: {' '.join(cmd)}\n{proc.stdout}{proc.stderr}")
    print("       ", proc.stdout.strip().splitlines()[-1])
    return {m.groups() for m in map(LINE.match, proc.stdout.splitlines()) if m}


def main():
    python = font_list([sys.executable, "nirmana.py", "fonts", "--rescan"])
    native = font_list(["dotnet", "run", "--project", "native/Agje.Tests", "-c", "Release", "--", "fonts"])
    for title, rows in (("hanya di Python", python - native), ("hanya di native", native - python)):
        for name, kanji, index, path in sorted(rows):
            print(f"        {title}: {name} ({kanji}% kanji, index {index}) {path}")
    same = bool(python) and python == native
    print(f"{'[OK]' if same else '[GAGAL]':<8}daftar font sama ({len(python)} Python, {len(native)} native)")
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
