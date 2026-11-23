"""Test untuk csv-difftool.

Menguji pembacaan CSV, perbandingan (dengan dan tanpa kunci), resolusi kolom,
serta kode keluar CLI.

Jalankan dengan:
    pytest -v
"""

import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "src"
sys.path.insert(0, str(SRC))

import diffcsv  # noqa: E402
from diffcsv import (  # noqa: E402
    DiffError,
    diff_with_key,
    diff_without_key,
    main,
    read_csv,
    resolve_columns,
)

HEADER = "id,nama,kota\n"


def tulis(tmp_path: Path, nama: str, isi: str) -> Path:
    path = tmp_path / nama
    path.write_text(isi, encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# Pembacaan CSV
# ---------------------------------------------------------------------------

class TestReadCsv:
    def test_read_valid(self, tmp_path):
        path = tulis(tmp_path, "a.csv", HEADER + "1,Andi,Jakarta\n")
        columns, rows = read_csv(path)
        assert columns == ["id", "nama", "kota"]
        assert rows == [{"id": "1", "nama": "Andi", "kota": "Jakarta"}]

    def test_missing_file(self, tmp_path):
        with pytest.raises(DiffError, match="tidak ditemukan"):
            read_csv(tmp_path / "tidak_ada.csv")

    def test_empty_file(self, tmp_path):
        path = tulis(tmp_path, "kosong.csv", "")
        with pytest.raises(DiffError, match="kosong atau tanpa header"):
            read_csv(path)

    def test_utf8_bom_dihandle(self, tmp_path):
        path = tmp_path / "bom.csv"
        path.write_text(HEADER + "1,Andi,Jakarta\n", encoding="utf-8-sig")
        columns, _ = read_csv(path)
        assert columns == ["id", "nama", "kota"]

    def test_kolom_dirapikan(self, tmp_path):
        # Nama kolom dipangkas agar cocok antar file, tetapi nilai dibiarkan
        # apa adanya supaya perbedaan data yang nyata tidak tersembunyi.
        path = tulis(tmp_path, "spasi.csv", "id, nama\n1, Andi\n")
        columns, rows = read_csv(path)
        assert columns == ["id", "nama"]
        assert rows[0] == {"id": "1", "nama": " Andi"}


# ---------------------------------------------------------------------------
# Resolusi kolom
# ---------------------------------------------------------------------------

class TestResolveColumns:
    def test_irisan_kolom(self):
        assert resolve_columns(["id", "nama", "umur"], ["id", "nama", "kota"]) == [
            "id",
            "nama",
        ]

    def test_urutan_mengikuti_file_lama(self):
        assert resolve_columns(["a", "b", "c"], ["c", "b", "a"]) == ["a", "b", "c"]

    def test_tanpa_kolom_sama_error(self):
        with pytest.raises(DiffError, match="tidak punya kolom yang sama"):
            resolve_columns(["a"], ["b"])


# ---------------------------------------------------------------------------
# Perbandingan tanpa kunci
# ---------------------------------------------------------------------------

class TestDiffWithoutKey:
    def test_identik(self):
        rows = [{"id": "1", "nama": "A"}]
        result = diff_without_key(rows, rows, ["id", "nama"])
        assert not result.has_changes

    def test_ditambah_dan_dihapus(self):
        old = [{"id": "1", "nama": "A"}]
        new = [{"id": "2", "nama": "B"}]
        result = diff_without_key(old, new, ["id", "nama"])
        assert len(result.added) == 1
        assert len(result.removed) == 1
        assert result.added[0]["id"] == "2"
        assert result.removed[0]["id"] == "1"

    def test_menghitung_baris_ganda(self):
        # File lama punya 3 baris sama, file baru punya 1 -> 2 dianggap dihapus.
        old = [{"id": "1", "nama": "A"}] * 3
        new = [{"id": "1", "nama": "A"}]
        result = diff_without_key(old, new, ["id", "nama"])
        assert len(result.removed) == 2
        assert len(result.added) == 0

    def test_urutan_tidak_penting(self):
        old = [{"id": "1", "nama": "A"}, {"id": "2", "nama": "B"}]
        new = [{"id": "2", "nama": "B"}, {"id": "1", "nama": "A"}]
        result = diff_without_key(old, new, ["id", "nama"])
        assert not result.has_changes


# ---------------------------------------------------------------------------
# Perbandingan dengan kunci
# ---------------------------------------------------------------------------

class TestDiffWithKey:
    def test_deteksi_perubahan_kolom(self):
        old = [{"id": "1", "nama": "A", "umur": "20"}]
        new = [{"id": "1", "nama": "A", "umur": "21"}]
        result = diff_with_key(old, new, ["id", "nama", "umur"], "id")
        assert len(result.changed) == 1
        assert result.changed[0].changed_columns == {"umur": ("20", "21")}

    def test_deteksi_tambah_hapus(self):
        old = [{"id": "1", "nama": "A"}, {"id": "2", "nama": "B"}]
        new = [{"id": "1", "nama": "A"}, {"id": "3", "nama": "C"}]
        result = diff_with_key(old, new, ["id", "nama"], "id")
        assert [r["id"] for r in result.added] == ["3"]
        assert [r["id"] for r in result.removed] == ["2"]

    def test_kunci_tidak_ada_error(self):
        with pytest.raises(DiffError, match="Kolom kunci"):
            diff_with_key([], [], ["id", "nama"], "xyz")

    def test_kolom_kunci_sendiri_tidak_dihitung_berubah(self):
        old = [{"id": "1", "nama": "A"}]
        new = [{"id": "1", "nama": "A"}]
        result = diff_with_key(old, new, ["id", "nama"], "id")
        assert not result.changed

    def test_perubahan_banyak_kolom(self):
        old = [{"id": "1", "nama": "A", "kota": "X"}]
        new = [{"id": "1", "nama": "B", "kota": "Y"}]
        result = diff_with_key(old, new, ["id", "nama", "kota"], "id")
        assert result.changed[0].changed_columns == {
            "nama": ("A", "B"),
            "kota": ("X", "Y"),
        }

    def test_ringkasan_perubahan_per_kolom(self):
        old = [
            {"id": "1", "nama": "A", "umur": "20"},
            {"id": "2", "nama": "B", "umur": "30"},
        ]
        new = [
            {"id": "1", "nama": "A", "umur": "21"},
            {"id": "2", "nama": "B", "umur": "31"},
        ]
        result = diff_with_key(old, new, ["id", "nama", "umur"], "id")
        counts = result.column_change_counts()
        assert counts["umur"] == 2
        assert "nama" not in counts


# ---------------------------------------------------------------------------
# CLI (lewat fungsi main, tanpa subprocess)
# ---------------------------------------------------------------------------

class TestCli:
    def _files(self, tmp_path):
        old = tulis(tmp_path, "old.csv", HEADER + "1,Andi,Jakarta\n2,Budi,Bandung\n")
        new = tulis(
            tmp_path, "new.csv", HEADER + "1,Andi,Jakarta\n3,Citra,Surabaya\n"
        )
        return old, new

    def test_kode_keluar_ada_perbedaan(self, tmp_path, capsys):
        old, new = self._files(tmp_path)
        code = main([str(old), str(new), "--key", "id"])
        assert code == 1
        out = capsys.readouterr().out
        assert "PERBANDINGAN CSV" in out

    def test_kode_keluar_identik(self, tmp_path, capsys):
        old = tulis(tmp_path, "a.csv", HEADER + "1,Andi,Jakarta\n")
        code = main([str(old), str(old)])
        assert code == 0
        assert "identik" in capsys.readouterr().out

    def test_kode_keluar_error_file_hilang(self, tmp_path, capsys):
        new = tulis(tmp_path, "a.csv", HEADER + "1,Andi,Jakarta\n")
        code = main([str(tmp_path / "x.csv"), str(new)])
        assert code == 2
        assert "Error" in capsys.readouterr().err

    def test_mode_quiet(self, tmp_path, capsys):
        old, new = self._files(tmp_path)
        code = main([str(old), str(new), "--key", "id", "--quiet"])
        assert code == 1
        out = capsys.readouterr().out.strip()
        assert out == "added=1 removed=1 changed=0"

    def test_mode_detail_menampilkan_changes(self, tmp_path, capsys):
        old = tulis(tmp_path, "o.csv", HEADER + "1,Andi,Jakarta\n")
        new = tulis(tmp_path, "n.csv", HEADER + "1,Andi,Bandung\n")
        main([str(old), str(new), "--key", "id", "--detail"])
        out = capsys.readouterr().out
        assert "Diubah" in out
        assert "Jakarta -> Bandung" in out

    def test_no_color(self, tmp_path, capsys):
        old = tulis(tmp_path, "o.csv", HEADER + "1,A,X\n")
        new = tulis(tmp_path, "n.csv", HEADER + "1,A,Y\n")
        main([str(old), str(new), "--no-color"])
        out = capsys.readouterr().out
        assert "\033[" not in out