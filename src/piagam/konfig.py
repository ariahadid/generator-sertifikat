"""Membaca dan memeriksa piagam.toml."""

from __future__ import annotations

import re
import tomllib
from dataclasses import MISSING, dataclass, field, fields
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .galat import PiagamError

RATA = ("kiri", "tengah", "kanan")
FONT_BAWAAN = ("nama", "biasa", "tebal")
_WARNA = re.compile(r"#[0-9a-fA-F]{6}")


@dataclass(frozen=True)
class Acara:
    nama: str
    tanggal: str
    penyelenggara: str
    tempat: str = ""


@dataclass(frozen=True)
class Desain:
    judul: str = "Sertifikat"
    warna: str = "#1F4E46"
    logo: str = ""
    latar: str = ""


@dataclass(frozen=True)
class PenandaTangan:
    nama: str
    jabatan: str = ""
    gambar: str = ""


@dataclass(frozen=True)
class Teks:
    """Teks di atas latar sendiri. Posisi dalam persen dari kiri atas halaman."""

    isi: str
    x: float
    y: float
    ukuran: float = 16
    font: str = "biasa"
    warna: str = "#1E1E1E"
    rata: str = "tengah"
    lebar: float = 80
    baris: int = 2
    """Baris paling banyak. Baris tambahan tumbuh ke atas dari posisi y."""


@dataclass(frozen=True)
class QR:
    x: float = 88
    y: float = 78
    ukuran_mm: float = 26


@dataclass(frozen=True)
class Verifikasi:
    url: str = ""


@dataclass(frozen=True)
class Konfig:
    folder: Path
    acara: Acara
    desain: Desain = field(default_factory=Desain)
    verifikasi: Verifikasi = field(default_factory=Verifikasi)
    penanda_tangan: tuple[PenandaTangan, ...] = ()
    teks: tuple[Teks, ...] = ()
    qr: QR = field(default_factory=QR)

    def berkas(self, nama: str) -> Path:
        jalur = self.folder / nama
        if not jalur.is_file():
            raise PiagamError(f"Berkas {nama!r} yang disebut di piagam.toml tidak ditemukan.")
        return jalur


def _isi[T](kelas: type[T], bagian: str, data: Any) -> T:
    """Membuat dataclass dari tabel TOML dengan pesan kesalahan yang jelas."""
    if not isinstance(data, dict):
        raise PiagamError(f"[{bagian}] di piagam.toml harus berupa tabel.")
    dikenal = {f.name: f for f in fields(kelas)}  # type: ignore[arg-type]
    for kunci, nilai in data.items():
        if kunci not in dikenal:
            raise PiagamError(
                f"[{bagian}] tidak mengenal {kunci!r}. Pilihannya: {', '.join(dikenal)}."
            )
        harus_teks = dikenal[kunci].type == "str"
        cocok = (
            isinstance(nilai, str)
            if harus_teks
            else isinstance(nilai, int | float) and not isinstance(nilai, bool)
        )
        if not cocok:
            jenis = "teks dalam tanda kutip" if harus_teks else "angka"
            raise PiagamError(f"[{bagian}] {kunci} harus berupa {jenis}.")
        if "warna" in kunci and not _WARNA.fullmatch(nilai):
            raise PiagamError(f"[{bagian}] {kunci} harus seperti '#1F4E46'.")
    wajib = [n for n, f in dikenal.items() if f.default is MISSING]
    for nama in wajib:
        if data.get(nama) in (None, ""):
            raise PiagamError(f"[{bagian}] {nama} wajib diisi.")
    return kelas(**data)


def muat_konfig(folder: Path) -> Konfig:
    berkas = folder / "piagam.toml"
    try:
        data = tomllib.loads(berkas.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise PiagamError(
            f"{berkas} tidak ditemukan. Mulai dengan: piagam baru NAMA_FOLDER"
        ) from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        raise PiagamError(f"piagam.toml tidak dapat dibaca: {e}") from e

    dikenal = {"acara", "desain", "verifikasi", "penanda_tangan", "teks", "qr"}
    if asing := set(data) - dikenal:
        raise PiagamError(f"piagam.toml tidak mengenal bagian: {', '.join(sorted(asing))}.")
    for nama in ("penanda_tangan", "teks"):
        if not isinstance(data.get(nama, []), list):
            raise PiagamError(f"Tulis {nama} dengan dua kurung siku: [[{nama}]].")

    konfig = Konfig(
        folder=folder,
        acara=_isi(Acara, "acara", data.get("acara", {})),
        desain=_isi(Desain, "desain", data.get("desain", {})),
        verifikasi=_isi(Verifikasi, "verifikasi", data.get("verifikasi", {})),
        penanda_tangan=tuple(
            _isi(PenandaTangan, "penanda_tangan", d) for d in data.get("penanda_tangan", [])
        ),
        teks=tuple(_isi(Teks, "teks", d) for d in data.get("teks", [])),
        qr=_isi(QR, "qr", data.get("qr", {})),
    )
    if len(konfig.penanda_tangan) > 3:
        raise PiagamError("Penanda tangan paling banyak 3 orang.")
    if konfig.desain.latar and not konfig.teks:
        raise PiagamError("Desain dengan latar sendiri perlu minimal satu [[teks]].")
    if konfig.teks and not konfig.desain.latar:
        raise PiagamError("[[teks]] hanya dipakai bersama latar di bagian [desain].")
    for teks in konfig.teks:
        if teks.rata not in RATA:
            raise PiagamError(f"[teks] rata harus salah satu dari: {', '.join(RATA)}.")
        if teks.ukuran <= 0 or teks.lebar <= 0:
            raise PiagamError("[teks] ukuran dan lebar harus lebih dari 0.")
        if teks.baris not in (1, 2, 3):
            raise PiagamError("[teks] baris harus 1, 2, atau 3.")
    if konfig.qr.ukuran_mm < 15:
        raise PiagamError("[qr] ukuran_mm minimal 15 agar mudah dipindai.")
    if url := konfig.verifikasi.url:
        bagian = urlsplit(url)
        if bagian.scheme != "https" or not bagian.netloc or bagian.query or bagian.fragment:
            raise PiagamError(
                "[verifikasi] url harus alamat https biasa, "
                "misalnya https://nama.github.io/sertifikat"
            )
    return konfig
