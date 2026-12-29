"""Situs verifikasi statis, siap ditaruh di GitHub Pages atau hosting mana pun."""

from __future__ import annotations

import shutil
from collections.abc import Mapping
from html import escape
from pathlib import Path

from .kode import ABJAD, POLA_KODE
from .konfig import Konfig
from .peserta import Peserta

_HALAMAN = """<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{judul}</title>
<style>
body {{ margin: 0; font: 17px/1.6 system-ui, sans-serif; color: #1e1e1e; background: #fff;
  border-top: 12px solid {warna}; }}
main {{ max-width: 34rem; margin: 0 auto; padding: 3rem 1.25rem; }}
h1 {{ font-size: 1.6rem; line-height: 1.25; margin: 0 0 1.5rem; }}
dt {{ color: #5c5c5c; font-size: .9rem; }}
dd {{ margin: 0 0 1rem; font-weight: 600; overflow-wrap: anywhere; }}
label {{ display: block; margin-bottom: .4rem; }}
input, button {{ font: inherit; padding: .6rem .8rem; border: 1px solid #767676;
  border-radius: 6px; }}
input {{ width: 11.5em; text-transform: uppercase; }}
button {{ background: {warna}; color: #fff; border-color: {warna}; cursor: pointer; }}
</style>
</head>
<body><main>
{isi}
</main></body>
</html>
"""

_BERANDA = """<h1>Periksa sertifikat {penyelenggara}</h1>
<form id="f">
<label for="k">Kode sertifikat</label>
<input id="k" required autocomplete="off" placeholder="ABCD-EFGH-JKLM" aria-describedby="p">
<button>Periksa</button>
<p id="p" role="status"></p>
</form>
<script>
document.getElementById("f").addEventListener("submit", function (e) {{
  e.preventDefault();
  var k = document.getElementById("k").value.toUpperCase().replace(/[^A-Z0-9]/g, "");
  if (!/^[{abjad}]{{12}}$/.test(k)) {{
    document.getElementById("p").textContent = "Kode terdiri dari 12 huruf dan angka.";
    return;
  }}
  location.href = "c/" + k.match(/.{{4}}/g).join("-") + "/";
}});
</script>"""


def _tulis(berkas: Path, konfig: Konfig, judul: str, isi: str) -> None:
    berkas.parent.mkdir(parents=True, exist_ok=True)
    halaman = _HALAMAN.format(judul=escape(judul), warna=konfig.desain.warna, isi=isi)
    berkas.write_text(halaman, encoding="utf-8")


def buat_situs(folder: Path, konfig: Konfig, sertifikat: Mapping[str, Peserta]) -> None:
    acara = konfig.acara
    for lama in (folder / "c").glob("*"):
        if lama.is_dir() and POLA_KODE.fullmatch(lama.name) and lama.name not in sertifikat:
            shutil.rmtree(lama)  # kode yang sudah tidak berlaku

    _tulis(
        folder / "index.html",
        konfig,
        "Periksa sertifikat",
        _BERANDA.format(penyelenggara=escape(acara.penyelenggara), abjad=ABJAD),
    )
    _tulis(
        folder / "404.html",
        konfig,
        "Sertifikat tidak ditemukan",
        "<h1>Sertifikat tidak ditemukan</h1>\n<p>Periksa lagi kodenya. Bila tetap tidak "
        f"ditemukan, hubungi {escape(acara.penyelenggara)}.</p>",
    )
    (folder / ".nojekyll").touch()
    for kode, peserta in sertifikat.items():
        baris = [
            ("Nama", peserta.nama),
            ("Sebagai", peserta.peran),
            ("Acara", acara.nama),
            ("Tanggal", acara.tanggal),
            ("Tempat", acara.tempat),
            ("Diterbitkan oleh", acara.penyelenggara),
            ("Kode", kode),
        ]
        daftar = "\n".join(f"<dt>{k}</dt><dd>{escape(v)}</dd>" for k, v in baris if v)
        _tulis(
            folder / "c" / kode / "index.html",
            konfig,
            "Sertifikat terdaftar",
            f"<h1>Sertifikat ini terdaftar</h1>\n<dl>\n{daftar}\n</dl>\n"
            "<p>Cocokkan data ini dengan sertifikat yang kamu terima.</p>",
        )
