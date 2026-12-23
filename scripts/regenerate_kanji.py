#!/usr/bin/env python3
"""Regenerate the joyo and jinmeiyo kanji lists in agje/charsets.py from KANJIDIC2.

Data source: the PyPI package `jamdict-data` (file jamdict.db.xz, containing KANJIDIC2). Column `grade`:
1-6 and 8 = joyo (2136), 9 and 10 = jinmeiyo (862). See docs/DATA.md.

Usage:
    python scripts/regenerate_kanji.py                  # download data, compare with charsets.py
    python scripts/regenerate_kanji.py --db jamdict.db  # use an existing database
    python scripts/regenerate_kanji.py --write          # write the result to agje/charsets.py

Internet is needed only without --db (development only; the program itself uses no network).

"""

import argparse
import lzma
import re
import shutil
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PACKAGE = "jamdict-data==1.5"
JOYO_GRADES = ("1", "2", "3", "4", "5", "6", "8")
JINMEI_GRADES = ("9", "10")


def download_db(workdir):
    """Download jamdict-data from PyPI and extract jamdict.db."""
    subprocess.run(
        [sys.executable, "-m", "pip", "download", PACKAGE, "--no-deps", "--no-binary", ":all:", "-d", str(workdir)],
        check=True,
    )
    archive = next(Path(workdir).glob("jamdict_data-*.tar.gz"))
    with tarfile.open(archive) as tar:
        member = next(m for m in tar.getmembers() if m.name.endswith("jamdict.db.xz"))
        src = tar.extractfile(member)
        db = Path(workdir) / "jamdict.db"
        with lzma.open(src) as xz, open(db, "wb") as out:
            shutil.copyfileobj(xz, out)
    return db


def read_lists(db):
    con = sqlite3.connect(db)
    try:
        rows = con.execute("select literal, grade from character").fetchall()
    finally:
        con.close()
    joyo = "".join(sorted(ch for ch, g in rows if g in JOYO_GRADES))
    jinmei = "".join(sorted(ch for ch, g in rows if g in JINMEI_GRADES))
    return joyo, jinmei


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", help="path jamdict.db yang sudah ada (tanpa unduh)")
    ap.add_argument("--write", action="store_true", help="tulis hasil ke agje/charsets.py")
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(args.db) if args.db else download_db(tmp)
        joyo, jinmei = read_lists(db)
    print(f"joyo: {len(joyo)} karakter, jinmeiyo: {len(jinmei)} karakter")

    from agje.charsets import JINMEI, JOYO

    same = joyo == JOYO and jinmei == JINMEI
    print("Sama dengan agje/charsets.py." if same else "BERBEDA dari agje/charsets.py.")
    if not args.write:
        return 0 if same else 1

    path = ROOT / "agje" / "charsets.py"
    text = path.read_text(encoding="utf-8")
    text = re.sub(r'^JOYO = ".*"$', lambda m: f'JOYO = "{joyo}"', text, flags=re.M)
    text = re.sub(r'^JINMEI = ".*"$', lambda m: f'JINMEI = "{jinmei}"', text, flags=re.M)
    path.write_text(text, encoding="utf-8")
    print("Tertulis:", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
