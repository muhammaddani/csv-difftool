# Changelog

Semua perubahan penting pada proyek ini didokumentasikan di file ini.

Format mengikuti [Keep a Changelog](https://keepachangelog.com/) dan proyek ini
menganut [Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-11-23

### Ditambahkan
- CLI untuk membandingkan dua file CSV.
- Deteksi baris ditambah, dihapus, dan diubah (per kolom).
- Mode berdasar kunci (`--key`) untuk data dengan kolom unik.
- Mode perbandingan baris utuh (tanpa kunci), dengan dukungan baris ganda.
- Ringkasan jumlah perubahan per kolom.
- Tiga mode keluaran: ringkasan, rinci (`--detail`), dan ringkas (`--quiet`).
- Keluaran berwarna, otomatis nonaktif saat output dialihkan.
- Kode keluar berbeda (0 identik, 1 ada perbedaan, 2 error) untuk pipeline CI.
- 24 test otomatis.
- CI GitHub Actions pada Python 3.10–3.12.
- `tasks.py` lintas-platform dan `Makefile`.