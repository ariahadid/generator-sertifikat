from __future__ import annotations

import csv
from pathlib import Path

import pytest
from PIL import Image
from pypdf import PdfReader

from piagam import PiagamError, buat_semua, muat_konfig, muat_peserta, pratinjau
from piagam.__main__ import main
from piagam.kode import POLA_KODE

URL = "https://contoh.example/sertifikat"


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    tujuan = tmp_path / "acara"
    assert main(["baru", str(tujuan)]) == 0
    ubah(tujuan, 'url = ""', f'url = "{URL}"')
    return tujuan


def ubah(folder: Path, lama: str, baru: str) -> None:
    berkas = folder / "piagam.toml"
    isi = berkas.read_text(encoding="utf-8")
    assert lama in isi
    berkas.write_text(isi.replace(lama, baru, 1), encoding="utf-8")


def isi_csv(folder: Path, teks: str, encoding: str = "utf-8") -> None:
    (folder / "peserta.csv").write_text(teks, encoding=encoding)


def daftar(folder: Path) -> list[dict[str, str]]:
    with (folder / "hasil/daftar.csv").open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def teks_pdf(berkas: Path) -> str:
    return " ".join(PdfReader(berkas).pages[0].extract_text().split())


# --- Alur utama ----------------------------------------------------------


def test_buat_semua(folder: Path) -> None:
    hasil = buat_semua(folder)
    assert (hasil.jumlah, hasil.verifikasi) == (2, True)
    for baris in daftar(folder):
        assert POLA_KODE.fullmatch(baris["kode"])
        assert baris["tautan"] == f"{URL}/c/{baris['kode']}/"
        isi = teks_pdf(folder / "hasil/sertifikat" / baris["berkas"])
        for bagian in (baris["nama"], baris["peran"], baris["kode"], "Komunitas Contoh"):
            assert bagian in isi
        halaman = folder / "hasil/verifikasi/c" / baris["kode"] / "index.html"
        assert baris["nama"] in halaman.read_text(encoding="utf-8")


def test_dibuat_ulang_hasilnya_sama(folder: Path) -> None:
    def cuplik() -> dict[str, bytes]:
        akar = folder / "hasil"
        return {str(f.relative_to(akar)): f.read_bytes() for f in akar.rglob("*") if f.is_file()}

    buat_semua(folder)
    pertama = cuplik()
    buat_semua(folder)
    assert cuplik() == pertama


def test_perbaikan_nama_membatalkan_kode_lama(folder: Path) -> None:
    isi_csv(folder, "nama\nBudy\nAni\n")
    buat_semua(folder)
    lama = {b["nama"]: b for b in daftar(folder)}
    milik_pengguna = folder / "hasil/sertifikat/catatan.pdf"
    milik_pengguna.write_text("jangan dihapus")

    isi_csv(folder, "nama\nBudi\nAni\n")
    buat_semua(folder)
    baru = {b["nama"]: b for b in daftar(folder)}
    assert baru["Ani"] == lama["Ani"]
    assert not (folder / "hasil/verifikasi/c" / lama["Budy"]["kode"]).exists()
    assert not (folder / "hasil/sertifikat" / lama["Budy"]["berkas"]).exists()
    assert milik_pengguna.exists()


def test_situs_tidak_memuat_email(folder: Path) -> None:
    buat_semua(folder)
    for berkas in (folder / "hasil/verifikasi").rglob("*.html"):
        assert "@example.com" not in berkas.read_text(encoding="utf-8")


def test_beranda_situs_tidak_membocorkan_kode(folder: Path) -> None:
    buat_semua(folder)
    beranda = (folder / "hasil/verifikasi/index.html").read_text(encoding="utf-8")
    assert all(b["kode"] not in beranda and b["nama"] not in beranda for b in daftar(folder))


def test_nama_berbahaya_dinetralkan(folder: Path) -> None:
    isi_csv(folder, 'nama\n<script>alert(1)</script>\n"=HYPERLINK(1)"\n')
    buat_semua(folder)
    pertama, kedua = daftar(folder)
    halaman = (folder / "hasil/verifikasi/c" / pertama["kode"] / "index.html").read_text()
    assert "<script>" not in halaman
    assert kedua["nama"].startswith("'=")


def test_tanpa_url_tidak_ada_situs(folder: Path) -> None:
    ubah(folder, f'url = "{URL}"', 'url = ""')
    assert buat_semua(folder).verifikasi is False
    assert not (folder / "hasil/verifikasi").exists()
    assert daftar(folder)[0]["tautan"] == ""


def test_pratinjau_memakai_nama_terpanjang(folder: Path) -> None:
    isi_csv(folder, "nama\nAni\nBagaskara Adiwangsa Kusumaningrat\n")
    assert "Bagaskara" in teks_pdf(pratinjau(folder))


# --- CSV -----------------------------------------------------------------


