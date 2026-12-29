"""Menggambar sertifikat A4 mendatar."""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import Color, HexColor, white
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFError, TTFont
from reportlab.pdfgen.canvas import Canvas

from .galat import PiagamError
from .konfig import FONT_BAWAAN, Konfig, Teks
from .peserta import Peserta

LEBAR, TINGGI = landscape(A4)
TINTA = HexColor("#1E1E1E")
REDUP = HexColor("#5C5C5C")

_FOLDER_FONT = Path(__file__).parent / "font"
_BERKAS_FONT = {
    "nama": "CrimsonText-Regular.ttf",
    "biasa": "Poppins-Regular.ttf",
    "tebal": "Poppins-Medium.ttf",
}


def _font(nama: str, konfig: Konfig) -> str:
    """Mendaftarkan font bawaan atau berkas .ttf milik pengguna."""
    if nama in FONT_BAWAAN:
        jalur = _FOLDER_FONT / _BERKAS_FONT[nama]
    elif nama.lower().endswith(".ttf"):
        jalur = konfig.berkas(nama)
    else:
        raise PiagamError(f"Font {nama!r} tidak dikenal. Pakai nama, biasa, tebal, atau .ttf.")
    kunci = f"piagam:{jalur.resolve()}"
    if kunci not in pdfmetrics.getRegisteredFontNames():
        try:
            pdfmetrics.registerFont(TTFont(kunci, str(jalur)))
        except TTFError as e:
            raise PiagamError(f"Font {jalur.name} tidak dapat dipakai: {e}") from e
    return kunci


def _periksa_huruf(teks: str, font: str) -> None:
    tersedia = pdfmetrics.getFont(font).face.charToGlyph
    hilang = sorted({h for h in teks if ord(h) not in tersedia})
    if hilang:
        raise PiagamError(
            f"Font tidak punya huruf {' '.join(hilang)} untuk {teks!r}. "
            "Gunakan latar sendiri dengan font .ttf yang mendukungnya."
        )


def _muat(teks: str, font: str, ukuran: float, terkecil: float, lebar: float) -> float | None:
    """Ukuran huruf yang muat, atau None bila tetap terlalu panjang."""
    asli = pdfmetrics.stringWidth(teks, font, ukuran)
    pas = ukuran if asli <= lebar else ukuran * lebar / asli
    return pas if pas >= terkecil else None


def _bungkus(teks: str, font: str, ukuran: float, lebar: float) -> list[str]:
    baris: list[str] = []
    for kata in teks.split():
        coba = f"{baris[-1]} {kata}" if baris else kata
        if baris and pdfmetrics.stringWidth(coba, font, ukuran) <= lebar:
            baris[-1] = coba
        else:
            baris.append(kata)
    return baris


def _tata(
    teks: str, font: str, ukuran: float, terkecil: float, lebar: float, maks_baris: int
) -> tuple[list[str], float]:
    """Mengecilkan teks, lalu membaginya ke beberapa baris bila masih kepanjangan."""
    _periksa_huruf(teks, font)
    if pas := _muat(teks, font, ukuran, terkecil, lebar):
        return [teks], pas
    baris = _bungkus(teks, font, terkecil, lebar)
    muat = all(pdfmetrics.stringWidth(b, font, terkecil) <= lebar for b in baris)
    if len(baris) > maks_baris or not muat:
        raise PiagamError(f"Teks terlalu panjang untuk sertifikat: {teks!r}")
    return baris, terkecil


def _gambar(kanvas: Canvas, jalur: Path, x: float, y: float, lebar: float, tinggi: float) -> None:
    try:
        citra = ImageReader(str(jalur))
        kanvas.drawImage(
            citra, x, y, lebar, tinggi, mask="auto", preserveAspectRatio=True, anchor="sw"
        )
    except OSError as e:
        raise PiagamError(f"Gambar {jalur.name} tidak dapat dibaca.") from e


def _qr(kanvas: Canvas, url: str, x: float, y: float, ukuran: float) -> None:
    kode = QrCodeWidget(url, barLevel="M")
    x0, y0, x1, y1 = kode.getBounds()
    gambar = Drawing(
        ukuran, ukuran, transform=[ukuran / (x1 - x0), 0, 0, ukuran / (y1 - y0), 0, 0]
    )
    gambar.add(kode)
    kanvas.setFillColor(white)
    kanvas.rect(x, y, ukuran, ukuran, stroke=0, fill=1)
    renderPDF.draw(gambar, kanvas, x, y)


