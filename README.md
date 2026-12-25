# Avatar Generator: Japan Edition

Generator profile picture bergaya **nirmana** dari karakter Jepang (hiragana,
katakana, kanji). Hasil **1024×1024 px**, bisa dipotong bulat, dan disimpan dalam ukuran 1024, 512, atau 400 px.
Tersedia lewat **antarmuka grafis (GUI)** dan **baris perintah (CLI)**.

![GUI](docs/gui.png)

**Versi 0.14.0** (native: daftar font; aplikasi Python tetap 0.12.0) | [![CI](https://github.com/MatryoshX/agje-on-go-temp/actions/workflows/ci.yml/badge.svg)](https://github.com/MatryoshX/agje-on-go-temp/actions/workflows/ci.yml) | [Catatan perubahan](CHANGELOG.md) | [Roadmap](docs/ROADMAP.md) | [Guideline](docs/GUIDELINES.md)

| Mata | Mata (bulat) | Mata (washi) |
|---|---|---|
| ![](examples/eye-hinomaru.png) | ![](examples/eye-sakura-circle.png) | ![](examples/eye-washi.png) |

| Isi huruf | Isi huruf (bulat) | Isi huruf (font serif) |
|---|---|---|
| ![](examples/glyphfill-hinomaru.png) | ![](examples/glyphfill-sakura-circle.png) | ![](examples/glyphfill-washi-serif.png) |

| Ikon: gembok | Ikon: hati | Ikon: sakura |
|---|---|---|
| ![](examples/icon-padlock-hinomaru.png) | ![](examples/icon-heart-neon.png) | ![](examples/icon-sakura-washi.png) |

## Fitur

- **Dua desain:** `eye` (mata dari karakter, tanpa alis, dengan ornamen luar)
  dan `glyphfill` (satu huruf besar
  yang goresannya diisi huruf-huruf kecil di dalam bentuk huruf (isi area); ukuran pengisi acak atau menurut
  kedalaman goresan, aksen merah opsional). Cetakannya bisa **bentuk ikon** (10 bentuk bawaan atau bentuk
  buatan sendiri dari berkas JSON), cocok untuk logo aplikasi.
- **Semua ukuran:** satu klik (atau `--all-sizes`) menulis PNG 16 sampai 1024 px dan satu berkas `.ico`, cocok untuk logo aplikasi.
- **GUI:** preview langsung, simpan PNG,
  simpan/muat preset, salin perintah CLI yang setara.
- **Semua font Jepang di sistem** dipindai otomatis (Windows, macOS, Linux), termasuk
  face di dalam file `.ttc`. Tiap font ditampilkan dengan persentase cakupan kanjinya.
  Karakter yang tidak ada di font otomatis dilewati, jadi tidak muncul kotak kosong.
- **Tema per desain:** 15 tema untuk eye, 16 untuk glyphfill (10 dari daftar eye yang warnanya berbeda di mode itu,
  ditambah Sora, Kohaku, Wakaba, Fujiiro, Beni, Ai).
- **Warna:** 15 preset (Hinomaru `#BC002D`, Sakura, Ukiyo-e, Washi, Neon, Gold, dll.),
  setiap warna bisa diubah, geser
  hue/saturasi/kecerahan, dan tombol tema acak.
- **Karakter:** hiragana 46 + katakana 46 (dasar), kanji joyo (2136) + jinmeiyo (862),
  atur proporsi tiap kelompok, dan tambah karakter sendiri.
- Susunan acak tapi bisa diulang dengan `seed`.
- **Zona aman:** isi diperkecil bila perlu agar tidak ada huruf yang terpotong di tepi kanvas
  atau saat platform memotong foto profil menjadi bulat (margin bisa diatur).

## Instalasi

Butuh Python 3.10+.

```bash
git clone https://github.com/MatryoshX/agje-on-go-temp.git
cd agje-on-go-temp

python -m venv .venv
# Windows     : .venv\Scripts\activate
# macOS/Linux : source .venv/bin/activate

pip install -r requirements.txt
```

GUI memakai Tkinter:
- Windows dan macOS (Python dari python.org): sudah termasuk.
- Ubuntu/Debian: `sudo apt install python3-tk`
- macOS Homebrew: `brew install python-tk`

## GUI

```bash
python gui.py
```

Semua pengaturan ada di panel kiri, dalam bagian yang bisa dilipat dan digulir.
**Ganti desain (Eye atau Glyph fill) mengembalikan semua pengaturan ke bawaan** dan mengosongkan preview;
pakai **Save preset** dulu bila ingin menyimpannya.

1. Pilih **Eye** atau **Glyph fill**, atur seed.
2. **Eye options** / **Glyph fill options**: opsi desain. Di Glyph fill, **Template** memilih huruf besar atau
   bentuk ikon; **Load JSON** memakai bentuk buatan sendiri.
3. **Font & characters** (awalnya terlipat): pilih font dari daftar (kolom cari tersedia), atur karakter.
4. **Color** (awalnya terlipat): pilih tema atau ubah warna satu per satu.
5. **Output & safe zone**: potong bulat, ukuran simpan, zona aman (Square atau Circle, margin bawaan 8% dan 6%).
   Garis panduan di preview: biru = batas potong bulat, kuning = zona aman (tidak ikut tersimpan).
6. **Create preview** (mode mata butuh beberapa detik; ada tombol Cancel), lalu **Save PNG** (satu ukuran) atau
   **All sizes + .ico** (`NAMA_16.png` sampai `NAMA_1024.png` dan `NAMA.ico`).
   Centang **Auto-preview** agar otomatis memperbarui.

## CLI

```bash
python nirmana.py eye --theme Sakura --seed 5 --circle
python nirmana.py eye --safe-zone circle --safe-margin 6
python nirmana.py glyphfill --big-char 愛 --fill-size depth --fill-accent 0.15 --outline-accent
python nirmana.py glyphfill --theme Neon --big-char 渦 --fill-attempts 60000
python nirmana.py glyphfill --font-name "Noto Serif CJK JP Bold" --random-theme 7
python nirmana.py eye --theme Gold --color accent=#FF8800 --hue 20
python nirmana.py fonts --search gothic
python nirmana.py --help
```

Hasil disimpan di `output/` (diabaikan Git). Ganti dengan `--out`.

### Opsi umum

| Opsi | Keterangan |
|---|---|
| `--font PATH` `--font-index N` | Pakai file font tertentu (index untuk file `.ttc`) |
| `--font-name TEKS` | Pilih font dari daftar sistem lewat potongan nama |
| `--seed N` | Variasi susunan |
| `--theme NAMA` | Preset warna (`--palette` tetap bisa dipakai) |
| `--random-theme [SEED]` | Tema warna acak |
| `--accent "#hex"` | Warna aksen, default `#BC002D` |
| `--color KUNCI=#hex` | Ubah satu warna (boleh berulang), kunci ada di `--help` |
| `--hue` `--sat` `--bright` | Penyesuaian semua warna |
| `--kanji` | `joyo+jinmei` (default), `joyo`, `jinmei`, `kokuji` |
| `--no-hiragana` `--no-katakana` `--no-kanji` | Matikan kelompok karakter |
| `--weights 1,1,2` | Proporsi hiragana, katakana, kanji |
| `--extra-chars TEKS` | Karakter tambahan |
| `--circle` | Potong bulat (sudut di luar lingkaran transparan) |
| `--size N` | Sisi PNG hasil: 16, 24, 32, 48, 64, 128, 256, 400, 512, atau 1024 (bawaan); diperkecil dari render 1024 lalu ditajamkan |
| `--all-sizes` | Simpan semua ukuran di atas (`NAMA_16.png` sampai `NAMA_1024.png`) dan `NAMA.ico` (mengabaikan `--size`) |
| `--safe-zone square\|circle` | Zona aman: perkecil isi agar tidak melewati zona persegi atau bulat (bawaan: mati) |
| `--safe-margin PERSEN` | Margin zona aman dari tiap tepi, persen sisi kanvas (bawaan 8 untuk `square`, 6 untuk `circle`; 0 sampai 30) |
| `--preset FILE` | Muat pengaturan dari preset JSON buatan GUI |

Khusus `eye`: `--ornaments none|rings|full`, `--density`, `--orb-count`, `--bg-chars`.
Khusus `glyphfill`: `--big-char` (satu huruf; kosong = acak), `--fill-size random|depth`, `--fill-max` (px),
`--fill-attempts` (kepadatan), `--fill-accent PORSI` (0 sampai 0,5), `--outline-accent`. Ukuran pengisi
terkecil memakai `--min-size` (0 = 6 px). Bentuk ikon: `--shape heart|star|shield|padlock|sakura|crescent|house|drop|cloud|bolt`
atau `--shape-file bentuk.json`; keduanya menggantikan `--big-char`.

### Bentuk ikon dan bentuk kustom

Bentuk bawaan digambar lewat kode (`agje/shapes.py`), bukan dari gambar. Untuk bentuk sendiri, tulis berkas JSON berisi
poligon (titik `[x, y]`, skala bebas, y ke bawah). `polygons` digabung, lalu `holes` dilubangi:

```json
{"polygons": [[[0, 0], [1, 0], [0.5, 0.9]]],
 "holes": [[[0.4, 0.2], [0.6, 0.2], [0.5, 0.4]]]}
```

```bash
python nirmana.py glyphfill --shape-file bentuk.json --all-sizes --out output/logo.png
```

Bentuk diskalakan otomatis (sisi terpanjang 80% kanvas) dan dipusatkan. Pakai bentuk yang berbadan tebal: bagian
yang sangat tipis tidak bisa diisi huruf. Karakter simbol dari font (mis. ★ atau ♥) juga bisa dipakai
sebagai `--big-char` selama ada di font yang dipilih. Siluet dari gambar sendiri sengaja tidak didukung.

## Font

- Font sistem dipindai otomatis. Hasil pemindaian disimpan di `~/.agje/fonts_cache.json`
  supaya pembukaan berikutnya cepat. Pakai **Rescan** setelah memasang font baru.
- Taruh file font di folder `fonts/` (tidak di-commit) atau tambahkan folder lain lewat
  tombol **Add font folder**.
- Varian CJK untuk Korea/China (mis. `Noto Sans CJK KR`) disembunyikan karena bukan font Jepang.
- Daftar font gratis: https://fonts.google.com/?subset=japanese

## Struktur repo

```
.
├── gui.py              # buka GUI
├── nirmana.py          # CLI
├── agje/
│   ├── core.py         # mesin render (eye)
│   ├── glyphfill.py    # bentuk glyphfill (huruf besar atau ikon diisi huruf kecil)
│   ├── shapes.py       # bentuk ikon bawaan dan bentuk kustom (JSON)
│   ├── export.py       # simpan PNG satuan, semua ukuran dan .ico
│   ├── themes.py       # tema warna dan preset
│   ├── fonts.py        # pemindaian font Jepang
│   ├── charsets.py     # hiragana, katakana, kanji
│   ├── cli.py          # perintah CLI
│   └── gui.py          # antarmuka Tkinter
├── scripts/
│   ├── check.py        # satu perintah: format, lint, tes, versi, render
│   └── regenerate_kanji.py   # membuat ulang daftar kanji dari KANJIDIC2
├── tests/              # uji asap
├── fonts/              # font pribadi (tidak di-commit)
├── examples/           # gambar contoh
├── docs/               # ROADMAP, GUIDELINES, DATA, panduan GitHub, screenshot
├── .github/workflows/ci.yml   # CI (GitHub Actions)
├── pyproject.toml      # konfigurasi ruff
├── requirements.txt, requirements-dev.txt
└── CHANGELOG.md, NOTICE.md, LICENSE
```

## Pengembangan

```bash
pip install -r requirements.txt -r requirements-dev.txt
python scripts/check.py          # format, lint, tes, versi, render; semua harus [OK]
python scripts/check.py --fast   # tanpa uji render
ruff format .                    # rapikan format
```

Aturan kerja (checkpoint, format commit, tag, laporan "diuji / belum diuji") ada di
[docs/GUIDELINES.md](docs/GUIDELINES.md); keputusan khusus proyek ada di [docs/ROADMAP.md](docs/ROADMAP.md).
Asal data kanji dan catatan font: [docs/DATA.md](docs/DATA.md). Panduan upload dan sinkronisasi GitHub:
[docs/GITHUB_GUIDE.md](docs/GITHUB_GUIDE.md).

## Troubleshooting

- **`No module named tkinter`:** lihat bagian instalasi di atas.
- **Daftar font kosong / "Font Jepang tidak ketemu":** pasang font Jepang atau taruh di `fonts/`.
- **Kanji tertentu tidak muncul:** font belum mencakupnya (lihat persentase di daftar font).
- **Zona aman membuat gambar lebih kecil:** memang begitu; isi dikecilkan sekitar pusat sampai muat. Kecilkan margin atau matikan zona aman bila tidak perlu. Pada desain bawaan skalanya sekitar 0,85 sampai 0,89, jadi karakter ikut mengecil dengan perbandingan yang sama.
- **Preview mata lambat:** turunkan **Density** (mis. 100.000) untuk eksplorasi cepat.

## Lisensi

MIT, lihat [LICENSE](LICENSE). Sumber data kanji dan catatan font ada di [NOTICE.md](NOTICE.md).
