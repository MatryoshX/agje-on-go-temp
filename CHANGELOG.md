# Catatan perubahan

Format: satu entri per versi, terbaru di atas. Rincian keputusan ada di `docs/ROADMAP.md`
(bagian "Catatan perubahan"). Versi program ada di `native/Directory.Build.props`
(versi Python berhenti di 0.12.0).

## 0.14.0 (2026-12-25)

- CP16: aplikasi native memindai font Jepang dan menampilkan cakupan kanji, dengan kolom cari dan Rescan. Sumber folder dan aturan saring sama dengan versi Python; tanpa dependensi baru dan belum ada cache.

## 0.13.0 (2026-12-24)

- CP15: kerangka aplikasi native (C#, WPF, .NET 10): pustaka inti, jendela awal, tes, CI Windows.
- `docs/GUIDELINES.md` menjadi penunjuk ke repo guideline.

## 0.12.0 (2026-12-23)

- CP14: tab `Font & Characters` dan `Color` dilebur ke satu panel berbagian lipat yang bisa digulir.
- Ganti desain (Eye atau Glyph fill) mengembalikan semua pengaturan ke bawaan dan mengosongkan preview.
- Tiap desain punya daftar tema sendiri. Baru untuk Glyph fill: Sora, Kohaku, Wakaba, Fujiiro, Beni, Ai.
- Hasil gambar untuk tema lama tidak berubah.

## 0.11.0 (2026-12-23)

- CP13: satu daftar ukuran simpan (16, 24, 32, 48, 64, 128, 256, 400, 512, 1024). Tombol **All sizes** dan **Set logo** digabung menjadi **All sizes + .ico**. CLI: `--all-sizes` menulis semua ukuran dan `.ico`; `--logo-set` dihapus.
- Ukuran di bawah 1024 ditajamkan; pada latar gelap piksel juga dicampur di ruang warna linear. PNG 1024 tidak berubah.
- Preset yang menyimpan ukuran baru (mis. 128) ditolak oleh 0.10.0 ke bawah.

## 0.10.0 (2026-12-22)

- CP12: galeri variasi dihapus; komentar, teks GUI dan CLI berbahasa Inggris; label tombol tanpa `...`; tombol preset pindah ke bawah preview; tab Desain dirapatkan. Preset warna Sumi (monokrom), Washi (kertas), Emas, Senja menjadi Sumi (mono), Washi (paper), Gold, Dusk (nama lama tetap diterima). Hasil gambar tidak berubah.

## 0.9.0 (2026-12-20)

- Baru: **bentuk ikon** untuk `glyphfill` (CP10). `--shape heart|star|shield|padlock|sakura|crescent|house|drop|cloud|bolt` memakai bentuk yang digambar lewat kode sebagai cetakan, menggantikan huruf besar; isinya tetap huruf kecil di dalam bentuk (isi area). Di GUI: kotak **Cetakan** di opsi Isi huruf.
- Baru: **bentuk kustom** dari berkas JSON (`--shape-file`, tombol **Muat JSON...**): poligon dan lubang, skala bebas. Siluet dari gambar pengguna tidak didukung (keputusan ROADMAP).
- Baru: **set logo aplikasi** (CP11). `--logo-set` / tombol **Set logo (.ico)...** menulis PNG 16, 24, 32, 48, 64, 128, 256, 512, 1024 px dan satu `.ico` berisi ukuran sampai 256 px (batas format).
- Preset: dua bidang baru (`shape`, `shape_file`) dengan nilai bawaan; preset lama tetap terbaca. Hasil tanpa bentuk identik dengan 0.8.0.

## 0.8.0 (2026-12-19)

- Dihapus: desain `vortex` (perintah `vortex` dan opsi `--arms`, `--twist`, `--gap`, `--outer-radius`, `--upright`, `--core-char`, `--arm-color`; pilihan **Vortex**, kotak opsinya, dan palet warna lengan di GUI), serta slot warna tema khusus vortex (`arms`, `core_glow`, `core_char`). Sisa proyek: desain mata dan isi huruf (`glyphfill`).
- Hasil mata dan isi huruf identik bit-demi-bit dengan 0.7.0 (44 kasus render, termasuk semua tema dan tema acak).
- Preset lama tetap terbaca (versi preset tetap 1): preset berdesain vortex ditolak dengan pesan jelas; bidang vortex di preset mata atau isi huruf diabaikan tanpa peringatan karena tidak memengaruhi hasil.
- Contoh di README: tiga gambar vortex diganti tiga contoh isi huruf (`examples/glyphfill-*.png`).

## 0.7.0 (2026-12-19)

- Dihapus: mode `glyphfill` mengikuti goresan (`--fill-mode`, `--stroke-layout`, `--stroke-orient`, `--skeleton`), backend scikit-image (`requirements-extra.txt`), tombol "Bandingkan A dan B", tab **Goresan**, dan latar transparan (`--transparent`, kotak centang di GUI). `glyphfill` kini hanya mode isi area.
- Tetap ada: ukuran simpan 1024/512/400, **Semua ukuran**, dan potong bulat. Hasil mata dan isi area identik bit-demi-bit dengan 0.6.0 (tanpa transparan).
- Preset lama tetap terbaca (versi preset tetap 1): preset mode goresan ditolak dengan pesan jelas; `transparent` dan bidang goresan yang bernilai bukan bawaan diabaikan dengan peringatan.

## 0.6.0 (2026-12-18)

- Ekspor: ukuran PNG 1024, 512, atau 400 px (`--size`; di GUI kotak **Ekspor**) dan tombol **Semua ukuran...** / `--all-sizes` yang menulis `NAMA_1024.png`, `NAMA_512.png`, `NAMA_400.png` dari satu render.
- Latar transparan tanpa potong bulat (`--transparent`; di GUI kotak **Ekspor**): gambar dirender dua kali (latar hitam dan putih) dan alfa dihitung eksak dari selisihnya, jadi tepi huruf tetap mulus. Sekitar dua kali lebih lama; boleh dipadukan dengan `--circle` dan zona aman.
- Preset: dua bidang baru (`transparent`, `export_size`) dengan nilai bawaan; preset lama tetap terbaca. Hasil tanpa opsi baru identik dengan 0.5.0.

## 0.5.0 (2026-12-17)

- `glyphfill` mendapat mode mengikuti goresan (`--fill-mode stroke`): satu deret atau beberapa lajur (`--stroke-layout`), huruf berputar atau tegak (`--stroke-orient`).
- Garis tengah dicari dengan backend A (algoritma Zhang-Suen sendiri) atau B (`scikit-image`, metode Lee; opsional lewat `requirements-extra.txt`).
- GUI: tombol "Bandingkan A dan B" menampilkan kedua hasil berdampingan beserta waktu dan jumlah karakter.
- Preset: empat bidang baru dengan nilai bawaan; preset lama tetap terbaca. Mode isi area tidak berubah.

## 0.4.0 (2026-12-15)

- Bentuk baru `glyphfill` (`python nirmana.py glyphfill`; di GUI: pilihan "Isi huruf"): satu huruf besar (hiragana, katakana, atau kanji; dipilih lewat `--big-char` atau acak) menjadi cetakan, dan goresannya diisi huruf kecil tanpa saling menimpa dan tanpa keluar dari bentuk huruf.
- Dua cara menentukan ukuran pengisi sebagai pembanding: `--fill-size random` (acak antara `--min-size` dan `--fill-max`) dan `--fill-size depth` (besar di dalam goresan, mengecil di dekat tepi).
- Aksen opsional yang bisa dipilih terpisah: `--fill-accent PORSI` (sebagian pengisi berwarna aksen) dan `--outline-accent` (garis tepi huruf besar berwarna aksen). Kepadatan diatur `--fill-attempts`.
- Zona aman, potong bulat, tema warna, font, dan preset bekerja seperti di desain lain. Preset: enam bidang baru dengan nilai bawaan; preset lama tetap terbaca.
- Mata dan vortex tidak berubah.

## 0.3.0 (2026-12-14)

- Zona aman (`--safe-zone square|circle`, `--safe-margin PERSEN`; di GUI: kotak "Zona aman"): isi gambar diperkecil bila perlu agar tidak melewati zona, sehingga tidak ada huruf yang terpotong saat dipakai sebagai foto profil. Margin bawaan 8% (persegi) dan 6% (bulat); tanpa opsi ini hasil identik dengan 0.2.2.
- Vortex dan latar mata (`--bg-chars`) memakai batas bulat saat zona aman aktif: huruf yang menyentuh tepi kanvas dibuang, bukan dipotong.
- GUI: garis panduan di preview (biru = batas potong bulat, kuning = zona aman); garis tidak ikut tersimpan.
- Preset: bidang `safe_zone` dan `safe_margin` ditambahkan; preset lama tetap terbaca (zona aman mati).
- `docs/GUIDELINES.md` disamakan dengan salinan pemilik (matriks CI Python 3.10, bukan 3.9).

## 0.2.2 (2026-12-11)

- Perbaikan CI: Python 3.9 dihapus (tidak tersedia di runner Ubuntu 26.04 dan sudah melewati akhir dukungannya); matriks kini Python 3.10 dan 3.13.
- Versi minimum program naik ke Python 3.10 (`ruff` target `py310`, README, ROADMAP).
- `actions/checkout` dan `actions/setup-python` dinaikkan ke `v7` (menghilangkan peringatan Node.js 20).

## 0.2.1 (2026-12-11)

- Guideline proyek diterapkan: `docs/GUIDELINES.md`, `docs/ROADMAP.md`, `CHANGELOG.md`.
- `scripts/check.py`: satu perintah untuk format, lint, tes, versi, kebersihan git, dan uji render.
- CI di GitHub Actions (`.github/workflows/ci.yml`): menjalankan `scripts/check.py` di Python 3.9 dan 3.12.
- `ruff` (format dan lint) dikonfigurasi di `pyproject.toml`; versinya dikunci di `requirements-dev.txt`.
  Kode dirapikan: impor diurutkan, 3 impor/variabel tak terpakai dihapus, 9 berkas diformat ulang. Perilaku tidak berubah.
- `docs/DATA.md` (asal data kanji dan cara membuat ulang) dan `scripts/regenerate_kanji.py`.
- `.gitattributes` ditambahkan.

## 0.2.0 (tanggal diisi saat commit)

- Antarmuka grafis (`python gui.py`): preview, galeri 6 variasi, simpan PNG, simpan/muat preset.
- Pemilih font: semua font Jepang di sistem dipindai otomatis, dengan persentase cakupan kanji.
- Tab Warna: 15 preset, warna bisa diubah satu per satu, geser hue/saturasi/kecerahan, tema acak.
- Kode dipecah menjadi paket `agje/` (core, themes, fonts, charsets, cli, gui); CLI tetap `nirmana.py`.
- Kanji: joyo (2136) dan jinmeiyo (862); karakter yang tidak ada di font otomatis dilewati.
- Tes asap di `tests/`.

## 0.1.0 (2026-12-09)

- Skrip awal `nirmana.py`: mode `eye` (mata) dan `vortex` (pusaran), PNG 1024x1024.
- Hiragana dan katakana dasar (46), kanji kokuji; warna aksen merah `#BC002D`.
- Paket GitHub pertama: README, LICENSE, NOTICE, panduan GitHub, contoh gambar.
