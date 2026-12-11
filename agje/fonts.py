"""Pencarian font Jepang di sistem dan pengecekan cakupan karakternya."""

import json
import os
import re
import sys
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

from .charsets import HIRAGANA, JINMEI, JOYO, KATAKANA

try:
    from fontTools.ttLib import TTCollection, TTFont

    HAVE_FONTTOOLS = True
except ImportError:  # pragma: no cover
    HAVE_FONTTOOLS = False

CONFIG_DIR = Path.home() / ".agje"
CONFIG_FILE = CONFIG_DIR / "config.json"
CACHE_FILE = CONFIG_DIR / "fonts_cache.json"
PROJECT_FONT_DIR = Path(__file__).resolve().parent.parent / "fonts"
FONT_EXT = {".ttf", ".otf", ".ttc", ".otc"}

_HIRA = [ord(c) for c in HIRAGANA]
_KATA = [ord(c) for c in KATAKANA]
_KANJI = [ord(c) for c in JOYO + JINMEI]


@dataclass
class FontInfo:
    path: str
    index: int
    family: str
    style: str
    kana: float  # 0..1, cakupan hiragana+katakana dasar
    kanji: float  # 0..1, cakupan joyo+jinmeiyo

    @property
    def label(self):
        s = f"{self.family} {self.style}".strip()
        return f"{s}  ({round(self.kanji * 100)}% kanji)"

    @property
    def key(self):
        return f"{self.path}#{self.index}"


# --------------------------------------------------------------------------
# Konfigurasi pengguna (folder font tambahan)
# --------------------------------------------------------------------------
def load_config():
    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_config(cfg):
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CONFIG_FILE.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


def system_font_dirs():
    home = Path.home()
    dirs = []
    if sys.platform.startswith("win"):
        win = os.environ.get("WINDIR", r"C:\Windows")
        dirs += [Path(win) / "Fonts"]
        local = os.environ.get("LOCALAPPDATA")
        if local:
            dirs.append(Path(local) / "Microsoft" / "Windows" / "Fonts")
    elif sys.platform == "darwin":
        dirs += [
            Path("/System/Library/Fonts"),
            Path("/System/Library/Fonts/Supplemental"),
            Path("/Library/Fonts"),
            home / "Library" / "Fonts",
        ]
    else:
        dirs += [
            Path("/usr/share/fonts"),
            Path("/usr/local/share/fonts"),
            home / ".fonts",
            home / ".local" / "share" / "fonts",
        ]
    dirs.append(PROJECT_FONT_DIR)
    return dirs


def all_font_dirs(extra=()):
    cfg = load_config()
    dirs = system_font_dirs() + [Path(p) for p in cfg.get("extra_font_dirs", [])] + [Path(p) for p in extra]
    seen, out = set(), []
    for d in dirs:
        if d.is_dir() and str(d) not in seen:
            seen.add(str(d))
            out.append(d)
    return out


def add_font_dir(path):
    cfg = load_config()
    dirs = cfg.setdefault("extra_font_dirs", [])
    if str(path) not in dirs:
        dirs.append(str(path))
        save_config(cfg)


# --------------------------------------------------------------------------
# Inspeksi font
# --------------------------------------------------------------------------
def _cov(cmap, cps):
    return sum(1 for c in cps if c in cmap) / len(cps)


def _inspect_face(face, path, index):
    cmap = face.getBestCmap() or {}
    kana = (_cov(cmap, _HIRA) + _cov(cmap, _KATA)) / 2
    if kana < 0.9:
        return None
    name = face["name"]
    family = name.getDebugName(16) or name.getDebugName(1) or Path(path).stem
    style = name.getDebugName(17) or name.getDebugName(2) or ""
    if style.lower() in ("regular", "normal"):
        style = ""
    return FontInfo(path, index, family, style, kana, _cov(cmap, _KANJI))


def _inspect_file(path):
    infos = []
    ext = Path(path).suffix.lower()
    try:
        if ext in (".ttc", ".otc"):
            coll = TTCollection(path, lazy=True)
            try:
                for i, face in enumerate(coll.fonts):
                    try:
                        fi = _inspect_face(face, path, i)
                        if fi:
                            infos.append(fi)
                    except Exception:
                        continue
            finally:
                coll.close()
        else:
            face = TTFont(path, lazy=True)
            try:
                fi = _inspect_face(face, path, 0)
                if fi:
                    infos.append(fi)
            finally:
                face.close()
    except Exception:
        pass
    return infos


