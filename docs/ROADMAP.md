# Avatar Generator: Japan Edition - Roadmap

Versi dokumen 1.11 | 2026-12-23 | Tingkat penerapan guideline: **Ringan** (lihat `docs/GUIDELINES.md` bagian 1)

Dokumen acuan proyek ini, untuk pemilik dan asisten AI. Aturan umum ada di `docs/GUIDELINES.md`;
yang tertulis di sini adalah keputusan khusus proyek dan penyimpangan dari guideline.

## 1. Ringkasan

Generator profile picture bergaya nirmana dari karakter Jepang (hiragana, katakana, kanji): desain
mata (`eye`) dan isi huruf (`glyphfill`), 1024x1024 px, lewat antarmuka grafis (Tkinter) dan CLI.

**Arah baru (dokumen 1.4, 2026-12-19):** proyek dipersempit menjadi dua bentuk saja, `eye` dan `glyphfill`
mode isi area, dengan `glyphfill` diperluas ke bentuk ikon (termasuk untuk logo aplikasi). Vortex, mode
mengikuti goresan, dan latar transparan sudah dihapus lewat CP8 (v0.7.0) dan CP9 (v0.8.0). Riwayat di bagian 10
tetap menyebut vortex apa adanya; bagian lain dokumen ini menggambarkan keadaan kode sekarang.

## 2. Konteks kerja

- Dikerjakan pemilik bersama asisten AI. Asisten menguji di sandbox Linux; pemilik menjalankan hasilnya
  di komputernya sendiri dan melaporkan.
- Istilah teknis dijelaskan dengan bahasa awam (guideline bagian 11, butir 8).

## 3. Keputusan terkunci

| Hal | Keputusan |
|---|---|
| Bahasa dan versi | Python 3.10 atau lebih baru (sebelum CP3.1: 3.9) |
| Pustaka | `pillow`, `numpy`, `fonttools`; Tkinter (bawaan Python) untuk GUI. Dependensi baru butuh alasan tertulis |
| Dependensi opsional | Tidak ada (`scikit-image` dan `requirements-extra.txt` dihapus di CP8) |
| Alat pengembangan | `ruff` (format dan lint, versi dikunci di `requirements-dev.txt`), `unittest` untuk tes |
| Perintah pemeriksaan | `python scripts/check.py` (hijau sebelum commit) |
| OS | Lintas OS (Windows, macOS, Linux); GUI dan font diverifikasi pemilik di komputernya |
| Keluaran | PNG 1024x1024; opsi potong bulat (PNG transparan); zona aman opsional (mulai CP4); ukuran simpan 16, 24, 32, 48, 64, 128, 256, 400, 512, 1024, satuan atau sekaligus dengan `.ico` sampai 256 px (CP13); ukuran di bawah 1024 ditajamkan (CP13) |
| Bentuk ikon | 10 bentuk bawaan digambar lewat kode (`agje/shapes.py`: heart, star, shield, padlock, sakura, crescent, house, drop, cloud, bolt) dan bentuk kustom dari poligon JSON. Sumber bentuk tidak boleh berasal dari gambar milik pengguna (CP10) |
| Karakter | Hiragana 46 + katakana 46 (dasar), kanji joyo (2136) + jinmeiyo (862); kokuji sebagai pilihan |
| Font | Tidak dikemas di repo; memakai font sistem, folder `fonts/` (tidak di-commit), atau folder tambahan |
| Jaringan | Program tidak memakai jaringan saat berjalan. Hanya `scripts/regenerate_kanji.py` (pengembangan) mengunduh data |
| Data pihak ketiga | KANJIDIC2 (CC BY-SA 4.0), dicatat di `NOTICE.md` dan `docs/DATA.md` |
| Lisensi | MIT |
| Versi | `agje/__init__.py` harus sama dengan entri teratas `CHANGELOG.md` (diperiksa `check.py`) |
| Commit | Satu baris: `CPn: deskripsi` (nomor CP di bagian 6) |
| Tag | `vX.Y.Z` beranotasi untuk tiap rilis (tanpa tag `cpN` di tingkat Ringan) |
| Cabang | Langsung di `main`; branch hanya untuk eksperimen berisiko (guideline bagian 5.4) |
| CI | GitHub Actions menjalankan `scripts/check.py` (Python 3.10 dan 3.13, Ubuntu; dua job sejak CP8) |

## 4. Penyimpangan dari guideline

1. **Bahasa kode (selesai di CP12).** Komentar, docstring, dan teks CLI/GUI kini berbahasa Inggris sesuai
   guideline bagian 10; dokumen dan pesan skrip tetap Indonesia.
2. **Tingkat Ringan.** Tanpa model ancaman penuh, tanpa tag `cpN`, tanpa skrip verifikasi per CP (satu
   `scripts/check.py` untuk semuanya), pelacak status ringkas, dan paket `APPLY.md` yang singkat.

## 5. Aturan proyek

