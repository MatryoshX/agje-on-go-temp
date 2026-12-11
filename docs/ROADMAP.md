# Avatar Generator: Japan Edition - Roadmap

Versi dokumen 1.0 | 2026-12-11 | Tingkat penerapan guideline: **Ringan** (lihat `docs/GUIDELINES.md` bagian 1)

Dokumen acuan proyek ini, untuk pemilik dan asisten AI. Aturan umum ada di `docs/GUIDELINES.md`;
yang tertulis di sini adalah keputusan khusus proyek dan penyimpangan dari guideline.

## 1. Ringkasan

Generator profile picture bergaya nirmana dari karakter Jepang (hiragana, katakana, kanji): desain
mata (`eye`) dan pusaran (`vortex`), 1024x1024 px, lewat antarmuka grafis (Tkinter) dan CLI.

## 2. Konteks kerja

- Dikerjakan pemilik bersama asisten AI. Asisten menguji di sandbox Linux; pemilik menjalankan hasilnya
  di komputernya sendiri dan melaporkan.
- Istilah teknis dijelaskan dengan bahasa awam (guideline bagian 11, butir 8).

## 3. Keputusan terkunci

| Hal | Keputusan |
|---|---|
| Bahasa dan versi | Python 3.10 atau lebih baru (sebelum CP3.1: 3.9) |
| Pustaka | `pillow`, `numpy`, `fonttools`; Tkinter (bawaan Python) untuk GUI. Dependensi baru butuh alasan tertulis |
| Alat pengembangan | `ruff` (format dan lint, versi dikunci di `requirements-dev.txt`), `unittest` untuk tes |
| Perintah pemeriksaan | `python scripts/check.py` (hijau sebelum commit) |
| OS | Lintas OS (Windows, macOS, Linux); GUI dan font diverifikasi pemilik di komputernya |
| Keluaran | PNG 1024x1024; opsi potong bulat (PNG transparan) |
| Karakter | Hiragana 46 + katakana 46 (dasar), kanji joyo (2136) + jinmeiyo (862); kokuji sebagai pilihan |
| Font | Tidak dikemas di repo; memakai font sistem, folder `fonts/` (tidak di-commit), atau folder tambahan |
| Jaringan | Program tidak memakai jaringan saat berjalan. Hanya `scripts/regenerate_kanji.py` (pengembangan) mengunduh data |
| Data pihak ketiga | KANJIDIC2 (CC BY-SA 4.0), dicatat di `NOTICE.md` dan `docs/DATA.md` |
| Lisensi | MIT |
| Versi | `agje/__init__.py` harus sama dengan entri teratas `CHANGELOG.md` (diperiksa `check.py`) |
| Commit | Satu baris: `CPn: deskripsi` (nomor CP di bagian 6) |
| Tag | `vX.Y.Z` beranotasi untuk tiap rilis (tanpa tag `cpN` di tingkat Ringan) |
| Cabang | Langsung di `main`; branch hanya untuk eksperimen berisiko (guideline bagian 5.4) |
| CI | GitHub Actions menjalankan `scripts/check.py` (Python 3.10 dan 3.13, Ubuntu) |

## 4. Penyimpangan dari guideline

1. **Bahasa kode.** Default guideline: komentar, docstring, dan teks tampilan program berbahasa Inggris.
   Proyek ini memakai **Indonesia** untuk komentar, docstring, dan teks CLI/GUI (keputusan sejak awal;
   identifier tetap Inggris). Penyeragaman ke Inggris bisa dikerjakan sebagai CP mekanis terpisah bila
   pemilik menginginkan (lihat backlog).
2. **Tingkat Ringan.** Tanpa model ancaman penuh, tanpa tag `cpN`, tanpa skrip verifikasi per CP (satu
   `scripts/check.py` untuk semuanya), pelacak status ringkas, dan paket `APPLY.md` yang singkat.

## 5. Aturan proyek

1. Logika (`agje/core.py`, `themes.py`, `fonts.py`, `charsets.py`) tidak tahu apa pun tentang GUI atau
   CLI. `cli.py` dan `gui.py` hanya memanggilnya (guideline bagian 7).