@pytest.mark.parametrize("pemisah", [",", ";", "\t"])
def test_csv_excel(folder: Path, pemisah: str) -> None:
    isi_csv(folder, f"Nama{pemisah}Kota\n  Zoë   Ayu {pemisah}Bandung\n\n", "utf-8-sig")
    [peserta] = muat_peserta(folder / "peserta.csv")
    assert (peserta.nama, peserta.peran) == ("Zoë Ayu", "Peserta")
    assert peserta.kolom["kota"] == "Bandung"


@pytest.mark.parametrize(
    ("isi", "pesan"),
    [
        ("email\na@example.com\n", "kolom 'nama'"),
        ("nama\n", "belum berisi"),
        ("nama,email\n,a@example.com\n", "baris 2: nama kosong"),
        ("nama\nAni\nani\n", "sama dengan baris 2"),
        ("nama,peran\nAni,Panitia,lebih\n", "berlebih"),
        ("nama,nama\nAni,Budi\n", "lebih dari sekali"),
    ],
)
def test_csv_salah(folder: Path, isi: str, pesan: str) -> None:
    isi_csv(folder, isi)
    with pytest.raises(PiagamError, match=pesan):
        muat_peserta(folder / "peserta.csv")


def test_csv_bukan_utf8(folder: Path) -> None:
    isi_csv(folder, "nama\nZoë\n", "cp1252")
    with pytest.raises(PiagamError, match="CSV UTF-8"):
        muat_peserta(folder / "peserta.csv")


# --- Konfigurasi ---------------------------------------------------------


@pytest.mark.parametrize(
    ("lama", "baru", "pesan"),
    [
        ('warna = "#1F4E46"', 'warna = "hijau"', "harus seperti"),
        ('judul = "Sertifikat"', 'jdul = "Sertifikat"', "tidak mengenal 'jdul'"),
        ('nama = "Belajar Python Bersama"', 'nama = ""', "wajib diisi"),
        ('tanggal = "20 Januari 2027"', "tanggal = 2027-01-20", "tanda kutip"),
        ("[acara]", "[acara", "tidak dapat dibaca"),
        (f'url = "{URL}"', 'url = "http://contoh.example"', "https"),
        ('judul = "Sertifikat"', 'latar = "latar.png"', "minimal satu"),
    ],
)
def test_konfig_salah(folder: Path, lama: str, baru: str, pesan: str) -> None:
    ubah(folder, lama, baru)
    with pytest.raises(PiagamError, match=pesan):
        muat_konfig(folder)


def test_rahasia_hilang(folder: Path) -> None:
    (folder / "rahasia.txt").unlink()
    with pytest.raises(PiagamError, match="cadangan"):
        buat_semua(folder)


# --- Desain --------------------------------------------------------------


def test_teks_terlalu_panjang_ditolak(folder: Path) -> None:
    isi_csv(folder, f"nama\n{'Panjang ' * 40}\n")
    with pytest.raises(PiagamError, match="terlalu panjang"):
        pratinjau(folder)


def test_huruf_tidak_didukung_ditolak(folder: Path) -> None:
    isi_csv(folder, "nama\n山田\n")
    with pytest.raises(PiagamError, match="tidak punya huruf"):
        pratinjau(folder)


@pytest.fixture
def berlatar(folder: Path) -> Path:
    Image.new("RGB", (297, 210), "#F4EFE6").save(folder / "latar.png")
    ubah(folder, "[desain]", '[desain]\nlatar = "latar.png"')
    with (folder / "piagam.toml").open("a", encoding="utf-8") as f:
        f.write('\n[[teks]]\nisi = "{nama} dari {kota}"\nx = 50\ny = 45\nukuran = 36\n')
    return folder


def test_latar_sendiri_dengan_kolom_tambahan(berlatar: Path) -> None:
    isi_csv(berlatar, "nama,kota\nAni,Garut\n")
    assert "Ani dari Garut" in teks_pdf(pratinjau(berlatar))


def test_latar_sendiri_kolom_tidak_ada(berlatar: Path) -> None:
    with pytest.raises(PiagamError, match=r"\{kota\} tidak ada"):
        pratinjau(berlatar)


def test_latar_sendiri_nama_panjang_dua_baris(berlatar: Path) -> None:
    nama = "Raden Mas Bagaskara Adiwangsa Kusumaningrat Hadiningrat Sastrowardoyo"
    isi_csv(berlatar, f"nama,kota\n{nama},Garut\n")
    assert set(teks_pdf(pratinjau(berlatar)).split()) == set(f"{nama} dari Garut".split())


# --- Terminal ------------------------------------------------------------


def test_baru_tidak_menimpa_folder(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rahasia = (folder / "rahasia.txt").read_text()
    assert main(["baru", str(folder)]) == 1
    assert "sudah berisi" in capsys.readouterr().err
    assert (folder / "rahasia.txt").read_text() == rahasia


def test_perintah_buat(folder: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["buat", str(folder)]) == 0
    assert "2 sertifikat dibuat" in capsys.readouterr().out