1. Logika (`agje/core.py`, `glyphfill.py`, `shapes.py`, `export.py`, `themes.py`, `fonts.py`, `charsets.py`) tidak tahu apa pun tentang GUI atau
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
| CP4 | 0.3.0 | Zona aman: opsi agar semua elemen berada di dalam kanvas (mode persegi dan lingkaran, margin dapat diatur, bawaan 8% persegi dan 6% bulat), garis panduan di preview, perbaikan versi Python di `docs/GUIDELINES.md` (sekitar 200 baris) | Tidak ada piksel berisi di luar zona aman (diuji lewat tes untuk kedua mode dan kedua desain); `check.py` semua `[OK]`; preview menampilkan garis panduan |
| CP5 | 0.4.0 | Bentuk baru `glyphfill`, mode **isi area**: huruf besar (hiragana, katakana, atau kanji; dipilih atau acak) sebagai cetakan, goresannya diisi huruf kecil yang bervariasi ukuran; aksen merah opsional (sekitar 350 baris) | Huruf besar terbaca jelas; pengisi tidak keluar dari bentuk huruf (diuji dengan tes); hasil sama untuk seed yang sama; tersedia di CLI dan GUI |
| CP6 | 0.5.0 | Mode **mengikuti goresan** pada `glyphfill`: penipisan garis tengah dengan backend A (algoritma sendiri, tanpa dependensi baru) dan B (`scikit-image`, ekstra opsional), pilihan backend dan perbandingannya di GUI (sekitar 400 sampai 450 baris) | Tanpa scikit-image program berjalan penuh dengan A; dengan scikit-image B dapat dipilih; garis tengah terhubung dan berada di dalam huruf (tes sifat, bukan kesamaan piksel); CI punya jalur tanpa dan dengan ekstra; perbandingan A dan B (waktu, kesan hasil) dicatat |
| CP7 | 0.6.0 | Ekspor: ukuran 1024, 512, 400 dan latar transparan tanpa potong bulat (sekitar 200 baris) | PNG keluar dengan ukuran yang dipilih; latar transparan terbukti lewat tes kanal alfa |
| CP8 | 0.7.0 | **Diubah (2026-12-19).** Pangkas CP6 dan CP7: hapus mode mengikuti goresan (backend A dan B, `scikit-image`, `requirements-extra.txt`, jalur CI ekstra, tombol bandingkan, pilihan susunan dan arah huruf) dan opsi latar transparan (render dua kali dan perhitungan alfa). Ukuran simpan 1024/512/400, "Semua ukuran", dan potong bulat tetap. Lebih dari 300 baris dihapus; ukuran dikunci di awal CP | Mode eye dan isi area menghasilkan gambar **identik bit-demi-bit** dengan v0.6.0 (tanpa transparan); opsi yang dihapus hilang dari CLI, GUI, README, dan CHANGELOG mencatatnya; preset lama mengikuti keputusan di bagian 10 (mode goresan ditolak dengan pesan jelas, bidang yang dihapus diabaikan dengan peringatan; diuji dengan fixture); `check.py` OK; CI dua job hijau |
| CP9 | 0.8.0 | **Diubah (2026-12-19).** Pangkas vortex: kode (termasuk slot warna tema `arms`, `core_glow`, `core_char`), tes, `check.py`, `nirmana.py`, README, dan panduan; tiga gambar contoh `vortex-*` diganti tiga contoh `glyphfill`; preset lama berdesain vortex ditolak dengan pesan jelas (bagian 10). Sekitar 200 baris dihapus di `agje/`, dikunci di awal CP | Mode eye dan isi area identik bit-demi-bit dengan v0.7.0; kata `vortex` tidak tersisa di kode dan dokumen pengguna; `check.py` OK |
| CP10 | 0.9.0 | **Diubah (2026-12-19), digabung dengan CP11 (2026-12-20).** `glyphfill` untuk ikon (isi area): cetakan berasal dari bentuk ikon, bukan huruf besar, lalu diisi huruf kecil yang tersedia. Sumber bentuk: set bentuk bawaan yang digambar lewat kode (daftar bentuk ditetapkan di awal CP) atau sumber lain yang tidak berasal dari gambar milik pengguna. Daftar bentuk dikunci 2026-12-20: 10 bentuk bawaan dan bentuk kustom dari berkas JSON; siluet dari gambar pengguna ditolak. Dikunci di awal CP sekitar 250 baris (gabungan dengan CP11: sekitar 400) | Ikon terbaca; pengisi tidak keluar dari bentuk ikon (tes, 10 bentuk dan satu bentuk kustom); hasil sama untuk seed yang sama; patuh zona aman (persegi dan bulat); tersedia di CLI dan GUI; hasil tanpa bentuk identik bit-demi-bit dengan v0.8.0 |
| CP11 | 0.9.0 (bukan 0.10.0) | **Digabung ke CP10 (2026-12-20).** Ekspor set logo aplikasi: PNG 16, 24, 32, 48, 64, 128, 256, 512, 1024 dan satu `.ico` (format `.ico` berhenti di 256 px). Dikirim bersama CP10 sebagai v0.9.0, tidak punya versi atau tag sendiri | `.ico` memuat semua ukuran sampai 256 (tes); bingkai `.ico` sama dengan PNG-nya; ukuran kecil (16 dan 32 px) diperiksa keterbacaan siluetnya lewat tes kontras |
| CP12 | 0.10.0 | Hapus galeri variasi di GUI (tombol "Acak seed" dan "Tema acak" tetap). Bahasa kode ke Inggris: komentar, docstring, teks GUI dan CLI, pesan `check.py` tetap Indonesia (guideline bagian 10). Label tombol tanpa `...`. Tombol muat/simpan preset tidak lagi terpotong. Tanpa perubahan hasil gambar | Hasil render identik bit-demi-bit dengan v0.9.0; tidak ada teks Indonesia di kode dan teks tampilan program (kecuali pesan skrip); preset lama tetap terbaca; kedua tombol preset utuh pada 1080 x 700 di kedua mode; galeri variasi tidak ada lagi di GUI, kode, dan README; `check.py` OK |
| CP13 | 0.11.0 | Ekspor digabung: satu daftar ukuran simpan satuan (16, 24, 32, 48, 64, 128, 256, 400, 512, 1024); "Semua ukuran" dan "Set logo" menjadi satu tombol yang menulis semua ukuran dan `.ico`; CLI mengikuti. Ukuran di bawah 1024 diperkecil di ruang warna linear lalu ditajamkan, tanpa mengubah desain | Semua ukuran bisa disimpan satuan dan sekaligus (GUI dan CLI); PNG 1024 identik bit-demi-bit dengan v0.10.0; ukuran kecil terbukti lebih kontras atau tajam daripada LANCZOS biasa lewat tes terukur; potong bulat tanpa pinggiran gelap/terang; pemilik membandingkan 512, 256, 128 secara visual |
| CP14 | 0.12.0 | Tab `Font & Karakter` dan `Warna` dilebur ke `Desain`, dengan bagian yang bisa dilipat dan panel yang bisa digulir; font dan warna terpisah per mode, tiap mode punya daftar tema sendiri; tata letak panel kanan menyesuaikan jendela 1080 x 700 | Pada 1080 x 700 semua kontrol terjangkau dan preview tidak tertutup; mengubah font atau warna di satu mode tidak mengubah mode lain; isi huruf hanya menampilkan warna yang dipakainya (latar, pengisi, aksen); preset lama tetap terbaca; hasil untuk tema yang sama identik bit-demi-bit dengan v0.11.0 |

Fase native (CP15 dan seterusnya) ada di [ROADMAP-V2.md](ROADMAP-V2.md).

Catatan CP4 sampai CP14: perkiraan ukuran dan versi bersifat usulan. Isi, urutan, dan pemecahan CP yang belum
dikerjakan boleh berubah atas keputusan pemilik dan dicatat di bagian 10. Ukuran dikunci di awal tiap CP.

## 7. Backlog (usulan, belum disetujui)

- Pilihan bobot huruf untuk variable font (slider ketebalan).
- Teks sendiri (nama atau kalimat) sebagai isi karakter.
- Mata dari foto: ukuran karakter mengikuti terang-gelap gambar yang diunggah.
- Desain baru: mandala/seigaiha (pola gelombang).
- Siluet bentuk dari gambar PNG milik pengguna (ditolak di CP10 sesuai ROADMAP; masuk lagi hanya bila pemilik mencabut batasan itu).
- Editor bentuk kustom di GUI (CP10 hanya memuat berkas JSON).
- Ekspor ukuran 2048 px dan SVG.
- Tema warna dari gambar.
- Matriks CI Windows dan macOS (font sistem berbeda).

Sudah dipindah ke daftar CP (bagian 6): kanji besar yang diisi karakter kecil (CP5), ekspor 512/400 (CP7), dan
ikon untuk logo aplikasi (CP10, CP11; dikerjakan bersama di v0.9.0). Bahasa kode (CP12) dan tata letak 1080 x 700 (CP14). Latar transparan (CP7) dan mode mengikuti goresan (CP6) dihapus di CP8.

## 8. Di luar cakupan

Layanan online atau akun, telemetri, pembuatan gambar dengan model AI generatif, dan menyertakan
file font di repo.

## 9. Pelacak status

