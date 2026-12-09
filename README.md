# Avatar Generator: Japan Edition

Generator profile picture bergaya **nirmana** dari karakter Jepang (hiragana,
katakana, kanji). Hasil berukuran **1024×1024 px**, bisa dipotong bulat
(PNG transparan) untuk foto profil.

| Mode `eye` | Mode `eye` (bulat) | Mode `vortex` | Mode `vortex` (bulat) |
|---|---|---|---|
| ![eye](examples/eye-japan.png) | ![eye circle](examples/eye-teal-circle.png) | ![vortex](examples/vortex.png) | ![vortex circle](examples/vortex-amber-circle.png) |

## Fitur

- **eye**: mata yang tersusun dari karakter (sklera, iris, pupil, highlight),
  tanpa bentuk alis, dengan ornamen di luar mata (cincin, sinar, orb).
- **vortex**: pusaran spiral dengan kesan masuk ke dalam. Karakter mengecil
  dan menggelap ke pusat, mengikuti arah lengan spiral.
- Karakter: hiragana 46 + katakana 46 (dasar) + kanji joyo (2136) + jinmeiyo (862).
- Warna aksen merah bendera Jepang `#BC002D` (bisa diganti).
- Susunan acak tapi bisa diulang dengan `--seed`.

## Instalasi

Butuh Python 3.8+ dan font yang mendukung Jepang (Noto Sans CJK JP, Yu Gothic,
Meiryo, Hiragino, dll.).

```bash
git clone https://github.com/MatryoshX/agje-on-go-temp.git
cd avatar-generator-japan

python -m venv .venv
# Windows : .venv\Scripts\activate
# macOS/Linux : source .venv/bin/activate

pip install -r requirements.txt
```

## Pemakaian

```bash
python nirmana.py eye --palette japan --seed 5 --circle
python nirmana.py vortex --arms 9 --seed 2 --circle
python nirmana.py vortex --arms 12 --twist 0.25 --upright --core-char ""
python nirmana.py --help
```

Hasil disimpan di folder `output/` (diabaikan Git). Ganti dengan `--out`.

### Opsi umum (kedua mode)

| Opsi | Keterangan |
|---|---|
| `--font PATH` | Font Jepang. Kosong = dideteksi otomatis |
| `--seed N` | Ganti angka untuk variasi susunan |
| `--palette` | `teal`, `amber`, `green`, `violet`, `red`, `japan` |
| `--accent "#hex"` | Warna aksen, default `#BC002D` |
| `--kanji` | `joyo+jinmei` (default), `joyo`, `jinmei`, `kokuji` |
| `--circle` | Potong bulat, PNG transparan |
| `--out FILE` | Lokasi file hasil |

### Khusus `eye`

| Opsi | Keterangan |
|---|---|
| `--ornaments` | `none`, `rings` (cincin + orb), `full` (+ sinar) |
| `--attempts N` | Naikkan agar karakter lebih padat |
| `--min-size N` | Ukuran karakter terkecil (px) |
| `--bg-chars` | Isi latar dengan karakter redup |

### Khusus `vortex`

| Opsi | Keterangan |
|---|---|
| `--arms N` | Jumlah lengan spiral |
| `--twist F` | Kelengkungan spiral (besar = lebih rapat) |
| `--gap F` | Jarak antar lengan |
| `--outer-radius F` | Radius terluar |
| `--upright` | Karakter tidak diputar mengikuti spiral |
| `--core-char C` | Karakter di pusat (`""` untuk menonaktifkan) |

## Struktur repo

```
avatar-generator-japan/
├── nirmana.py          # script utama (mode eye dan vortex)
├── requirements.txt
├── examples/           # gambar contoh untuk README
├── docs/GITHUB_GUIDE.md  # langkah upload dan sinkronisasi ke GitHub
├── NOTICE.md           # sumber data dan lisensi pihak ketiga
├── LICENSE
└── .gitignore
```

## Troubleshooting

- **Muncul kotak kosong / font tidak ketemu:** pakai `--font` dengan path font Jepang.
- **Sebagian kanji jinmeiyo kosong:** font belum mencakup kanji itu. Pakai Noto Sans CJK JP.
- **Hasil kurang padat:** naikkan `--attempts` (mode eye).

## Lisensi

MIT, lihat [LICENSE](LICENSE). Sumber data kanji dan catatan font ada di [NOTICE.md](NOTICE.md).