_NON_JP = re.compile(r"(^|[\s_-])(SC|TC|HK|KR|CN|TW|HC)$", re.I)


def is_non_japanese_variant(family):
    """Varian CJK untuk Korea/China (mis. 'Noto Sans CJK KR'): ikut kana, tapi bukan font Jepang."""
    return bool(_NON_JP.search(family.strip()))


def scan_fonts(extra_dirs=(), use_cache=True, progress=None, include_other_cjk=False):
    """Kembalikan semua font (dan face dalam .ttc) yang mendukung hiragana + katakana.

    Varian CJK Korea/China disaring kecuali include_other_cjk=True. Font duplikat
    (family + style sama) hanya ditampilkan sekali.
    """
    if not HAVE_FONTTOOLS:
        return []
    cache = {}
    if use_cache:
        try:
            cache = json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except Exception:
            cache = {}
    files = []
    for d in all_font_dirs(extra_dirs):
        for root, _, names in os.walk(d):
            for n in names:
                if Path(n).suffix.lower() in FONT_EXT:
                    files.append(os.path.join(root, n))
    files = sorted(set(files))

    new_cache, result = {}, []
    for i, p in enumerate(files):
        if progress and i % 10 == 0:
            progress(i / max(1, len(files)), os.path.basename(p))
        try:
            st = os.stat(p)
            sig = f"{st.st_mtime_ns}:{st.st_size}"
        except OSError:
            continue
        hit = cache.get(p)
        if hit and hit.get("sig") == sig:
            infos = [FontInfo(**d) for d in hit["faces"]]
        else:
            infos = _inspect_file(p)
        new_cache[p] = {"sig": sig, "faces": [asdict(f) for f in infos]}
        result.extend(infos)
    try:
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CACHE_FILE.write_text(json.dumps(new_cache, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass
    if not include_other_cjk:
        result = [f for f in result if not is_non_japanese_variant(f.family)]
    uniq = {}
    for f in result:
        uniq.setdefault((f.family.lower(), f.style.lower()), f)
    result = sorted(uniq.values(), key=lambda f: (f.family.lower(), f.style.lower(), f.path))
    return result


@lru_cache(maxsize=64)
def font_charset(path, index=0):
    """Himpunan code point yang ada di font. None bila tidak bisa dibaca."""
    if not HAVE_FONTTOOLS:
        return None
    try:
        if Path(path).suffix.lower() in (".ttc", ".otc"):
            coll = TTCollection(path, lazy=True)
            try:
                cmap = coll.fonts[index].getBestCmap() or {}
                return frozenset(cmap.keys())
            finally:
                coll.close()
        face = TTFont(path, lazy=True)
        try:
            return frozenset((face.getBestCmap() or {}).keys())
        finally:
            face.close()
    except Exception:
        return None


def load_pil_font(path, index, size):
    return ImageFont.truetype(path, size, index=index)


# --------------------------------------------------------------------------
# Pemilihan font
# --------------------------------------------------------------------------
DEFAULT_CANDIDATES = [
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 0),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 0),
    ("/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf", 0),
    ("/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc", 0),
    ("C:/Windows/Fonts/YuGothB.ttc", 0),
    ("C:/Windows/Fonts/meiryob.ttc", 0),
    ("C:/Windows/Fonts/msgothic.ttc", 0),
    ("/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc", 0),
    ("/Library/Fonts/Arial Unicode.ttf", 0),
]


def default_font():
    """Font bawaan tanpa pemindaian penuh: path pertama yang ada."""
    for d in PROJECT_FONT_DIR.glob("*"):
        if d.suffix.lower() in FONT_EXT:
            return str(d), 0
    for p, i in DEFAULT_CANDIDATES:
        if os.path.exists(p):
            return p, i
    infos = scan_fonts()
    if infos:
        best = max(infos, key=lambda f: (f.kanji, "bold" in f.style.lower()))
        return best.path, best.index
    raise RuntimeError("Font Jepang tidak ketemu. Pasang font Jepang atau taruh file .ttf/.otf di folder fonts/.")


def find_by_name(query, infos=None):
    """Cari font berdasarkan potongan nama (tidak peka huruf besar/kecil)."""
    infos = infos if infos is not None else scan_fonts()
    q = query.lower()
    hits = [f for f in infos if q in f"{f.family} {f.style}".lower()]
    if not hits:
        return None
    exact = [f for f in hits if f"{f.family} {f.style}".strip().lower() == q]
    return (exact or sorted(hits, key=lambda f: -f.kanji))[0]
