# piagam

Ubah daftar peserta di CSV menjadi sertifikat PDF, lengkap dengan QR untuk memeriksa keasliannya. **Tanpa server, tanpa basis data, tanpa biaya.**

*Turn a CSV of attendees into PDF certificates with QR verification. No server needed.*

![Contoh sertifikat](docs/contoh.png)

- Desain bawaan bermotif kawung, atau pakai desainmu sendiri dari Canva dan sejenisnya
- Nama panjang otomatis dikecilkan atau dibagi dua baris
- Situs verifikasi statis yang bisa ditaruh di GitHub Pages
- Data peserta diolah di komputermu
- Menerima CSV dari Excel, termasuk yang memakai titik koma

## Mulai

Butuh Python 3.12 ke atas.

```bash
pip install git+https://github.com/ariahadid/generator-sertifikat

piagam baru acara-saya         # siapkan folder
# isi acara-saya/piagam.toml dan acara-saya/peserta.csv
piagam pratinjau acara-saya    # periksa satu contoh dengan nama terpanjang
piagam buat acara-saya         # buat semuanya
```

`peserta.csv` hanya wajib punya kolom `nama`. Kolom `email` dan `peran` opsional, dan kolom lain boleh ditambahkan.

```csv
nama,email,peran
Rani Puspita,rani@example.com,Pembicara
```

Hasilnya ada di `acara-saya/hasil`:

| Lokasi | Isi |
|---|---|
| `sertifikat/` | PDF untuk setiap peserta |
| `daftar.csv` | Nama, email, berkas, dan tautan, untuk mail merge |
| `verifikasi/` | Situs verifikasi yang siap diunggah |

## Verifikasi QR

1. Tentukan alamat situsnya, misalnya `https://komunitasmu.github.io/sertifikat`, lalu tulis di `url` pada bagian `[verifikasi]`.
2. Jalankan `piagam buat`.
3. Unggah **isi** folder `hasil/verifikasi` ke alamat itu.
4. Pindai satu QR untuk memastikannya sebelum sertifikat dibagikan.

Yang perlu dipahami:

- **Keaslian bergantung pada alamat situsnya.** Siapa pun bisa membuat QR ke situs lain, jadi umumkan alamat resmimu dan minta pemeriksa mencocokkannya.
- **Halaman verifikasi bisa dibuka siapa pun yang punya tautannya.** Isinya nama, peran, dan acara, tanpa email. Di repo GitHub publik, daftar kodenya juga terlihat. Beri tahu peserta sejak pendaftaran.
- **Cadangkan `rahasia.txt` dan jangan dibagikan.** Tanpa berkas itu, sertifikat yang dibuat ulang mendapat kode berbeda.
- **Mengubah nama acara, nama, peran, atau email mengganti kodenya.** Kode lama hilang dari situs setelah kamu mengunggah ulang dan menghapus berkas lamanya.

## Desain sendiri

Simpan desain sebagai PNG atau JPG ukuran A4 mendatar di folder acara, lalu:

```toml
[desain]
latar = "latar.png"

[[teks]]
isi = "{nama}"
x = 50          # persen dari kiri
y = 45          # persen dari atas
ukuran = 40
font = "nama"   # nama, biasa, tebal, atau berkas .ttf
rata = "tengah" # kiri, tengah, kanan

[[teks]]
isi = "{peran} dalam {acara}"
x = 50
y = 55

[qr]
x = 88
y = 80
ukuran_mm = 26
```

Isian yang tersedia: semua kolom CSV, ditambah `{acara}`, `{tanggal}`, `{tempat}`, `{penyelenggara}`, dan `{kode}`.

## Lisensi

Kode berlisensi MIT. Font Poppins dan Crimson Text berlisensi SIL OFL 1.1, teksnya ada di `src/piagam/font`.
