"""Menjalankan seluruh proses untuk satu folder acara."""

from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from .galat import PiagamError
from .gambar import gambar_sertifikat
from .kode import POLA_KODE, buat_kode, muat_rahasia
from .konfig import Konfig, muat_konfig
from .peserta import Peserta, muat_peserta
from .situs import buat_situs


@dataclass(frozen=True)
class Hasil:
    folder: Path
    jumlah: int
    verifikasi: bool


def _alamat(konfig: Konfig, kode: str) -> str:
    dasar = konfig.verifikasi.url.rstrip("/")
    return f"{dasar}/c/{kode}/" if dasar else ""


def _nama_berkas(nama: str, kode: str) -> str:
    polos = unicodedata.normalize("NFKD", nama).encode("ascii", "ignore").decode()
    polos = re.sub(r"[^a-zA-Z0-9]+", "-", polos).strip("-").lower()[:60].strip("-")
    return f"{polos or 'peserta'}-{kode}.pdf"


def _aman_excel(teks: str) -> str:
    """Mencegah isian peserta dijalankan sebagai rumus saat dibuka di Excel."""
    return f"'{teks}" if teks.startswith(("=", "+", "-", "@")) else teks


def pratinjau(folder: Path) -> Path:
    """Membuat satu contoh dengan nama terpanjang, untuk memeriksa tata letak."""
    konfig = muat_konfig(folder)
    peserta = max(muat_peserta(folder / "peserta.csv"), key=lambda p: len(p.nama))
    tujuan = folder / "hasil" / "pratinjau.pdf"
    tujuan.parent.mkdir(parents=True, exist_ok=True)
    kode = "ABCD-EFGH-JKLM"
    gambar_sertifikat(tujuan, konfig, peserta, kode, _alamat(konfig, kode))
    return tujuan


def buat_semua(folder: Path) -> Hasil:
    """Membuat semua PDF, daftar.csv, dan situs verifikasi di ``folder/hasil``."""
    konfig = muat_konfig(folder)
    daftar = muat_peserta(folder / "peserta.csv")
    rahasia = muat_rahasia(folder)
    sertifikat: dict[str, Peserta] = {}
    for peserta in daftar:
        kode = buat_kode(rahasia, konfig.acara.nama, peserta)
        if kode in sertifikat:
            raise PiagamError(f"Kode {peserta.nama} bentrok. Tambahkan kolom email.")
        sertifikat[kode] = peserta

    hasil = folder / "hasil"
    folder_pdf = hasil / "sertifikat"
    folder_pdf.mkdir(parents=True, exist_ok=True)
    nama_berkas = {k: _nama_berkas(p.nama, k) for k, p in sertifikat.items()}
    for kode, peserta in sertifikat.items():
        gambar_sertifikat(
            folder_pdf / nama_berkas[kode], konfig, peserta, kode, _alamat(konfig, kode)
        )
    # Buang PDF lama buatan piagam, misalnya setelah salah ketik nama diperbaiki.
    for lama in folder_pdf.glob("*.pdf"):
        if POLA_KODE.fullmatch(lama.stem[-14:]) and lama.name not in nama_berkas.values():
            lama.unlink()

    with (hasil / "daftar.csv").open("w", encoding="utf-8-sig", newline="") as f:
        penulis = csv.writer(f)
        penulis.writerow(["nama", "email", "peran", "kode", "berkas", "tautan"])
        for kode, p in sertifikat.items():
            teks = [_aman_excel(t) for t in (p.nama, p.email, p.peran)]
            penulis.writerow([*teks, kode, nama_berkas[kode], _alamat(konfig, kode)])

    if konfig.verifikasi.url:
        buat_situs(hasil / "verifikasi", konfig, sertifikat)
    return Hasil(hasil, len(sertifikat), bool(konfig.verifikasi.url))