def _kawung(kanvas: Canvas, lebar: float, warna: Color) -> None:
    """Pita kiri bermotif kawung, pola batik dari empat kelopak yang bertemu."""
    kanvas.saveState()
    potong = kanvas.beginPath()
    potong.rect(0, 0, lebar, TINGGI)
    kanvas.clipPath(potong, stroke=0)
    kanvas.setFillColor(warna)
    kanvas.rect(0, 0, lebar, TINGGI, stroke=0, fill=1)
    petak = lebar / 2
    kanvas.setFillColor(Color(1, 1, 1, alpha=0.16))
    kanvas.setStrokeColor(Color(1, 1, 1, alpha=0.4))
    kanvas.setLineWidth(0.6)
    for baris in range(int(TINGGI / petak) + 2):
        for lajur in range(3):
            kanvas.saveState()
            kanvas.translate(lajur * petak, baris * petak)
            for sudut in (45, 135, 225, 315):
                kanvas.saveState()
                kanvas.rotate(sudut)
                kanvas.ellipse(
                    petak * 0.07, -petak * 0.17, petak * 0.64, petak * 0.17, stroke=1, fill=1
                )
                kanvas.restoreState()
            kanvas.restoreState()
    kanvas.restoreState()


def _desain_bawaan(kanvas: Canvas, konfig: Konfig, peserta: Peserta, kode: str, url: str) -> None:
    acara, desain = konfig.acara, konfig.desain
    nama, biasa, tebal = (_font(f, konfig) for f in FONT_BAWAAN)
    aksen = HexColor(desain.warna)
    kiri, kanan = 62 * mm, LEBAR - 22 * mm
    lebar = kanan - kiri
    _kawung(kanvas, 40 * mm, aksen)

    def tulis(baris: list[str], font: str, ukuran: float, y: float, warna: Color) -> float:
        kanvas.setFont(font, ukuran)
        kanvas.setFillColor(warna)
        for isi in baris:
            kanvas.drawString(kiri, y, isi)
            y -= ukuran * 1.25
        return y + ukuran * 1.25

    y = TINGGI - 32 * mm
    lebar_judul = lebar - 45 * mm if desain.logo else lebar
    judul, ukuran = _tata(desain.judul, tebal, 24, 14, lebar_judul, 1)
    tulis(judul, tebal, ukuran, y, aksen)
    if desain.logo:
        gambar = ImageReader(str(konfig.berkas(desain.logo)))
        w, h = gambar.getSize()
        skala = min(40 * mm / w, 18 * mm / h)
        _gambar(
            kanvas,
            konfig.berkas(desain.logo),
            kanan - w * skala,
            y + 9 * mm - h * skala,
            w * skala,
            h * skala,
        )
    y = tulis(["Diberikan kepada"], biasa, 13, y - 24 * mm, REDUP)

    baris, ukuran = _tata(peserta.nama, nama, 54, 32, lebar, 2)
    y = tulis(baris, nama, ukuran, y - 7 * mm - ukuran * 0.72, TINTA)

    kalimat, ukuran = _tata(f"sebagai {peserta.peran} dalam", biasa, 13, 9, lebar, 2)
    y = tulis(kalimat, biasa, ukuran, y - 13 * mm, REDUP)
    baris, ukuran = _tata(acara.nama, tebal, 24, 16, lebar, 2)
    y = tulis(baris, tebal, ukuran, y - 11 * mm, TINTA)
    kapan = ", ".join(b for b in (acara.tanggal, acara.tempat) if b)
    if konfig.penanda_tangan:
        kapan += f". Diselenggarakan oleh {acara.penyelenggara}."
    baris, ukuran = _tata(kapan, biasa, 12, 10, lebar, 2)
    tulis(baris, biasa, ukuran, y - 8 * mm, REDUP)

    dasar = 24 * mm
    ruang_qr = 40 * mm if url else 0
    jumlah = len(konfig.penanda_tangan)
    if jumlah:
        kolom = min((lebar - ruang_qr) / jumlah, 62 * mm)
        for i, orang in enumerate(konfig.penanda_tangan):
            x = kiri + i * kolom
            muat = kolom - 6 * mm
            if orang.gambar:
                _gambar(kanvas, konfig.berkas(orang.gambar), x, dasar + 5 * mm, muat, 16 * mm)
            kanvas.setStrokeColor(TINTA)
            kanvas.setLineWidth(0.6)
            kanvas.line(x, dasar + 3.5 * mm, x + muat, dasar + 3.5 * mm)
            for isi, font, besar, turun, warna in (
                (orang.nama, tebal, 10.5, 2, TINTA),
                (orang.jabatan, biasa, 9, 7, REDUP),
            ):
                if isi:
                    satu, ukuran = _tata(isi, font, besar, 6, muat, 1)
                    kanvas.setFont(font, ukuran)
                    kanvas.setFillColor(warna)
                    kanvas.drawString(x, dasar - turun * mm, satu[0])
    else:
        baris, ukuran = _tata(acara.penyelenggara, tebal, 11, 7, lebar - ruang_qr, 1)
        tulis(baris, tebal, ukuran, dasar - 7 * mm, TINTA)

    if url:
        sisi = 28 * mm
        _qr(kanvas, url, kanan - sisi, dasar - 3 * mm, sisi)
        kanvas.setFillColor(REDUP)
        kanvas.setFont(biasa, 7.5)
        kanvas.drawCentredString(kanan - sisi / 2, dasar - 7 * mm, kode)