| CP | Status | Tag git | Tanggal |
|---|---|---|---|
| CP1 | Selesai | v0.1.0 | 2026-12-09 |
| CP2 | Selesai | v0.2.0 | 2026-12-11 |
| CP3 | Selesai dengan temuan (A4 dan A6: CI merah di Python 3.9, diperbaiki di CP3.1) | v0.2.1 | 2026-12-11 |
| CP3.1 | Selesai (B1 sampai B5 sesuai) | v0.2.2 | 2026-12-11 |
| CP4 | Selesai (diverifikasi pemilik di Windows; C0 sampai C6 dan C8 sampai C9 sesuai, C7 diuji dengan preset buatan versi baru) | v0.3.0 | 2026-12-14 |
| CP5 | Selesai (check.py OK, D1 sampai D12 sesuai; pratinjau sekitar 4 sampai 5 detik) | v0.4.0 | 2026-12-17 |
| CP6 | Selesai (check.py OK, E1 sampai E9 sesuai, E10 empat job CI hijau) | v0.5.0 | 2026-12-17 |
| CP7 | Selesai (check.py OK, F1 sampai F10 sesuai, CI hijau; fiturnya sebagian dihapus di CP8) | v0.6.0 | 2026-12-18 |
| CP8 | Selesai (check.py OK, G1 sampai G8 sesuai, CI hijau) | v0.7.0 | 2026-12-19 |
| CP9 | Selesai (check.py semua OK, H1 sampai H8 sesuai, CI hijau, README menampilkan tiga contoh isi huruf) | v0.8.0 | 2026-12-20 (commit `8f4f428`) |
| CP10 | Selesai (check.py semua OK, I1 sampai I9 sesuai, CI hijau) | v0.9.0 | 2026-12-20 (commit `edc6add`) |
| CP11 | Selesai, digabung ke CP10 (satu paket, satu versi v0.9.0) | v0.9.0 | 2026-12-20 (commit `edc6add`) |
| CP12 | Selesai (check.py semua OK, J1 sampai J6 sesuai, CI hijau) | v0.10.0 | 2026-12-23 (commit `95af5b5`) |
| CP13 | Selesai (check.py semua OK, K1 sampai K9 sesuai, CI hijau) | v0.11.0 | 2026-12-23 (commit `010f43f`) |
| CP14 | Selesai (check.py semua OK, L1 sampai L9 sesuai, CI hijau) | v0.12.0 | 2026-12-23 (commit `29578cb`) |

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

- 2026-12-13, verifikasi CP3.1: B1 sampai B5 sesuai. Temuan: versi minimum Python di `docs/GUIDELINES.md`
  masih menyebut 3.9 (di `PROJECT-GUIDELINES.md` milik pemilik sudah diubah); diperbaiki di CP4.
- 2026-12-13, perencanaan (versi dokumen 1.1; tanpa perubahan kode): (1) Rencana CP4 sampai CP10 disusun dari
  keinginan pemilik: variasi bentuk "huruf diisi huruf" dan opsi batas agar elemen tidak terpotong untuk foto
  profil, ditambah saran asisten yang disetujui pemilik (ekspor multi-ukuran, hanko, ensō, tategaki, nama
  dalam katakana). (2) Keputusan desain pemilik untuk `glyphfill`: elemen utama dan pengisi memakai ketiga
  jenis huruf (hiragana, katakana, kanji); ukuran pengisi boleh bervariasi; aksen merah opsional, tidak
  selalu ada; **kedua** cara pengisian disediakan sebagai pembanding (isi area, CP5; mengikuti goresan, CP6).
  (3) Mode mengikuti goresan butuh garis tengah goresan, sedangkan font hanya memberi bentuk berisi. Dua
  backend: A, algoritma penipisan sendiri (Zhang-Suen) memakai `numpy` yang sudah menjadi dependensi
  sehingga tanpa dependensi baru; B, `scikit-image` sebagai dependensi **opsional** (ekstra). Alasan B opsional:
  dependensinya besar dan hanya dipakai sebagai pembanding kualitas; program wajib berjalan tanpanya. Pemilik
  menyetujui keduanya. CI akan punya jalur tanpa dan dengan ekstra, dan perbandingan A dan B diukur dengan angka.
  (4) Daftar awal yang diusulkan di chat diperbaiki setelah membaca kode: galeri 6 variasi, seed dengan tombol
  "Acak seed", potong bulat, dan penyaringan huruf yang tidak ada di font **sudah ada** sejak CP2, sehingga
  CP "seed dan galeri" dan "cek cakupan font" yang semula diusulkan tidak dibuat; sisanya menjadi CP7 (ekspor)
  dan CP10 (galeri diperluas). (5) CP4 dikerjakan di chat tersendiri (satu CP satu chat).
  Tidak ada perubahan dependensi runtime, format preset, atau kode. BELUM diuji: tidak ada yang perlu diuji
  (hanya dokumen).

- 2026-12-14, CP4 (versi 0.3.0; cakupan CP tidak berubah, bawaan margin bulat diperjelas): (1) Keputusan pemilik:
  margin bawaan 8% untuk zona persegi dan 6% untuk zona bulat, bisa diatur dari GUI dan CLI. Margin = persen dari
  sisi kanvas pada tiap tepi, jadi zona persegi berukuran 1024 x 0,84 = 860 px dan zona bulat berdiameter
  1024 x 0,88 = 901 px (jari-jari `S * (0,5 - margin)` untuk keduanya). (2) Cara kerja: tiap renderer mencatat
  jangkauan terjauh karakternya dari pusat (`Extent`: sumbu untuk persegi, jarak untuk bulat); setelah render,
  gambar dikecilkan sekitar pusat dengan LANCZOS sampai jangkauan itu muat di zona, dan **tidak pernah
  diperbesar**. Dipilih daripada menggeser semua konstanta desain (ratusan angka di `build_eye_maps`) supaya
  perubahan kecil dan tidak mengubah desain bila zona aman mati. Harga: karakter ikut mengecil; skala diukur
  0,852 (mata, persegi), 0,888 (mata, bulat), 0,845 (vortex, persegi), 0,886 (vortex, bulat) pada pengaturan
  bawaan. (3) Dua penyesuaian agar isi benar-benar tidak terpotong dan tidak mengecil berlebihan: vortex membuang
  huruf yang lingkaran pembatasnya (0,75 x ukuran) menyentuh tepi kanvas, dan karakter latar mata (`--bg-chars`)
  dibatasi ke radius 500 (tepi luar cincin) saat zona aman aktif; tanpanya latar penuh membuat isi mengecil
  menjadi persegi kecil (sekitar 0,62). (4) Cadangan 3 px (jangkauan kernel LANCZOS) dan kotak huruf eye
  dilebihkan 10% plus 1 px agar tepi huruf dan sisa resampling tetap di dalam zona. (5) Preset: bidang
  `safe_zone` dan `safe_margin` ditambahkan dengan nilai bawaan (mati, None); versi preset tetap 1. Preset lama
  terbaca (zona aman mati). Konsekuensi yang diterima: program versi lama yang membuka preset baru mengabaikan
  bidang itu (zona aman hilang diam-diam). (6) GUI: kotak Zona aman (Mati/Persegi/Bulat, slider margin 0 sampai
  20%), ganti bentuk mengembalikan margin ke bawaan bentuk itu; garis panduan biru (batas potong bulat) dan kuning
  (zona aman) digambar hanya pada salinan tampilan dari opsi yang dipakai saat render, jadi `self.image` dan PNG
  tersimpan tidak berubah (diuji). (7) `docs/GUIDELINES.md` disamakan dengan salinan pemilik (matriks CI 3.10 dan
  3.12 di bagian 14 dan Lampiran E; temuan verifikasi CP3.1). Catatan: CI repo ini memakai 3.10 dan 3.13
  (bagian 3), sedangkan contoh di GUIDELINES menyebut 3.12; itu contoh, bukan keputusan proyek.
  Tidak ada perubahan dependensi atau profil build.
  Ukuran: sekitar 150 baris kode efektif di `agje/` (perkiraan 200); tes baru 198 baris. Diuji di sandbox Linux
  (Python 3.12.3, ruff 0.17.7, Pillow 13.0.0, Noto CJK): `check.py`, 23 tes (7 lama + 16 baru, termasuk
  geometri zona, validasi, preset lama, CLI roundtrip, 4 desain x 2 zona x 2 margin diukur per piksel); hasil
  dengan zona aman mati **identik bit-demi-bit** dengan v0.2.2 pada 5 kasus (hash SHA-256 sebelum dan sesudah);
  20 render pengukuran: 0 piksel di luar zona; uji mutasi (4 perubahan sengaja pada kode) semuanya ditangkap tes;
  GUI sungguhan di layar virtual (Xvfb) untuk mata dan vortex, termasuk muat dan simpan preset. BELUM diuji:
  workflow CI di GitHub (Python 3.10 dan 3.13), Python 3.10 sungguhan (hanya `ruff` target `py310`; sintaks
  `float | None` butuh 3.10), GUI dan font sistem di komputer pemilik (Windows), tampilan di platform yang
  memotong foto profil bulat, dan `check.py` di Windows/macOS; itulah yang diverifikasi pemilik.
  Temuan di luar CP4 (belum diperbaiki): pada jendela 1080 x 700 (ukuran minimum) bagian bawah preview
  tampak tertutup galeri; panel kanan tidak diubah di CP4.
