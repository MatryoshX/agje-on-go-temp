# Avatar Generator: Japan Edition

Generator profile picture bergaya **nirmana** dari karakter Jepang (hiragana,
katakana, kanji). Hasil **1024×1024 px**, bisa dipotong bulat (PNG transparan).
Tersedia lewat **antarmuka grafis (GUI)** dan **baris perintah (CLI)**.

![GUI](docs/gui.png)

| Mata | Mata (bulat) | Mata (washi) |
|---|---|---|
| ![](examples/eye-hinomaru.png) | ![](examples/eye-sakura-circle.png) | ![](examples/eye-washi.png) |

| Vortex | Vortex (bulat) | Vortex (font serif) |
|---|---|---|
| ![](examples/vortex-hinomaru.png) | ![](examples/vortex-neon-circle.png) | ![](examples/vortex-ukiyoe-serif.png) |

## Fitur

- **Dua desain:** `eye` (mata dari karakter, tanpa alis, dengan ornamen luar) dan
  `vortex` (pusaran spiral dengan kesan masuk ke dalam).
- **GUI:** preview langsung, galeri 6 variasi (susunan atau warna), simpan PNG,
  simpan/muat preset, salin perintah CLI yang setara.
- **Semua font Jepang di sistem** dipindai otomatis (Windows, macOS, Linux), termasuk
  face di dalam file `.ttc`. Tiap font ditampilkan dengan persentase cakupan kanjinya.
  Karakter yang tidak ada di font otomatis dilewati, jadi tidak muncul kotak kosong.
- **Tab Warna:** 15 preset (Hinomaru `#BC002D`, Sakura, Ukiyo-e, Washi, Neon, Emas, dll.),
  setiap warna bisa diubah, warna lengan vortex bisa ditambah/dikurangi, geser
  hue/saturasi/kecerahan, dan tombol tema acak.
- **Karakter:** hiragana 46 + katakana 46 (dasar), kanji joyo (2136) + jinmeiyo (862),
  atur proporsi tiap kelompok, dan tambah karakter sendiri.
- Susunan acak tapi bisa diulang dengan `seed`.

## Instalasi

Butuh Python 3.9+.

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

1. Tab **Desain**: pilih Mata atau Vortex, atur seed dan opsi desain.
2. Tab **Font & Karakter**: pilih font dari daftar (kolom cari tersedia), atur karakter.
3. Tab **Warna**: pilih preset atau ubah warna satu per satu.
4. **Buat preview** (mode mata butuh beberapa detik; ada tombol Batalkan).
   Centang **Auto-preview** agar otomatis memperbarui, paling nyaman untuk vortex.
5. **Galeri variasi**: buat 6 variasi (seed acak atau warna acak), klik salah satu untuk
   memakainya, lalu **Simpan PNG**.

## CLI

```bash
python nirmana.py eye --theme Sakura --seed 5 --circle
python nirmana.py vortex --theme Neon --arms 12 --twist 0.22
python nirmana.py vortex --font-name "Noto Serif CJK JP Bold" --random-theme 7
python nirmana.py eye --theme Emas --color accent=#FF8800 --hue 20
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
| `--arm-color "#hex"` | Warna lengan vortex (boleh berulang) |
| `--hue` `--sat` `--bright` | Penyesuaian semua warna |
| `--kanji` | `joyo+jinmei` (default), `joyo`, `jinmei`, `kokuji` |
| `--no-hiragana` `--no-katakana` `--no-kanji` | Matikan kelompok karakter |
| `--weights 1,1,2` | Proporsi hiragana, katakana, kanji |
| `--extra-chars TEKS` | Karakter tambahan |
| `--circle` | Potong bulat, PNG transparan |
| `--preset FILE` | Muat pengaturan dari preset JSON buatan GUI |

Khusus `eye`: `--ornaments none|rings|full`, `--density`, `--orb-count`, `--bg-chars`.
Khusus `vortex`: `--arms`, `--twist`, `--gap`, `--outer-radius`, `--upright`, `--core-char`.

## Font

- Font sistem dipindai otomatis. Hasil pemindaian disimpan di `~/.agje/fonts_cache.json`
  supaya pembukaan berikutnya cepat. Pakai **Pindai ulang** setelah memasang font baru.
- Taruh file font di folder `fonts/` (tidak di-commit) atau tambahkan folder lain lewat
  tombol **Tambah folder font...**.
- Varian CJK untuk Korea/China (mis. `Noto Sans CJK KR`) disembunyikan karena bukan font Jepang.
- Daftar font gratis: https://fonts.google.com/?subset=japanese

## Struktur repo

```
.
├── gui.py              # buka GUI
├── nirmana.py          # CLI
├── agje/
│   ├── core.py         # mesin render (eye, vortex)
│   ├── themes.py       # tema warna dan preset
│   ├── fonts.py        # pemindaian font Jepang
│   ├── charsets.py     # hiragana, katakana, kanji
│   ├── cli.py          # perintah CLI
│   └── gui.py          # antarmuka Tkinter
├── fonts/              # font pribadi (tidak di-commit)
├── examples/           # gambar contoh
├── tests/              # uji asap
└── docs/               # panduan GitHub, screenshot
```

Uji cepat: `python -m unittest discover -s tests -v`

## Troubleshooting

- **`No module named tkinter`:** lihat bagian instalasi di atas.
- **Daftar font kosong / "Font Jepang tidak ketemu":** pasang font Jepang atau taruh di `fonts/`.
- **Kanji tertentu tidak muncul:** font belum mencakupnya (lihat persentase di daftar font).
- **Preview mata lambat:** turunkan **Kepadatan** atau pakai vortex untuk eksplorasi cepat.

## Lisensi

MIT, lihat [LICENSE](LICENSE). Sumber data kanji dan catatan font ada di [NOTICE.md](NOTICE.md).
