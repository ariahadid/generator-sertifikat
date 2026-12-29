# Berkontribusi

```bash
git clone https://github.com/ariahadid/generator-sertifikat
cd generator-sertifikat
uv sync
uv run ruff format . && uv run ruff check . && uv run mypy && uv run pytest
```

- Buka issue dulu untuk perubahan besar.
- Setiap perubahan perilaku perlu tes.
- Jangan pernah memakai data peserta asli di tes, issue, atau contoh.

## Ide pekerjaan

1. Desain bawaan kedua dengan motif Nusantara lain (`good first issue`)
2. Pesan dan teks sertifikat dalam bahasa Inggris (`good first issue`)
3. Ukuran Letter dan A4 tegak (`good first issue`)
4. Kirim email lewat SMTP, dengan mode uji coba dan jeda antar-email
5. Membaca `.xlsx` langsung