- 2026-12-14, verifikasi CP4: pemilik memverifikasi paket `agje-cp4.zip` di Windows; verifikasi otomatis semua
  `[OK]`, C0 sampai C6 dan C8 sampai C9 sesuai. C7 (preset): pemilik belum punya preset buatan versi sebelumnya,
  jadi diuji dengan menyimpan preset di versi baru lalu memuatnya kembali (hasil sesuai); muat preset lama sudah
  diuji di tes otomatis, bukan di komputer pemilik. Commit `fc30e7a`, tag `v0.3.0`. Temuan: pada jendela
  1080 x 700 bagian bawah preview tertutup galeri; terjadi juga di komputer pemilik (tangkapan layar dikirim).
  Keputusan pemilik 2026-12-15: masuk backlog (bagian 7), tidak ada CP4.1.
- 2026-12-15, CP5 (versi 0.4.0; cakupan CP tidak berubah): (1) Keputusan pemilik: **kedua** cara ukuran pengisi
  disediakan sebagai pembanding (`random`: acak antara terkecil dan terbesar; `depth`: besar di dalam goresan,
  mengecil di dekat tepi); aksen merah dua bentuk yang bisa dipilih terpisah (`--fill-accent` untuk sebagian
  pengisi, `--outline-accent` untuk garis tepi huruf besar), keduanya mati secara bawaan; temuan tata letak
  1080 x 700 masuk backlog. (2) Cara kerja (modul baru `agje/glyphfill.py`, tanpa dependensi baru): huruf besar
  digambar dengan sisi terpanjang 0,80 x kanvas tepat di tengah; wilayah isi = bentuk huruf diperkecil 2 px
  (jarak dari tepi, sekaligus tempat garis aksen); peta kedalaman dihitung dengan erosi 3x3 berulang (numpy, tanpa
  scipy). Kandidat titik acak di dalam wilayah isi diurutkan dari ukuran terbesar ke terkecil, lalu tiap huruf
  ditempatkan hanya bila **seluruh tintanya** berada di wilayah isi dan tidak menyentuh tinta pengisi lain
  (jarak 1 px). Pengujian per piksel, bukan perkiraan lingkaran. Seluruh bentuk huruf juga diberi bayangan sangat
  redup (10% warna pengisi) supaya bentuknya tetap terbaca di sela pengisi. (3) Huruf besar acak: dari ketiga
  jenis huruf, dicoba sampai 40 kali untuk mendapat huruf yang minimal 8% luasnya cukup tebal bagi pengisi
  terkecil (jika tidak ada, dipakai yang tertebal). Huruf yang dipilih pemilik tidak disaring; huruf yang tidak ada
  di font ditolak dengan pesan jelas. (4) Zona aman memakai jangkauan huruf besar yang dihitung dari piksel
  bentuknya (bukan dari kotaknya); karena itu huruf lebar seperti 和 mengecil sedikit pada zona bulat.
  (5) Preset: enam bidang baru (`big_char`, `fill_size`, `fill_max`, `fill_attempts`, `fill_accent`,
  `outline_accent`) dengan nilai bawaan; versi preset tetap 1. Konsekuensi yang diterima: program lama yang
  membuka preset baru mengabaikan bidang itu. (6) GUI: pilihan "Isi huruf" dan kotak "Opsi isi huruf"; `check.py`
  kini juga merender glyphfill. Tidak ada perubahan dependensi, format data, atau profil release.
  Ukuran: sekitar 260 baris kode efektif (perkiraan 350): 156 di `glyphfill.py` dan sekitar 103 tambahan di
  `core.py`, `cli.py`, `gui.py`; tes baru 192 baris. Diukur di sandbox (pengaturan bawaan, seed 2): 1,7 sampai 2,4
  detik per gambar, 484 sampai 971 pengisi (huruf besar 愛, ほ, ア, dan acak, kedua mode). Diuji di sandbox Linux
  (Python 3.12.3, ruff 0.17.7, Pillow 13.0.0, Noto CJK): `check.py`; 19 tes glyphfill (operasi bentuk, huruf besar
  di tengah dan berukuran 0,80, pengisi tidak keluar dari bentuk, pengisi tidak saling menimpa, bentuk terbaca,
  seed sama hasil sama, aksen, zona aman bulat, validasi, preset lama dan roundtrip, CLI roundtrip); uji mutasi:
  menghapus pemeriksaan bentuk, menghapus pencatatan jangkauan, dan menghapus pemeriksaan tumpang tindih
  masing-masing ditangkap tes (mutasi terakhir awalnya lolos, lalu ditambah tes `paste`); hasil mata dan vortex
  **identik bit-demi-bit** dengan v0.3.0 pada 4 kasus (SHA-256 sebelum dan sesudah); GUI sungguhan di layar virtual
  (Xvfb): pilih Isi huruf, buat preview, simpan dan muat preset, galeri 6 variasi, batalkan, dan huruf yang tidak
  ada di font menampilkan dialog galat. BELUM diuji: workflow CI di GitHub (Python 3.10 dan 3.13), Python 3.10
  sungguhan, tampilan dan font sistem di komputer pemilik (Windows), kecepatan di komputer pemilik, dan
  `check.py` di Windows/macOS; itulah yang diverifikasi pemilik.

- 2026-12-17, CP6 (versi 0.5.0; cakupan CP tidak berubah): (1) Keputusan pemilik: susunan satu deret **dan**
  lajur sebagai pilihan; arah berputar **dan** tegak sebagai pilihan; tombol bandingkan A dan B berdampingan.
  (2) Backend B memakai `skeletonize(method="lee")`, karena metode bawaan scikit-image untuk 2D juga Zhang
  sehingga tidak bisa jadi pembanding. (3) Pada satu deret, bagian setipis kurang dari separuh tebal khas
  goresan dilewati (cabang kecil ke sudut huruf). (4) CI: matriks ditambah jalur tanpa dan dengan ekstra.
  (5) Angka perbandingan dan "belum diuji" ada di `APPLY.md`.

- 2026-12-18, verifikasi CP6: `check.py` semua `[OK]`, E1 sampai E9 sesuai, E10 keempat job CI hijau; commit `e751bbc`,
  tag `v0.5.0` sudah di remote (dicek lewat `git ls-remote`). Catatan: `git status` lokal menampilkan "upstream is
  gone" karena referensi `origin/main` di komputer pemilik basi; cukup `git fetch origin` dan `git branch -u origin/main`.