2. Hasil render deterministik untuk `seed` dan pengaturan yang sama.
3. File preset JSON berversi (`"version"`); perubahan struktur menaikkan versi dan tetap bisa membaca yang lama.
4. Font, hasil gambar (`output/`), dan rahasia tidak masuk git (`.gitignore`; diperiksa `check.py`).
5. Tema warna baru ditambahkan lewat `PRESETS` di `agje/themes.py`, bukan di dalam kode render.
6. Perubahan daftar karakter dilakukan lewat `scripts/regenerate_kanji.py`, bukan menyunting `charsets.py` dengan tangan.
7. Setiap rilis: `python scripts/check.py` hijau, `CHANGELOG.md` dan versi diperbarui, laporan "diuji / belum diuji".
8. Alat bantu GUI yang tidak bisa diuji di sandbox (jendela asli, font sistem pemilik) dilaporkan sebagai
   "belum diuji" sampai pemilik memverifikasi.

## 6. Daftar CP

| CP | Versi | Isi | Selesai bila |
|---|---|---|---|
| CP1 | 0.1.0 | Skrip awal `nirmana.py`: mode `eye` dan `vortex`, paket GitHub pertama | Gambar 1024x1024 terbentuk, repo di GitHub |
| CP2 | 0.2.0 | GUI, pemilih font Jepang, tab warna, preset, kanji joyo + jinmeiyo, kode dipecah jadi paket `agje/` | `python gui.py` membuka GUI, preview dan galeri variasi bekerja, tes lulus |
| CP3 | 0.2.1 | Guideline diterapkan: ROADMAP, `check.py`, ruff, CI, CHANGELOG, `docs/DATA.md`, `.gitattributes` | `check.py` semua `[OK]`, GUI tetap berjalan, workflow CI hijau di GitHub |
| CP3.1 | 0.2.2 | Perbaikan CI: hapus Python 3.9, matriks 3.10 dan 3.13, naikkan versi action | Workflow CI hijau di seluruh matriks dan lencana README `passing`; `check.py` semua `[OK]` |

## 7. Backlog (usulan, belum disetujui)

- Pilihan bobot huruf untuk variable font (slider ketebalan).
- Latar transparan (selain potong bulat).
- Teks sendiri (nama atau kalimat) sebagai isi karakter.
- Mata dari foto: ukuran karakter mengikuti terang-gelap gambar yang diunggah.
- Desain baru: mandala/seigaiha (pola gelombang), kanji besar yang diisi karakter kecil, vortex dengan gradasi memudar.
- Ekspor ukuran lain (512, 2048 px, SVG) dan animasi vortex berputar (GIF/MP4).
- Tema warna dari gambar.
- Paket aplikasi (`.exe`/`.app`) lewat PyInstaller, dibangun otomatis di CI saat tag rilis dibuat (CD).
- Matriks CI Windows dan macOS (font sistem berbeda).
- Penyeragaman bahasa kode ke Inggris (CP mekanis, lihat bagian 4).

## 8. Di luar cakupan

Layanan online atau akun, telemetri, pembuatan gambar dengan model AI generatif, dan menyertakan
file font di repo.

## 9. Pelacak status

| CP | Status | Tag git | Tanggal |
|---|---|---|---|
| CP1 | Selesai | v0.1.0 | 2026-12-09 |
| CP2 | Selesai | v0.2.0 | 2026-12-11 |
| CP3 | Selesai dengan temuan (A4 dan A6: CI merah di Python 3.9, diperbaiki di CP3.1) | v0.2.1 | 2026-12-11 |
| CP3.1 | Dikirim, menunggu verifikasi pemilik | v0.2.2 | - |

Tanggal "Selesai" = tanggal commit masuk ke GitHub.

## 10. Catatan perubahan

