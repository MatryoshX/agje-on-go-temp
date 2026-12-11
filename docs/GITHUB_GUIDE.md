# Panduan GitHub: upload dan sinkronisasi

Ganti `USERNAME` dengan username GitHub-mu. Nama repo yang dipakai di sini:
`avatar-generator-japan`.

## 0. Persiapan (sekali saja)

1. Buat akun di https://github.com.
2. Pasang Git: https://git-scm.com/downloads (di Windows sudah termasuk
   Git Credential Manager untuk login).
3. Cek instalasi dan atur identitas:
   ```bash
   git --version
   git config --global user.name  "Nama Kamu"
   git config --global user.email "email-akun-github@contoh.com"
   git config --global init.defaultBranch main
   ```
4. Siapkan cara login ke GitHub (pilih salah satu):
   - **GitHub CLI (paling mudah):** pasang https://cli.github.com lalu jalankan
     `gh auth login`.
   - **HTTPS + Personal Access Token:** GitHub tidak menerima password akun
     untuk `git push`. Buat token di Settings > Developer settings >
     Personal access tokens, lalu pakai sebagai password saat diminta.
   - **SSH:** `ssh-keygen -t ed25519 -C "email"`, tambahkan isi
     `~/.ssh/id_ed25519.pub` di Settings > SSH and GPG keys, lalu pakai URL
     `git@github.com:USERNAME/avatar-generator-japan.git`.

## 1. Upload pertama kali

### 1a. Buat repo kosong di GitHub

New repository, nama `avatar-generator-japan`. **Jangan** centang "Add a
README", ".gitignore", atau "license", karena semuanya sudah ada di paket ini
dan akan menimbulkan konflik riwayat.

### 1b. Push dari komputer lokal

Ekstrak paket ZIP, lalu di terminal:

```bash
cd avatar-generator-japan

git init -b main
git add .
git status                      # cek isi yang akan di-commit
git commit -m "Initial commit: avatar generator nirmana (eye dan vortex)"

git remote add origin https://github.com/USERNAME/avatar-generator-japan.git
git push -u origin main
```

Cara singkat dengan GitHub CLI (membuat repo sekaligus push):

```bash
cd avatar-generator-japan
git init -b main
git add .
git commit -m "Initial commit"
gh repo create avatar-generator-japan --public --source=. --remote=origin --push
```

Sebelum push, ganti `<GANTI-DENGAN-NAMAMU>` di file `LICENSE` dan `USERNAME`
di `README.md`.

## 2. Sinkronisasi sehari-hari

Anggap satu folder lokal terhubung ke satu repo GitHub (`origin`).

### Dari lokal ke GitHub (kamu mengubah file)

```bash
git status                      # lihat apa yang berubah
git add nirmana.py README.md    # atau: git add .
git commit -m "Tambah variasi desain baru"
git push
```

### Dari GitHub ke lokal (ada perubahan di GitHub atau di perangkat lain)

```bash
git pull
```

Kebiasaan aman: jalankan `git pull` **sebelum** mulai bekerja dan sebelum
`git push`.

### Memeriksa apakah sudah sinkron

```bash
git fetch
git status                      # "up to date with 'origin/main'" artinya sama
git log --oneline origin/main..HEAD   # commit lokal yang belum di-push
git log --oneline HEAD..origin/main   # commit di GitHub yang belum di-pull
```

### Perangkat lain (laptop kedua, komputer baru)

```bash
git clone https://github.com/USERNAME/avatar-generator-japan.git
cd avatar-generator-japan
pip install -r requirements.txt
```

Setelah itu alurnya sama: `git pull` sebelum kerja, `git push` setelah commit.

### Bila `git push` ditolak ("rejected ... fetch first")

Ada perubahan di GitHub yang belum ada di lokal:

```bash
git pull --rebase
git push
```

### Bila terjadi konflik

Git menandai file bermasalah dengan `<<<<<<<`, `=======`, `>>>>>>>`.

1. Buka file itu, pilih isi yang benar, hapus tanda-tandanya.
2. `git add nama-file`
3. `git rebase --continue` (atau `git commit` jika memakai merge biasa)
4. `git push`

Batalkan proses kalau bingung: `git rebase --abort`.

## 2b. Memperbarui repo dengan versi baru dari ZIP

Untuk repo yang sudah ada di lokal (mis. `agje-on-go-temp`):

```bash
cd agje-on-go-temp
git pull                                   # pastikan lokal terbaru
git switch -c fitur-gui                    # kerjakan di branch (disarankan)

# salin isi ZIP ke folder ini dan timpa file yang sama, lalu hapus file lama
# yang sudah tidak dipakai:
git rm --ignore-unmatch examples/eye-japan.png examples/eye-teal-circle.png \
       examples/vortex.png examples/vortex-amber-circle.png

pip install -r requirements.txt
python -m unittest discover -s tests -v    # opsional: uji cepat
python gui.py                              # coba GUI

git add -A
git status                                 # periksa isinya
git commit -m "Tambah GUI, pemilih font Jepang, tab warna, preset"
git push -u origin fitur-gui
```

Lalu di GitHub buka **Compare & pull request**, **Merge**, dan di lokal:
`git switch main && git pull`. Kalau tidak memakai branch, ganti dua baris
branch dengan `git push` biasa.

## 3. Bila terlanjur membuat repo dengan README di GitHub

Dua pilihan:

- **Paling mudah:** hapus repo itu di GitHub (Settings > Danger Zone) lalu
  buat ulang kosong, atau
- Gabungkan riwayatnya:
  ```bash
  git pull origin main --allow-unrelated-histories
  # selesaikan konflik bila ada (biasanya README.md), lalu:
  git push -u origin main
  ```

## 4. Bekerja dengan branch (disarankan untuk variasi desain baru)

```bash
git switch -c fitur-vortex-baru     # buat dan pindah branch
# ... ubah kode, lalu:
git add .
git commit -m "Tambah mode baru"
git push -u origin fitur-vortex-baru
```

Di GitHub buka **Compare & pull request**, lalu **Merge**. Setelah itu di lokal:

```bash
git switch main
git pull
git branch -d fitur-vortex-baru
```

## 5. Tips

- Hasil generate ada di `output/` dan sengaja tidak di-commit. Untuk memamerkan
  hasil bagus, salin ke `examples/` lalu `git add examples/...`.
- Commit kecil dengan pesan jelas lebih mudah ditelusuri daripada satu commit besar.
- Kalau memakai GitHub Desktop (https://desktop.github.com): *File > Add local
  repository* (atau *Clone repository*), lalu tombol **Commit**, **Push origin**,
  dan **Fetch/Pull origin** setara dengan perintah di atas.
- Jangan pernah commit token, password, atau file `.env`.
