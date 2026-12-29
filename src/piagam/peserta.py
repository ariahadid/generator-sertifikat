"""Membaca daftar peserta dari CSV."""

from __future__ import annotations

import csv
import io
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from .galat import PiagamError


@dataclass(frozen=True)
class Peserta:
    nama: str
    peran: str
    email: str
    kolom: Mapping[str, str]
    """Semua kolom CSV, termasuk kolom tambahan buatan sendiri."""


def _rapikan(teks: str | None) -> str:
    return " ".join(unicodedata.normalize("NFC", teks or "").split())


def muat_peserta(berkas: Path) -> list[Peserta]:
    try:
        isi = berkas.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        raise PiagamError(f"{berkas} tidak ditemukan.") from None
    except UnicodeDecodeError:
        raise PiagamError(
            f"{berkas.name} bukan UTF-8. Di Excel, simpan sebagai 'CSV UTF-8'."
        ) from None

    # Excel berbahasa Indonesia memisahkan kolom dengan titik koma.
    judul = isi.split("\n", 1)[0]
    pemisah = max(",;\t", key=judul.count)
    pembaca = csv.DictReader(io.StringIO(isi, newline=""), delimiter=pemisah)
    kepala = [_rapikan(k).lower() for k in pembaca.fieldnames or []]
    if "nama" not in kepala:
        raise PiagamError(f"{berkas.name} harus punya kolom 'nama'.")
    if len(set(kepala)) != len(kepala):
        raise PiagamError(f"{berkas.name} punya judul kolom yang sama lebih dari sekali.")
    pembaca.fieldnames = kepala

    hasil: list[Peserta] = []
    terlihat: dict[tuple[str, str, str], int] = {}
    for baris in pembaca:
        nomor = pembaca.line_num
        if None in baris:
            raise PiagamError(
                f"{berkas.name} baris {nomor}: jumlah kolom berlebih. "
                "Apit isi yang memuat pemisah dengan tanda kutip."
            )
        kolom = {k: _rapikan(v) for k, v in baris.items()}
        if not any(kolom.values()):
            continue
        if not kolom["nama"]:
            raise PiagamError(f"{berkas.name} baris {nomor}: nama kosong.")
        kolom["peran"] = kolom.get("peran") or "Peserta"
        kolom.setdefault("email", "")
        kunci = (kolom["nama"].lower(), kolom["peran"].lower(), kolom["email"].lower())
        if kunci in terlihat:
            raise PiagamError(
                f"{berkas.name} baris {nomor}: {kolom['nama']} sama dengan baris "
                f"{terlihat[kunci]}. Hapus salah satu, atau isi kolom email bila orangnya berbeda."
            )
        terlihat[kunci] = nomor
        hasil.append(Peserta(kolom["nama"], kolom["peran"], kolom["email"], kolom))
    if not hasil:
        raise PiagamError(f"{berkas.name} belum berisi peserta.")
    return hasil
