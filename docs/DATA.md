# Data karakter dan font

Dokumen asal-usul data (pola yang sama dengan `docs/FONTS.md` di proyek Credential Manager):
dari mana data berasal, lisensinya, alasan pilihan, dan cara membuat ulang.

## Karakter yang dipakai

| Kelompok | Jumlah | Asal | Berkas |
|---|---|---|---|
| Hiragana dasar | 46 | Ditulis tangan: a-o, ka-ko, sa-so, ta-to, na-no, ha-ho, ma-mo, ya-yo, ra-ro, wa, wo, n | `agje/charsets.py` (`HIRAGANA`) |
| Katakana dasar | 46 | Pasangan katakana dari daftar di atas | `agje/charsets.py` (`KATAKANA`) |
| Kanji joyo | 2136 | KANJIDIC2, kolom `grade` 1-6 dan 8 | `agje/charsets.py` (`JOYO`) |
| Kanji jinmeiyo | 862 | KANJIDIC2, kolom `grade` 9 dan 10 | `agje/charsets.py` (`JINMEI`) |
| Kokuji | 29 | Ditulis tangan (kanji ciptaan Jepang) | `agje/charsets.py` (`KOKUJI`) |

Hiragana dan katakana memakai 46 karakter dasar saja, tanpa dakuten/handakuten dan tanpa kana kecil.

### Kanji joyo dan jinmeiyo

- Sumber: **KANJIDIC2** (EDRDG), lewat paket PyPI `jamdict-data` 1.5 (berkas `jamdict.db.xz`).
- Lisensi data: **CC BY-SA 4.0**, hak cipta Electronic Dictionary Research and Development Group
  (https://www.edrdg.org/edrdg/licence.html). Atribusi ada di `NOTICE.md`.
- Pemetaan `grade`:

| `grade` | Arti | Jumlah |
|---|---|---|
| 1, 2, 3, 4, 5, 6 | Joyo, kyoiku (sekolah dasar) | 80 + 160 + 200 + 220 + 185 + 181 = 1026 |
| 8 | Joyo, sisa (sekolah menengah) | 1110 |
| 9 | Jinmeiyo (kanji untuk nama) | 650 |
| 10 | Jinmeiyo, varian dari kanji joyo | 212 |

Total joyo 1026 + 1110 = 2136 (daftar 2010). Total jinmeiyo 650 + 212 = 862. Kedua kelompok tidak
beririsan (diuji di `tests/test_smoke.py`).

### Kokuji

29 kanji ciptaan Jepang (峠, 畑, 辻, 榊, ...). Daftar ini **ditulis tangan dari pengetahuan umum dan
belum dicocokkan dengan sumber resmi**. Dipakai hanya bila `--kanji kokuji` dipilih.

### Membuat ulang daftar joyo dan jinmeiyo

```bash
python scripts/regenerate_kanji.py            # unduh data, bandingkan dengan agje/charsets.py
python scripts/regenerate_kanji.py --write    # tulis hasilnya ke agje/charsets.py
```

Perlu internet hanya untuk pengembangan (mengunduh sekitar 54 MB). Skrip ini diuji pada
2026-12-11: hasilnya identik dengan isi `agje/charsets.py`.

## Font

Repo ini **tidak menyertakan font**. Program memakai font Jepang yang sudah ada di sistem
(dipindai otomatis oleh `agje/fonts.py`) atau file di folder `fonts/` dan folder tambahan.

- Alasan: lisensi font berbeda-beda, dan ukurannya besar (satu font CJK bisa puluhan MB).
- Cakupan font diperiksa lewat tabel `cmap` (fontTools). Karakter yang tidak ada di font dilewati.
- Rekomendasi: **Noto Sans / Serif CJK JP** (SIL OFL 1.1). Pasang lewat paket OS, misalnya
  `sudo apt install fonts-noto-cjk` di Ubuntu/Debian, atau unduh dari https://fonts.google.com/?subset=japanese.
- Font sistem Windows (Yu Gothic, Meiryo, MS Gothic) dan macOS (Hiragino) juga terdeteksi.
- Hasil gambar adalah karya turunan yang memakai bentuk huruf dari font; periksa lisensi font yang
  dipakai bila gambarnya akan dijual atau dipakai secara komersial.
- Varian CJK untuk Korea/China (mis. `Noto Sans CJK KR`) disembunyikan dari daftar karena bukan
  font Jepang.

## Cache lokal

Hasil pemindaian font disimpan di `~/.agje/fonts_cache.json`, dan daftar folder font tambahan di
`~/.agje/config.json`. Keduanya di luar repo dan aman dihapus.
