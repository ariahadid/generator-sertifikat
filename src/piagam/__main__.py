"""Perintah terminal: piagam baru, piagam pratinjau, piagam buat."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import PiagamError, __version__, buat_semua, pratinjau
from .kode import rahasia_baru

_TOML = """[acara]
nama = "Belajar Python Bersama"
tanggal = "20 Januari 2027"
tempat = "Bandung"
penyelenggara = "Komunitas Contoh"

[desain]
judul = "Sertifikat"
warna = "#1F4E46"
# logo = "logo.png"

[verifikasi]
# Alamat tempat folder hasil/verifikasi akan kamu taruh. Kosongkan bila tanpa QR.
url = ""

[[penanda_tangan]]
nama = "Nama Ketua"
jabatan = "Ketua Panitia"
# gambar = "tanda-tangan.png"

# Punya desain sendiri, misalnya dari Canva? Simpan sebagai PNG ukuran A4 mendatar,
# tulis latar = "latar.png" di bagian [desain], lalu atur posisi teksnya:
#
# [[teks]]
# isi = "{nama}"
# x = 50          # persen dari kiri
# y = 45          # persen dari atas
# ukuran = 40
# font = "nama"   # nama, biasa, tebal, atau berkas .ttf
# baris = 2       # nama panjang boleh sampai 2 baris, tumbuh ke atas
#
# [qr]
# x = 88
# y = 80
"""
_CSV = "nama,email,peran\nContoh Peserta,peserta@example.com,Peserta\n"
_CSV += "Contoh Pembicara,pembicara@example.com,Pembicara\n"
_ABAIKAN = "# Data pribadi dan kunci rahasia: jangan diunggah ke repo publik.\n*\n"


def _baru(folder: Path) -> None:
    if folder.exists() and any(folder.iterdir()):
        raise PiagamError(f"Folder {folder} sudah berisi. Pilih nama lain.")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "piagam.toml").write_text(_TOML, encoding="utf-8")
    (folder / "peserta.csv").write_text(_CSV, encoding="utf-8")
    (folder / ".gitignore").write_text(_ABAIKAN, encoding="utf-8")
    rahasia = folder / "rahasia.txt"
    rahasia.touch(mode=0o600)
    rahasia.write_text(rahasia_baru() + "\n", encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="piagam", description="Pembuat sertifikat acara dari CSV, dengan verifikasi QR."
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="perintah", required=True)
    for nama, bantuan in (
        ("baru", "siapkan folder acara baru"),
        ("pratinjau", "buat satu contoh dengan nama terpanjang"),
        ("buat", "buat semua sertifikat"),
    ):
        sub.add_parser(nama, help=bantuan).add_argument("folder", type=Path)
    args = parser.parse_args(argv)
    folder: Path = args.folder
    try:
        if args.perintah == "baru":
            _baru(folder)
            print(f"Folder {folder} siap. Isi piagam.toml dan peserta.csv di dalamnya.")
            print("Simpan cadangan rahasia.txt dan jangan dibagikan.")
        elif args.perintah == "pratinjau":
            print(f"Pratinjau: {pratinjau(folder)}")
        else:
            hasil = buat_semua(folder)
            print(f"{hasil.jumlah} sertifikat dibuat di {hasil.folder / 'sertifikat'}")
            if hasil.verifikasi:
                print(f"Unggah isi {hasil.folder / 'verifikasi'} agar QR bisa dipindai.")
    except (PiagamError, OSError) as e:
        print(f"Kesalahan: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