def isi_teks(pola: str, nilai: Mapping[str, str]) -> str:
    def ganti(cocok: re.Match[str]) -> str:
        kunci = cocok[1].strip().lower()
        if kunci not in nilai:
            raise PiagamError(f"{{{kunci}}} tidak ada. Pilihannya: {', '.join(sorted(nilai))}.")
        return nilai[kunci]

    return re.sub(r"\{([^{}]+)\}", ganti, pola)


def _latar_sendiri(kanvas: Canvas, konfig: Konfig, peserta: Peserta, kode: str, url: str) -> None:
    jalur = konfig.berkas(konfig.desain.latar)
    try:
        kanvas.drawImage(ImageReader(str(jalur)), 0, 0, LEBAR, TINGGI)
    except OSError as e:
        raise PiagamError(f"Latar {jalur.name} harus berupa PNG atau JPG.") from e
    acara = konfig.acara
    nilai = {
        **peserta.kolom,
        "acara": acara.nama,
        "tanggal": acara.tanggal,
        "tempat": acara.tempat,
        "penyelenggara": acara.penyelenggara,
        "kode": kode,
    }
    for teks in konfig.teks:
        if isi := isi_teks(teks.isi, nilai).strip():
            _tulis_teks(kanvas, konfig, teks, isi)
    if url:
        sisi = konfig.qr.ukuran_mm * mm
        x = LEBAR * konfig.qr.x / 100 - sisi / 2
        y = TINGGI * (1 - konfig.qr.y / 100) - sisi / 2
        _qr(kanvas, url, x, y, sisi)


def _tulis_teks(kanvas: Canvas, konfig: Konfig, teks: Teks, isi: str) -> None:
    font = _font(teks.font, konfig)
    terkecil = teks.ukuran * 0.6
    baris, ukuran = _tata(isi, font, teks.ukuran, terkecil, LEBAR * teks.lebar / 100, teks.baris)
    kanvas.setFont(font, ukuran)
    kanvas.setFillColor(HexColor(teks.warna))
    x, y = LEBAR * teks.x / 100, TINGGI * (1 - teks.y / 100)
    tulis = {
        "kiri": kanvas.drawString,
        "tengah": kanvas.drawCentredString,
        "kanan": kanvas.drawRightString,
    }[teks.rata]
    for i, satu in enumerate(reversed(baris)):
        tulis(x, y + i * ukuran * 1.2, satu)


def gambar_sertifikat(tujuan: Path, konfig: Konfig, peserta: Peserta, kode: str, url: str) -> None:
    """Membuat satu PDF. ``url`` kosong berarti tanpa QR."""
    kanvas = Canvas(str(tujuan), pagesize=(LEBAR, TINGGI), invariant=1, lang="id")
    kanvas.setTitle(f"{konfig.desain.judul} - {peserta.nama} - {konfig.acara.nama}")
    kanvas.setAuthor(konfig.acara.penyelenggara)
    gambar = _latar_sendiri if konfig.desain.latar else _desain_bawaan
    gambar(kanvas, konfig, peserta, kode, url)
    kanvas.save()
