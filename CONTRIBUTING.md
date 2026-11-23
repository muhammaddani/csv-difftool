# Contributing

Terima kasih atas minatmu! Repo ini adalah proyek portofolio, tetapi kontribusi
tetap diterima.

## Menjalankan proyek secara lokal

```bash
git clone https://github.com/muhammaddani/csv-difftool.git
cd csv-difftool
python tasks.py install
python tasks.py test
python tasks.py demo
```

## Alur kontribusi

1. Buat branch baru: `git checkout -b feat/nama-fitur`
2. Tulis kode dan **tambahkan test** untuk perubahan tersebut.
3. Pastikan semua test lulus: `python tasks.py test`
4. Commit dengan pesan yang jelas (lihat gaya di bawah).
5. Buka Pull Request.

## Gaya commit

- `feat: ...` — fitur baru
- `fix: ...` — perbaikan bug
- `docs: ...` — perubahan dokumentasi
- `test: ...` — menambah atau memperbaiki test
- `chore: ...` — pekerjaan rumah tangga

## Prinsip

- Setiap perubahan perilaku harus disertai test.
- Utamakan keluaran yang dapat dibaca manusia; fungsionalitas dulu, lalu
  kerapian.
- Jaga agar alat tetap hanya memakai standard library bila memungkinkan.