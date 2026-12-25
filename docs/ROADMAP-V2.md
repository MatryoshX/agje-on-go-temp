# Avatar Generator: Japan Edition - Roadmap V2 (native)

Versi dokumen 2.0 | 2026-12-23

Fase lanjutan setelah CP14. Aturan di `ROADMAP.md` dan `GUIDELINES.md` tetap berlaku kecuali disebut diganti.

## 1. Tujuan

Aplikasi Windows native dengan C# + WPF (.NET 10), menggantikan versi Python/Tkinter setelah setara.

## 2. Keputusan

| Hal | Keputusan |
|---|---|
| Bahasa dan UI | C#, WPF, .NET 10 (pemilik, 2026-12-23) |
| Cadangan | cabang `tkinter` dari tag `v0.12.0` |
| Letak kode (usulan) | folder `native/` di `main`; kode Python tetap ada sampai CP21 |
| OS | Windows saja (mengganti keputusan lintas OS) |
| Hasil gambar | gaya sama dengan v0.12.0, **tidak identik per piksel**; seed lama menghasilkan susunan lain |
| Tidak diubah | kecerahan PNG 1024; susunan huruf (tidak dirapatkan) |
| Logo | sementara ikon polos, bukan hasil tool ini |
| CLI | tidak dibawa (termasuk fitur GUI yang menyusun perintah CLI); tetap ada di cabang `tkinter`. Mesin gambar dipisah dari tampilan, jadi bisa ditambahkan lagi |

## 3. Daftar CP (usulan; ukuran dikunci di awal tiap CP)

| CP | Versi | Isi | Selesai bila |
|---|---|---|---|
| CP15 | 0.13.0 | Kerangka: solusi, pustaka inti, aplikasi WPF dengan ikon sementara, tema dan daftar karakter, pengacak ber-seed, tes, CI Windows | Jendela terbuka di komputer pemilik tanpa terminal; tes dan CI hijau |
| CP16 | 0.14.0 | Pemindaian font Jepang dan cakupan; pemilihan pustaka gambar | Daftar font sama dengan versi Python di komputer pemilik |
| CP17 | 0.15.0 | Mesin desain eye | Seed sama menghasilkan gambar sama; pemilik membandingkan gaya dengan v0.12.0 |
| CP18 | 0.16.0 | Glyph fill dan bentuk ikon | Seperti CP17; pengisi tidak keluar bentuk (tes) |
| CP19 | 0.17.0 | Ekspor semua ukuran, .ico, penajaman; preset dengan validasi nilai | Preview memakai fungsi ekspor yang sama; preset ekstrem ditolak |
| CP20 | 0.18.0 | Antarmuka lengkap dengan lima tab | Semua setelan v0.12.0 terjangkau; tajam di layar berskala |
| CP21 | 1.0.0 | Rilis (guideline bagian 6.6), audit dependensi, argumen uji mandiri untuk uji asap, kode Python dihapus dari `main` | Draf rilis dari tag; uji mandiri lulus di CI; `.exe` jalan tanpa memasang .NET |

## 4. Diputuskan di awal CP terkait

- Preset lama: usulan, setelannya tetap dibaca walaupun susunan gambar berbeda (CP19).
- Pustaka gambar (kandidat SkiaSharp atau bawaan WPF); dependensi butuh alasan tertulis (CP16).

## 5. Batas pengujian

WPF tidak bisa dijalankan di sandbox Linux asisten. Tampilan diverifikasi pemilik. NuGet (`api.nuget.org`)
saat ini tidak terjangkau dari sandbox, sehingga paket luar tidak bisa dipulihkan di sana.

## 6. Pelacak status

| CP | Status | Tag git | Tanggal |
|---|---|---|---|
| CP15 | Selesai (diverifikasi pemilik di Windows) | v0.13.0 | 2026-12-24 |
| CP16 | Menunggu verifikasi pemilik | - | - |

## 7. Catatan perubahan

- 2026-12-24, CP15: tes memakai runner sendiri tanpa dependensi NuGet; jendela awal menampilkan versi, tema,
  dan jumlah karakter; guideline dipindah ke repo terpisah; letak kode di `native/`; versi program kini di
  `native/Directory.Build.props`.
- 2026-12-25, verifikasi CP15: `check.py` semua [OK], M1-M6 sesuai, CI hijau; commit `550732d`.
- 2026-12-25, CP16: pembaca tabel `name` dan `cmap` ditulis sendiri (tanpa dependensi), meniru fontTools supaya
  daftar sama; diuji sama pada 270 face di sandbox Linux. Cache belum dibuat. Daftar tema di jendela awal CP15
  diganti daftar font sampai antarmuka lengkap (CP20). Pustaka gambar belum diputuskan (paling lambat awal CP17).