- 2026-12-18, CP7 (versi 0.6.0; cakupan CP tidak berubah): (1) Keputusan pemilik: latar transparan dengan **render dua
  kali** (latar hitam dan putih) dan alfa eksak, bukan membuang warna latar dengan ambang; ukuran disimpan **satu per
  simpan** (1024, 512, atau 400) **ditambah** tombol "Semua ukuran" (tiga berkas sekaligus). (2) Cara kerja: piksel =
  a*C + (1-a)*latar, jadi selisih render latar-putih dan latar-hitam = (1-a)*255; alfa = 1 - selisih/255 dan warna asli
  = piksel-latar-hitam / alfa (modul baru `agje/export.py`). Kedua render memakai seed dan pengaturan yang sama;
  hanya `theme.bg` yang berbeda. Zona aman (perkecilan) dan potong bulat dipasang **sesudah** alfa dihitung, karena
  perkecilan 8-bit yang terpotong di 0 dan 255 merusak selisih hitam-putih di tepi huruf; potong bulat mengalikan alfa
  dengan topeng bulat, jadi boleh bersama transparan. (3) Ukuran: `render()` tetap selalu 1024 (preview, galeri,
  garis panduan tidak berubah); ukuran lain didapat dengan memperkecil hasil 1024 (LANCZOS, tanpa render ulang;
  Pillow memperkecil RGBA secara alfa-terkali, dijaga tes). Ketiga ukuran dari "Semua ukuran" berasal dari satu
  render yang sama. (4) CLI: `--transparent`, `--size 1024|512|400`, `--all-sizes` (menulis `NAMA_1024.png`,
  `NAMA_512.png`, `NAMA_400.png`; `--out` sebagai nama dasar). GUI: kotak "Ekspor" (latar transparan, ukuran simpan),
  tombol "Semua ukuran..." (bertanya dulu bila berkas sudah ada), tombol "Salin perintah CLI" dipersingkat menjadi
  "Salin CLI" agar bar tombol muat di 1080 px. Ganti ukuran tidak memicu render ulang. (5) Preset: dua bidang baru
  (`transparent`, `export_size`) dengan nilai bawaan; versi preset tetap 1. Konsekuensi yang diterima: program lama yang
  membuka preset baru mengabaikan bidang itu. (6) Batas yang diketahui: (a) transparan sekitar 2 kali lebih lambat
  (diukur di sandbox, pengaturan bawaan, seed 2, termasuk waktu mulai Python: mata 7,9 menjadi 18,3 dtk; vortex 0,9
  menjadi 1,7; isi huruf 2,7 menjadi 5,0); (b) ditempel di latar aslinya, hasil transparan sama dengan render biasa
  dengan selisih paling banyak 2 tingkat warna (tanpa zona aman); dengan zona aman selisih sampai sekitar 20 tingkat
  pada piksel tepi huruf (rata-rata sekitar 0,3), karena render biasa memperkecil dengan LANCZOS 8-bit yang terpotong;
  (c) vortex pada tema berlatar terang: selisih sampai 8 tingkat, karena warna tinta dicampur menuju warna latar
  dengan kecerahan yang bisa lebih dari 1 lalu terpotong di 255 (di tema gelap bawaan paling banyak 2).
  Tidak ada perubahan dependensi atau profil build.
  Ukuran: sekitar 150 baris kode efektif (perkiraan 200): 32 di `export.py`, sisanya di `core.py`, `cli.py`, `gui.py`;
  tes baru 246 baris. Diuji di sandbox Linux (Python 3.12.3, ruff 0.17.7, Pillow 13.0.0, Noto CJK): `check.py`
  semua `[OK]` (termasuk uji ekspor transparan baru); 69 tes lulus (19 baru); hasil tanpa opsi baru **identik
  bit-demi-bit** dengan v0.5.0 pada 4 kasus (SHA-256 sebelum dan sesudah); uji mutasi 5 kerusakan sengaja (alfa selalu
  buram, topeng bulat dilepas, zona aman dilepas, validasi ukuran dilepas: semuanya ditangkap tes; satu lagi, resize
  RGBA tanpa alfa-terkali, ternyata setara karena Pillow melakukannya sendiri, sehingga kode berlebih itu dihapus);
  GUI sungguhan di layar virtual (Xvfb) pada 1080 x 700: tombol tidak terpotong, render transparan dan bulat,
  simpan satu ukuran, semua ukuran, konfirmasi timpa (tolak dan setuju), salin CLI, simpan dan muat preset, galeri 6
  variasi. BELUM diuji: workflow CI di GitHub, Python 3.10 sungguhan, GUI dan font sistem di komputer pemilik
  (Windows), tampilan PNG transparan di aplikasi lain (Paint, Photos, browser, platform foto profil), dan
  `check.py` di Windows/macOS; itulah yang diverifikasi pemilik.

- 2026-12-19, verifikasi CP7: `check.py` semua `[OK]`, F1 sampai F10 sesuai, CI hijau; commit `4201257`, tag `v0.6.0`.
  (Pemilik menulis "CP6" dalam laporannya; label F1-F10 dan commit teratas menunjukkan CP7, dan dicatat sebagai CP7.)
- 2026-12-19, perencanaan ulang (versi dokumen 1.4; tanpa perubahan kode): (1) Keputusan pemilik: proyek dibuat
  lebih kecil dan fokus. CP8 sampai CP10 lama (hanko dan ensō; tategaki dan nama katakana; galeri diperluas)
  **dibatalkan** dan tidak dipindah ke backlog. Nomor CP8 sampai CP10 dipakai ulang dengan isi baru (status
  "Diubah") karena belum dikerjakan dan tag v0.7.0 dan seterusnya belum terpakai (guideline bagian 3.2); CP11
  ditambahkan. (2) Yang dihapus: mode vortex, mode `glyphfill` mengikuti goresan, dan opsi latar transparan.
  Sisa proyek: mode `eye` dan `glyphfill` isi area. Karena CP1, CP2, CP6, dan CP7 sudah selesai dan tidak ditulis
  ulang, penghapusan dikerjakan sebagai CP baru (CP8 dan CP9), pangkas lebih dulu baru tambah, supaya kode ikon
  tidak harus berbagi jalur dengan vortex dan mode goresan. (3) Cakupan yang terukur di repo (v0.6.0):
  `skeleton.py` (95 baris), `strokefill.py` (81), dan `test_strokefill.py` (122) bisa dihapus utuh; sisanya
  di `core.py`, `cli.py`, `gui.py`; vortex tersebar di 12 berkas (`themes`, `core`, `cli`, `gui`, `check.py`,
  empat berkas tes, `nirmana.py`, README, panduan GitHub) ditambah 3 gambar contoh. Menghapus transparan
  mengembalikan render ke satu kali (catatan CP7: transparan sekitar 2 kali lebih lambat). (4) Fitur baru:
  `glyphfill` isi area untuk ikon, juga dipakai sebagai logo aplikasi. Keputusan pemilik: sumber bentuk adalah
  bentuk bawaan atau sumber lain, **bukan** gambar milik pengguna (PNG atau SVG tidak dipakai); tujuannya
  membuat ikon dari sebuah bentuk yang diisi karakter yang tersedia. Daftar bentuk dan sumber lainnya
  diputuskan di awal CP10. (5) Dikonfirmasi pemilik di chat yang sama: potong bulat (CP2) tetap ada dan tidak
  termasuk "latar transparan". Dengan latar transparan dihapus, logo aplikasi selalu berlatar warna tema (sudut luar potong bulat tetap
  transparan). (6) Preset lama: preset pemilik hanya dipakai untuk menguji perilaku, jadi keputusannya
  diserahkan ke asisten. Keputusan: versi preset tetap 1 dan preset lama tetap terbaca (aturan proyek 3).
  Preset berdesain `vortex` atau `glyphfill` mode mengikuti goresan **ditolak** dengan pesan jelas (isinya tidak
  bisa dirender lagi; mengubahnya diam-diam jadi bentuk lain menyesatkan). Bidang yang tidak lagi dikenal
  (`transparent`, serta pilihan backend, susunan, dan arah mode goresan) **diabaikan** dengan satu baris
  peringatan, sama seperti program lama mengabaikan bidang baru (konsekuensi yang sudah diterima di CP4 dan
  seterusnya). Tidak ada migrasi. Tes memakai fixture preset lama untuk tiap kasus.
  Tidak ada perubahan dependensi, format preset, atau kode pada versi dokumen ini.
  BELUM diuji: tidak ada yang perlu diuji (hanya dokumen).

