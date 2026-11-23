# csv-difftool

[![CI](https://github.com/muhammaddani/csv-difftool/actions/workflows/ci.yml/badge.svg)](https://github.com/muhammaddani/csv-difftool/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)

Alat baris perintah untuk **membandingkan dua file CSV** dan melaporkan apa yang
**ditambah, dihapus, atau diubah** — dalam sekejap.

Berguna untuk hal yang sering terjadi sehari-hari:

- Membandingkan data "sebelum" dan "sesudah" perbaikan.
- Memeriksa hasil ekspor dari dua sistem berbeda.
- Memastikan update data tidak menghilangkan baris yang seharusnya ada.
- Melihat perubahan pada file yang rapi (punya kolom kunci, misalnya `id`).

Manusia sulit membandingkan ribuan baris secara manual. Alat ini melakukannya
dalam hitungan detik, dan hanya menampilkan yang **berbeda** — bukan seluruh
file.

## Pratinjau

![Contoh keluaran csv-difftool](assets/preview.png)

## Fitur

- Tiga mode keluaran: ringkasan, rinci (daftar perubahan), dan ringkas-untuk-CI
- Deteksi baris **ditambah**, **dihapus**, dan **diubah** (per kolom)
- Mode berdasar kunci (`--key id`) untuk data rapi; tanpa kunci membandingkan
  baris utuh
- Ringkasan jumlah perubahan per kolom
- Keluaran berwarna (otomatis dimatikan saat output dialihkan ke pipe/file)
- Keluar dengan kode status berbeda bila ada perbedaan (cocok untuk pipeline CI)
- Hanya memakai standard library — tanpa instalasi tambahan

## Instalasi

```bash
git clone https://github.com/muhammaddani/csv-difftool.git
cd csv-difftool
python tasks.py install   # opsional, hanya butuh pytest untuk test
```

## Cara pakai

```bash
# Membandingkan dua file, mode ringkasan
python src/diffcsv.py lama.csv baru.csv

# Mode rinci: tampilkan tiap baris yang berubah
python src/diffcsv.py lama.csv baru.csv --detail

# Berdasar kunci: bandingkan per baris berdasarkan kolom "id"
python src/diffcsv.py lama.csv baru.csv --key id

# Mode ringkas untuk CI (cocok untuk skrip otomatis)
python src/diffcsv.py lama.csv baru.csv --quiet
```

## Contoh keluaran

```
========================================================
  PERBANDINGAN CSV
========================================================
  File lama : lama.csv (4 baris)
  File baru : baru.csv (5 baris)

  Ditambah : 1
  Dihapus  : 1
  Diubah   : 0

  Tidak ada kolom yang berubah isinya.
========================================================
```

Dengan `--detail`:

```
  + Ditambah (1)
      {id: 4, nama: Dita, kota: Medan}

  - Dihapus (1)
      {id: 2, nama: Budi, kota: Bandung}
```

## Mode berdasar kunci

Jika file punya kolom unik (misalnya `id`), gunakan `--key id`. Alat akan
mencocokkan baris berdasarkan kolom itu, lalu melaporkan:

- baris dengan kunci **baru** (ditambah),
- baris dengan kunci yang **hilang** (dihapus),
- baris dengan kunci sama tetapi **isi kolom berbeda** (diubah, per kolom).

Ini cara paling akurat membandingkan data yang rapi.

## Kode keluar

| Kode | Arti |
|------|------|
| `0`  | Kedua file identik |
| `1`  | Ada perbedaan |
| `2`  | Terjadi kesalahan (file tidak ada, kolom kunci tidak ditemukan, dll.) |

Ini membuatnya mudah dipakai di CI, misalnya memastikan data tidak berubah
tanpa terdeteksi:

```bash
python src/diffcsv.py expected.csv actual.csv --quiet || echo "Data berbeda!"
```

## Menjalankan test

```bash
python tasks.py test
```

## Struktur proyek

```
csv-difftool/
├── src/
│   └── diffcsv.py         # seluruh logika program + CLI
├── tests/
│   └── test_diffcsv.py    # test otomatis
├── data/
│   ├── old_sample.csv     # data contoh
│   └── new_sample.csv
├── .github/workflows/
│   └── ci.yml             # CI: jalankan test di setiap push
├── tasks.py               # tugas lintas-platform
├── Makefile               # alternatif GNU make
├── requirements.txt
├── pyproject.toml
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

## Lisensi

MIT — lihat [LICENSE](LICENSE).