- 2026-12-11, CP3 (versi 0.2.1; tanpa perubahan fitur): (1) Guideline dari repo Credential Manager
  diterapkan di tingkat Ringan; dua penyimpangan dicatat di bagian 4. (2) `ruff` dipilih sebagai satu alat
  untuk format dan lint (cepat, satu konfigurasi di `pyproject.toml`); aturan: `E`, `W`, `F`, `I`, `B`, `UP`
  dengan `E501` diabaikan karena formatter yang mengatur panjang baris (120). Hasil awal: 13 temuan
  (urutan impor, 2 impor dan 1 variabel tak terpakai, 3 `raise` dalam `except` tanpa `from`, 1 format
  persen) dan 9 dari 14 berkas belum terformat; semuanya diperbaiki, 7 tes tetap lulus. Perbaikan format
  bersifat mekanis (sekitar 210 baris berubah) dan tidak mengubah perilaku. (3) `scripts/check.py`
  memeriksa format, lint, kompilasi, tes, kecocokan versi program dengan CHANGELOG, kebersihan git, dan satu
  render lewat CLI; keluarannya ASCII agar aman di konsol Windows. (4) CI: satu job Ubuntu dengan
  Python 3.9 dan 3.12 serta `fonts-noto-cjk` supaya tes render tidak dilewati; izin `contents: read`;
  versi `ruff` dikunci. Windows dan macOS tidak dimasukkan dulu (menit lebih mahal dan font berbeda).
  (5) `docs/DATA.md` dan `scripts/regenerate_kanji.py` menjelaskan dan mereproduksi daftar kanji; hasilnya
  identik dengan `charsets.py` (diuji lewat database lokal dan lewat unduhan dari PyPI). Daftar kokuji
  (29) ditulis tangan dan belum dicocokkan dengan sumber resmi.
  Tidak ada perubahan dependensi runtime atau format preset. Diuji di sandbox Linux (Python 3.12,
  ruff 0.17.7): `check.py` hijau, 7 tes lulus, GUI dibuka di layar virtual. BELUM diuji: workflow CI di
  GitHub, `check.py` di Windows/macOS, Python 3.9 sungguhan (hanya diperiksa lewat `ruff` target `py39`),
  dan GUI di komputer pemilik setelah pemformatan; itulah yang diverifikasi pemilik.
- 2026-12-11, CP3.1 (versi 0.2.2; perbaikan CP3, tanpa perubahan fitur): (1) Temuan verifikasi CP3 (A4, A6):
  job CI Python 3.9 gagal di langkah `setup-python` karena `ubuntu-latest` kini Ubuntu 26.04 dan manifes
  `actions/python-versions` tidak memuat build 3.9 untuk 26.04 (3.9 hanya ada untuk 22.04 dan 24.04; 3.10
  sampai 3.14 ada untuk 26.04, dicek di manifes). Kode tidak bermasalah; `check.py` belum pernah berjalan di 3.9.
  (2) Keputusan pemilik: Python 3.9 tidak dipertahankan (sudah melewati akhir dukungannya, tidak ada pengguna
  yang membutuhkannya). Versi minimum menjadi 3.10; matriks CI 3.10 (batas bawah) dan 3.13 (versi di komputer
  pemilik, 3.13.1); `ruff` target `py310`. Runner tidak dikunci ke Ubuntu lama karena hanya menunda masalah.
  (3) Peringatan Node.js 20: `actions/checkout` dan `actions/setup-python` dinaikkan dari `v4`/`v5` ke `v7`
  (rilis mayor terbaru menurut hasil pencarian; setup-python berjalan di Node.js 24 sejak `v6`). Bila `v7`
  bermasalah di runner, mundur ke `v6`.
  Tidak ada perubahan dependensi, format preset, atau perilaku program.
  BELUM diuji: workflow CI di GitHub (termasuk `v7` kedua action), dan 3.10 sungguhan di komputer mana pun
  (hanya `ruff` target `py310`); itulah yang diverifikasi pemilik.

## 11. Glosarium singkat

- **CP (checkpoint):** satu tahap pekerjaan dengan paket, commit, dan kriteria "selesai bila" sendiri.
- **Nirmana:** karya rupa dua dimensi yang disusun dari unsur dasar (titik, garis, bidang) dengan prinsip komposisi.
- **Joyo, jinmeiyo, kokuji:** kanji untuk penggunaan umum (daftar resmi), kanji khusus untuk nama, dan kanji ciptaan Jepang.
- **CI:** pemeriksaan otomatis di server (GitHub Actions) setiap kali ada push atau pull request.
- **Lint dan format:** pemeriksaan gaya dan kesalahan umum kode, dan perapian tampilan kode secara otomatis.