- 2026-12-19, CP8 (versi 0.7.0; cakupan CP tidak berubah): (1) Dihapus: mode `glyphfill` mengikuti goresan
  (`skeleton.py`, `strokefill.py`, `test_strokefill.py`, opsi `--fill-mode`, `--stroke-layout`, `--stroke-orient`,
  `--skeleton`), `scikit-image` dan `requirements-extra.txt`, tombol Bandingkan A dan B, tab Goresan, latar
  transparan (`alpha_from_pair`, render dua kali, `--transparent`), `compare_backends`, serta parameter `stats` dan
  `angle` yang tidak lagi dipakai. `render()` kini satu kali jalan: gambar, zona aman, lalu potong bulat. (2) Preset
  (keputusan bagian ini, 2026-12-19): versi tetap 1. Fixture dibuat oleh kode v0.6.0 sendiri (`tests/fixtures/`).
  Preset mode goresan ditolak dengan `ValueError` (CLI: `Gagal memuat preset`, GUI: dialog galat). Bidang yang dihapus
  dan bernilai **bukan bawaan lamanya** diabaikan dengan satu baris peringatan (CLI: stderr; GUI: dialog). Bidang
  bernilai bawaan lama tidak diperingatkan, karena preset buatan v0.6.0 selalu memuat semuanya dan peringatan
  tiap kali akan menyesatkan; ini penyempitan kecil dari tulisan CP8 sebelumnya ("diabaikan dengan peringatan"),
  hasilnya sama karena nilai bawaan tidak mengubah apa pun. (3) CI: matriks `extra` dihapus, tinggal dua job (3.10 dan
  3.13). (4) `check.py`: uji ekspor kini glyphfill `--circle --size 512` (RGBA 512 dengan sudut tembus), bukan vortex
  transparan. Tes: `test_export.py` ditulis ulang tanpa transparan dan memakai glyphfill kecil, bukan vortex, supaya
  tidak ikut dihapus di CP9. Vortex sengaja tidak disentuh (CP9).
  Tidak ada perubahan dependensi runtime, format preset, atau profil build; dependensi opsional kini nol.
  Ukuran: di `agje/` 315 baris dihapus dan 72 ditambah (netto 243 baris; perkiraan awal "lebih dari 300 baris
  dihapus" terpenuhi: 315). Rinciannya: `skeleton.py` 95 dan `strokefill.py` 81 dihapus utuh, sisanya pangkasan di
  `core.py` (70), `gui.py` (84), `glyphfill.py` (36), `cli.py` (27), `export.py` (21); tambahannya terutama penanganan
  preset lama. Tes: 122 baris dihapus (`test_strokefill.py`) dan `test_export.py` ditulis ulang.
  Diuji di sandbox Linux (Python 3.12.3, ruff 0.17.7, Pillow 13.0.0, Noto CJK):
  `check.py` semua `[OK]`; 60 tes lulus; hasil mata dan isi area **identik bit-demi-bit** dengan v0.6.0 pada 6 kasus
  render (mata biasa, persegi, bulat + latar karakter; glyphfill acak, depth + aksen + bulat, huruf besar acak) dan
  satu berkas PNG 400 px (SHA-256 sebelum dan sesudah); GUI sungguhan di layar virtual (Xvfb): hanya tiga tab, render
  glyphfill, simpan semua ukuran, simpan dan muat preset, preset v0.6.0 berisi transparan (peringatan) dan berisi
  mode goresan (ditolak). BELUM diuji: workflow CI di GitHub (dua job), Python 3.10 sungguhan, GUI dan font sistem di
  komputer pemilik (Windows), dan `check.py` di Windows/macOS; itulah yang diverifikasi pemilik.

- 2026-12-19, verifikasi CP8: `check.py` semua `[OK]`, G1 sampai G8 sesuai, CI hijau; commit `b35d616`, tag `v0.7.0`.

- 2026-12-19, CP9 (versi 0.8.0; cakupan CP tidak berubah selain dua keputusan di bawah): (1) Dihapus: desain `vortex`
  (`render_vortex`, opsi `arms`, `twist`, `gap`, `outer_radius`, `upright`, `core_char`; perintah `vortex` dan
  `--arms`, `--twist`, `--gap`, `--outer-radius`, `--upright`, `--core-char`, `--arm-color` di CLI; radio Vortex,
  kotak opsi, dan palet warna lengan di GUI) dan `GLYPH_REACH` yang hanya dipakai vortex. Keputusan pemilik
  (2026-12-19): slot warna tema khusus vortex (`arms`, `core_glow`, `core_char`) **ikut dihapus** agar tidak ada
  kode mati; tiga gambar contoh vortex di README **diganti tiga contoh `glyphfill`** (`examples/glyphfill-*.png`,
  dibuat di sandbox dengan Noto CJK). `docs/gui.png` (tangkapan CP2 yang masih menampilkan slot vortex) dibuat ulang
  dari GUI sungguhan di layar virtual. (2) Preset (versi tetap 1, tanpa migrasi): preset `mode: vortex` ditolak
  dengan `ValueError` (CLI: `Gagal memuat preset`, GUI: dialog galat). Bidang vortex di preset mata atau isi huruf
  (`arms` dan kawan-kawannya, serta `arms`, `core_glow`, `core_char` di dalam tema) diabaikan **tanpa** peringatan,
  berbeda dari CP8: bidang itu hanya memengaruhi vortex, jadi hilangnya tidak mengubah hasil apa pun dan peringatan
  akan menyesatkan. Fixture dibuat oleh kode v0.7.0 sendiri: `tests/fixtures/preset-v0.7.0-vortex.json` dan
  `preset-v0.7.0-eye.json`. (3) Dua panggilan acak pada `random_theme` yang dulu dipakai warna lengan ketiga
  dibuang bersama `third`; keduanya ada di akhir urutan, jadi tema acak tidak berubah (dibuktikan di bawah).
  (4) `check.py`: uji render memakai `eye` dan `glyphfill` (bukan vortex dan glyphfill). `docs/GITHUB_GUIDE.md`:
  contoh nama branch, pesan commit, dan pesan tag dinetralkan; baris `git rm` contoh diganti penanda umum.
  Riwayat (CHANGELOG, ROADMAP bagian 10) sengaja tetap menyebut vortex. Kata `vortex` kini hanya tersisa di
  penolakan preset (`core.py`), fixture dan tesnya, CHANGELOG, dan ROADMAP.
  Tidak ada perubahan dependensi, format preset (versi 1), atau profil build.
  Ukuran: di `agje/` 232 baris dihapus dan 25 ditambah (netto 207; perkiraan awal "sekitar 200" terpenuhi); tes 25
  dihapus dan 29 ditambah. Rincian `agje/`: `cli.py` -39, `core.py` -69, `gui.py` -72, `themes.py` -27 (netto).
  Diuji di sandbox Linux (Python 3.12.3, ruff 0.17.7, Pillow 13.0.0, Noto CJK): `ruff format` dan `ruff check`
  bersih; 61 tes lulus; hasil render **identik bit-demi-bit** dengan v0.7.0 pada 44 kasus (SHA-256 piksel): mata dan
  isi huruf pada semua 15 tema preset, 6 tema acak (termasuk tema terang), satu tema yang disesuaikan
  (hue, saturasi, kecerahan) dengan potong bulat, zona aman, karakter latar, aksen, dan ukuran pengisi `depth`;
  perintah contoh di README dijalankan; GUI sungguhan di layar virtual (Xvfb): tiga tab, tab Warna tanpa slot
  vortex, preview mata dan galeri variasi warna. BELUM diuji: workflow CI di GitHub (dua job), Python 3.10 sungguhan,
  GUI dan font sistem di komputer pemilik (Windows), tampilan README di GitHub, dan `check.py` di Windows/macOS;
  itulah yang diverifikasi pemilik. Perhatikan: kesamaan bit-demi-bit hanya dibuktikan di sandbox dengan font Noto;
  di Windows, bandingkan secara visual.

- 2026-12-20, verifikasi CP9: `check.py` semua `[OK]`, H1 sampai H8 sesuai, CI hijau, README menampilkan tiga contoh
  isi huruf; commit `8f4f428`, tag `v0.8.0`, sudah di-push. Pelacak CP9 diperbarui ke Selesai di paket CP10 (satu
  perubahan dokumen yang ikut paket, bukan commit `Dokumen:` terpisah). Tidak ada temuan.
- 2026-12-20, CP10 dan CP11 digabung (versi 0.9.0; perubahan cakupan: CP11 tidak punya versi dan tag sendiri):
  (1) Gabungan atas permintaan pemilik; ukuran gabungan di bawah batas 600 baris (guideline bagian 3.3), jadi tidak
  dipecah. (2) Daftar bentuk dikunci bersama pemilik: banyak bentuk karena tujuannya ikon aplikasi. Dipilih 10 bentuk
  bawaan yang digambar lewat kode, semuanya berbadan tebal supaya muat huruf pengisi: `heart`, `star`, `shield`,
  `padlock` (dengan lubang kunci), `sakura`, `crescent`, `house`, `drop`, `cloud`, `bolt`. Bentuk tipis (kunci, tangkai)
  sengaja tidak dimasukkan karena tidak bisa diisi. (3) Bentuk kustom, keputusan pemilik dari tiga opsi: (A) karakter
  simbol dari font lewat `big_char` yang sudah ada, tanpa kode baru; (B) poligon dan lubang dari berkas JSON
  (`--shape-file`, tombol **Muat JSON...**), skala bebas, dengan pemeriksaan (minimal 3 titik, angka hingga, total titik
  paling banyak 5000); (C) siluet dari gambar pengguna **ditolak**, sesuai batasan ROADMAP 2026-12-19 bahwa sumber bentuk
  tidak berasal dari gambar milik pengguna, dan dicatat di backlog. (4) Bentuk diskalakan dan dipusatkan dari kotak
  **tinta yang tersisa** setelah lubang dikurangi, bukan dari kotak poligon; ditemukan lewat tes: bulan sabit sempat
  bergeser 39,5 px dari tengah karena kotaknya ikut menghitung bagian yang dipotong. (5) Bentuk menggantikan huruf besar
  (`big_char` diabaikan, dan `to_cli` tidak menulisnya); isi area, zona aman, dan urutan seed memakai jalur yang sama,
  jadi tanpa bentuk hasilnya tidak berubah. (6) Set logo: PNG 16, 24, 32, 48, 64, 128, 256, 512, 1024 dan satu `.ico`
  berisi ukuran sampai 256 px (batas format `.ico`). Tiap ukuran diperkecil langsung dari render 1024 (LANCZOS); bingkai
  `.ico` diberikan sebagai gambar jadi sehingga Pillow tidak mengecilkan ulang (tes: bingkai 16, 32, 256 sama persis
  dengan PNG-nya). Ukuran kecil diukur: selisih rata-rata terang antara dalam siluet dan latar 81 sampai 88 tingkat
  abu-abu (skala 0 sampai 255; latar sekitar 7, dalam siluet sekitar 89 sampai 96) pada 16, 32, dan 64 px untuk ke-10
  bentuk (tema bawaan, 20000 percobaan), jadi bayangan siluet (`UNDERLAY`) **tidak diubah**. Tes memakai ambang 50
  dengan 6000 percobaan. (7) Preset: dua bidang baru (`shape`, `shape_file`) dengan nilai bawaan, versi preset tetap 1.
  Tidak ada perubahan dependensi atau profil build. Berkas contoh baru: tiga gambar `examples/icon-*.png` (512 px).
  Ukuran: sekitar 324 baris efektif di `agje/` (shapes 185, gui 66, export 30, cli 29, glyphfill 11, core 2);
  perkiraan gabungan 400, lebih kecil dan tidak ditambah-tambah. Tes 24 ditambah (61 menjadi 85). Waktu `check.py`
  sekitar 2 menit di sandbox karena tes render bentuk.
  Diuji di sandbox Linux (Python 3.12.3, Pillow 13.0.0, Noto CJK): `ruff format` dan `ruff check` bersih; 85 tes lulus;
  `check.py` semua `[OK]` termasuk uji baru (hati lewat CLI menghasilkan 9 PNG dan `.ico`); hasil **identik bit-demi-bit**
  dengan v0.8.0 pada 6 kasus tanpa bentuk (mata, potong bulat, zona aman, isi huruf acak dan `depth`, aksen, ukuran 512;
  jumlah kasus jauh lebih sedikit daripada 44 kasus CP9); GUI sungguhan di Xvfb hanya sampai uji asap tingkat kode
  (pilih bentuk, `collect`, `to_cli`, `apply_options`, tombol dan kotak terbentuk); render 10 bentuk dilihat langsung.
  BELUM diuji: workflow CI di GitHub (Python 3.10 sungguhan), GUI dan font sistem di Windows, dialog **Muat JSON...** dan
  **Set logo (.ico)...** (dialog berkas asli tidak diklik), `.ico` di Windows (Explorer, pintasan, ikon aplikasi),
  keterbacaan 16 dan 32 px oleh mata (hanya diukur lewat angka kontras), tema terang (kontras hanya diukur pada tema
  bawaan yang gelap), dan font selain Noto. Itulah yang diverifikasi pemilik.
- 2026-12-21, verifikasi CP10 dan CP11: `check.py` semua `[OK]`, I1 sampai I9 sesuai, CI hijau; commit `edc6add`, tag
  `v0.9.0`.
- 2026-12-21, perencanaan (versi dokumen 1.8; tanpa perubahan kode): (1) Permintaan pemilik dipetakan ke CP12 sampai
  CP14. Bahasa didahulukan agar kode baru langsung berbahasa Inggris; ekspor sebelum tata letak karena mengurangi
  tombol. (2) Keputusan pemilik: tiap mode punya **daftar tema sendiri**; kualitas ukuran kecil diperbaiki **hanya
  dengan penajaman** (desain tidak berubah, huruf tidak diperbesar); tab `Desain` memakai **bagian lipat dan gulir**.
  (3) Usulan asisten, dipastikan di awal CP terkait: isi daftar tema isi huruf (titik awal: diturunkan dari 15 tema
  yang ada, hanya latar, pengisi, aksen); pilihan karakter (hiragana, katakana, kanji) tetap dipakai bersama; preset
  tetap menyimpan mode aktif saja (versi 1). (4) Temuan: pada 1080 x 700 ruang panel kiri sekitar 684 px, sedangkan
  tab `Desain` mode isi huruf butuh 744 px (diukur di Xvfb), sehingga baris tombol preset tergencet. (5) Percobaan
  ukuran 256 dan 128 px (ruang linear + unsharp mask radius 0,6, 80%, sebagai titik awal CP13): perbaikannya sedikit.
  Huruf pengisi di bawah beberapa piksel tidak bisa tetap terbaca tanpa mengubah desain; batas ini diterima.
  (6) Perkiraan kasar, dikunci di awal tiap CP: CP12 perubahan mekanis (beberapa ratus baris), CP13 sekitar 250,
  CP14 sekitar 400 (dipecah bila melebihi 600).
  (7) Tambahan pemilik di chat yang sama: galeri variasi **dihapus**. Dimasukkan ke CP12 supaya kode yang dibuang
  tidak ikut diterjemahkan; ini juga melonggarkan ruang panel kanan untuk CP14.

- 2026-12-22, CP12 (versi 0.10.0; cakupan CP tidak berubah): (1) Keputusan pemilik (opsi A): tombol muat/simpan preset
  dipindah ke panel kanan, di bawah preview, bersama "Copy CLI" (agar tidak terpotong). (2) Tab `Desain` dirapatkan agar muat di 1080 x 700: jarak vertikal
  diperkecil, keterangan garis panduan dan "0 = otomatis" digabung ke label, keterangan bentuk ikon dihapus. Diukur
  di Xvfb: mode isi huruf butuh 681 dari 700 px. (3) Galeri variasi dihapus; teks dan komentar diterjemahkan.
  Tidak ada perubahan dependensi, format preset, atau kode render selain teks.
  Diuji di sandbox Linux: `check.py` semua `[OK]`; 12 render identik bit-demi-bit dengan v0.9.0.
  BELUM diuji: tampilan GUI di Windows, dialog berkas, dan CI di GitHub.
- 2026-12-23, verifikasi CP12: `check.py` semua `[OK]`, J1 sampai J6 sesuai, CI hijau; commit `95af5b5`, tag `v0.10.0`.

- 2026-12-23, CP13 (versi 0.11.0; cakupan tidak berubah, metode pengecilan diperjelas): (1) Temuan sebelum
  implementasi: mencampur piksel di ruang linear membuat tema gelap lebih kontras tetapi tema terang (Washi) lebih
  pudar daripada LANCZOS biasa. Keputusan pemilik: **otomatis menurut latar** (dibaca dari cincin piksel terluar);
  latar gelap dicampur di ruang linear, latar terang apa adanya; keduanya ditajamkan (unsharp 0,8, radius 0,6).
  Kekuatan 1,5 ditolak karena butiran huruf tampak kasar. (2) Keputusan pemilik: `--logo-set` dihapus,
  `--all-sizes` menulis semua ukuran dan `.ico`; di GUI satu tombol **All sizes + .ico**. (3) Preset versi tetap 1;
  konsekuensi yang diterima: preset berukuran baru ditolak oleh 0.10.0 ke bawah. (4) Warna dan alfa diperkecil
  terkali-alfa agar tepi potong bulat tidak berpinggiran (tes dengan warna tersembunyi hitam dan putih).
  Tidak ada perubahan dependensi atau kode render; PNG 1024 identik dengan 0.10.0 (4 kasus di sandbox).
- 2026-12-23, verifikasi CP13: `check.py` semua `[OK]`, K1 sampai K9 sesuai, CI hijau; commit `010f43f`, tag `v0.11.0`.

- 2026-12-23, CP14 (versi 0.12.0): (1) Perubahan dari rencana, keputusan pemilik: pengaturan tidak diingat per
  desain; **ganti desain mengembalikan semua pengaturan ke bawaan** (termasuk font, warna, karakter, seed, ekspor,
  zona aman) dan mengosongkan preview; setelah program ditutup juga bawaan. Mengklik desain yang sedang aktif tidak
  mereset. Muat preset menerapkan seluruh isinya. Bagian yang terlipat atau terbuka tidak ikut direset. Folder font
  tambahan tetap diingat. (2) Temuan: isi huruf hanya memakai latar, pengisi, aksen, sehingga Teal, Amber, Green,
  Violet, Red menghasilkan gambar identik dengan Hinomaru. Keputusan pemilik: daftar isi huruf = 10 tema unik + tema
  baru berpengisi warna (Sora, Kohaku, Wakaba, Fujiiro, Beni, Ai). Nama lama tetap diterima CLI dan preset.
  (3) Bagian `Font & characters` dan `Color` awalnya terlipat; opsi desain dan `Output & safe zone` terbuka. Roda
  mouse di atas combobox atau spinbox menggulir panel, tidak mengubah nilai. (4) Panel kiri dilebarkan ke 430 px
  agar slider warna tidak terpotong; kontrol warna Glyph fill hanya tiga. (5) Ikut diperbaiki: preview desain lama
  tidak lagi bisa tersimpan dengan nama desain baru.
  Tidak ada perubahan dependensi, format preset, atau kode render.
- 2026-12-23, verifikasi CP14: `check.py` semua `[OK]`, L1 sampai L9 sesuai, CI hijau; commit `29578cb`, tag `v0.12.0`.

- 2026-12-23, perencanaan (versi dokumen 1.11; tanpa perubahan kode): (1) Hasil ukur di sandbox, tema bawaan:
  rata-rata kecerahan linear eye 1024 px 0,021, ekspor 400 px 0,027, sedangkan 1024 px yang diperkecil ke 400 dengan
  LANCZOS biasa 0,015. Keputusan pemilik: PNG 1024 **tidak** diterangkan. (2) Percobaan susunan huruf rapat untuk
  eye (bidang terisi 12,5% menjadi 17,7%) **ditolak** pemilik karena terlalu padat saat diperbesar. (3) Keputusan
  pemilik: pindah ke aplikasi native C# + WPF (.NET 10); versi Tkinter disimpan di cabang `tkinter` (dari tag
  `v0.12.0`). Fase ini dicatat di `docs/ROADMAP-V2.md`. (4) `docs/GUIDELINES.md` 1.2: alur rilis (bagian 6.6).

## 11. Glosarium singkat

- **CP (checkpoint):** satu tahap pekerjaan dengan paket, commit, dan kriteria "selesai bila" sendiri.
- **Nirmana:** karya rupa dua dimensi yang disusun dari unsur dasar (titik, garis, bidang) dengan prinsip komposisi.
- **Joyo, jinmeiyo, kokuji:** kanji untuk penggunaan umum (daftar resmi), kanji khusus untuk nama, dan kanji ciptaan Jepang.
- **CI:** pemeriksaan otomatis di server (GitHub Actions) setiap kali ada push atau pull request.
- **Alfa (kanal alfa):** satu angka per piksel (0 sampai 255) yang menyatakan seberapa buram piksel itu; 0 berarti tembus penuh.
- **Penipisan (skeletonize):** proses menyusutkan bentuk huruf yang tebal menjadi garis tengah selebar satu piksel, sehingga arah goresan dapat diikuti.
- **Lint dan format:** pemeriksaan gaya dan kesalahan umum kode, dan perapian tampilan kode secara otomatis.
