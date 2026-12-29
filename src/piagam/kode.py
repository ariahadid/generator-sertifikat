"""Kode verifikasi: tetap sama setiap dibuat ulang, tetapi tidak bisa ditebak."""

from __future__ import annotations

import hashlib
import hmac
import json
import re
import secrets
from pathlib import Path

from .galat import PiagamError
from .peserta import Peserta

ABJAD = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"  # tanpa 0, 1, I, O yang mudah tertukar
POLA_KODE = re.compile(rf"[{ABJAD}]{{4}}-[{ABJAD}]{{4}}-[{ABJAD}]{{4}}")


def rahasia_baru() -> str:
    return secrets.token_hex(32)


def muat_rahasia(folder: Path) -> bytes:
    try:
        teks = (folder / "rahasia.txt").read_text(encoding="utf-8-sig").strip()
    except FileNotFoundError:
        raise PiagamError(
            "rahasia.txt tidak ditemukan. Pulihkan dari cadangan bila sertifikat sudah "
            "dibagikan, karena rahasia baru mengubah semua kode."
        ) from None
    if not re.fullmatch(r"[0-9a-f]{64}", teks):
        raise PiagamError("Isi rahasia.txt rusak. Pulihkan dari cadangan.")
    return bytes.fromhex(teks)


def buat_kode(rahasia: bytes, acara: str, peserta: Peserta) -> str:
    pesan = json.dumps([acara, peserta.nama, peserta.peran, peserta.email.lower()])
    angka = int.from_bytes(hmac.digest(rahasia, pesan.encode(), hashlib.sha256)[:8], "big")
    huruf = "".join(ABJAD[(angka >> (5 * i)) & 31] for i in range(12))
    return f"{huruf[:4]}-{huruf[4:8]}-{huruf[8:]}"
