#!/usr/bin/env python3
"""
csv-difftool
============

Membandingkan dua file CSV dan melaporkan baris yang ditambah, dihapus,
atau diubah.

Cara pakai singkat:
    python src/diffcsv.py lama.csv baru.csv
    python src/diffcsv.py lama.csv baru.csv --detail --key id

Hanya memakai standard library, sehingga bisa dijalankan di mana saja.

Kode keluar:
    0 -- kedua file identik
    1 -- ada perbedaan
    2 -- terjadi kesalahan
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path


# ---------------------------------------------------------------------------
# Warna
# ---------------------------------------------------------------------------

class Colors:
    """Kode warna ANSI, otomatis dinonaktifkan bila bukan terminal."""

    def __init__(self, enabled: bool) -> None:
        self.enabled = enabled

    def _wrap(self, code: str, text: str) -> str:
        return f"\033[{code}m{text}\033[0m" if self.enabled else text

    def green(self, text: str) -> str:
        return self._wrap("32", text)

    def red(self, text: str) -> str:
        return self._wrap("31", text)

    def yellow(self, text: str) -> str:
        return self._wrap("33", text)

    def bold(self, text: str) -> str:
        return self._wrap("1", text)

    def dim(self, text: str) -> str:
        return self._wrap("2", text)


# ---------------------------------------------------------------------------
# Model hasil
# ---------------------------------------------------------------------------

@dataclass
class RowChange:
    """Satu baris yang berubah, dengan detail per kolom."""

    key: str
    before: dict[str, str]
    after: dict[str, str]
    changed_columns: dict[str, tuple[str, str]] = field(default_factory=dict)


@dataclass
class DiffResult:
    """Hasil lengkap perbandingan dua file."""

    columns: list[str] = field(default_factory=list)
    added: list[dict[str, str]] = field(default_factory=list)
    removed: list[dict[str, str]] = field(default_factory=list)
    changed: list[RowChange] = field(default_factory=list)
    row_count_old: int = 0
    row_count_new: int = 0
    key_name: str | None = None

    @property
    def has_changes(self) -> bool:
        return bool(self.added or self.removed or self.changed)

    @property
    def total_changes(self) -> int:
        return len(self.added) + len(self.removed) + len(self.changed)

    def column_change_counts(self) -> Counter[str]:
        counter: Counter[str] = Counter()
        for change in self.changed:
            for column in change.changed_columns:
                counter[column] += 1
        return counter


class DiffError(Exception):
    """Kesalahan yang bisa dipahami pengguna (bukan bug)."""


# ---------------------------------------------------------------------------
# Pembacaan CSV
# ---------------------------------------------------------------------------

def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Baca CSV, kembalikan (daftar kolom, daftar baris)."""

    if not path.exists():
        raise DiffError(f"File tidak ditemukan: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise DiffError(f"File CSV kosong atau tanpa header: {path}")
        columns = [name.strip() for name in reader.fieldnames]
        rows = [
            {(k or "").strip(): (v or "") for k, v in row.items()}
            for row in reader
        ]
    return columns, rows


def resolve_columns(
    old_columns: list[str], new_columns: list[str]
) -> list[str]:
    """Tentukan kolom yang dibandingkan (irisan kedua file, urut file lama)."""

    old_set = set(old_columns)
    new_set = set(new_columns)
    common = [c for c in old_columns if c in new_set]
    if not common:
        raise DiffError(
            "Kedua file tidak punya kolom yang sama. "
            f"Lama: {', '.join(old_columns) or '(kosong)'} | "
            f"Baru: {', '.join(new_columns) or '(kosong)'}"
        )
    # Peringatkan kolom yang hanya ada di salah satu file (lewat stderr).
    only_old = [c for c in old_columns if c not in new_set]
    only_new = [c for c in new_columns if c not in old_set]
    if only_old:
        print(f"  ! Kolom hanya di file lama: {', '.join(only_old)}", file=sys.stderr)
    if only_new:
        print(f"  ! Kolom hanya di file baru: {', '.join(only_new)}", file=sys.stderr)
    return common


# ---------------------------------------------------------------------------
# Perbandingan
# ---------------------------------------------------------------------------

def _row_signature(row: dict[str, str], columns: list[str]) -> tuple[str, ...]:
    return tuple(row.get(c, "") for c in columns)


def diff_without_key(
    old_rows: list[dict[str, str]],
    new_rows: list[dict[str, str]],
    columns: list[str],
) -> DiffResult:
    """Bandingkan baris utuh (multiset), tanpa kolom kunci.

    Baris identik yang muncul berkali-kali dihitung dengan benar: jika file
    lama punya 3 baris sama dan file baru punya 1, maka 2 dianggap dihapus.
    """

    old_sigs = Counter(_row_signature(r, columns) for r in old_rows)
    new_sigs = Counter(_row_signature(r, columns) for r in new_rows)

    added_signatures = new_sigs - old_sigs
    removed_signatures = old_sigs - new_sigs

    result = DiffResult(
        columns=columns,
        row_count_old=len(old_rows),
        row_count_new=len(new_rows),
    )
    result.added = [
        dict(zip(columns, sig))
        for sig, count in added_signatures.items()
        for _ in range(count)
    ]
    result.removed = [
        dict(zip(columns, sig))
        for sig, count in removed_signatures.items()
        for _ in range(count)
    ]
    return result


def diff_with_key(
    old_rows: list[dict[str, str]],
    new_rows: list[dict[str, str]],
    columns: list[str],
    key: str,
) -> DiffResult:
    """Bandingkan baris berdasarkan kolom kunci unik."""

    if key not in columns:
        raise DiffError(
            f"Kolom kunci '{key}' tidak ada di kedua file. "
            f"Kolom tersedia: {', '.join(columns)}"
        )

    def index_by_key(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
        indexed: dict[str, dict[str, str]] = {}
        duplicates: list[str] = []
        for row in rows:
            value = row.get(key, "")
            if value in indexed:
                duplicates.append(value)
            indexed[value] = row
        if duplicates:
            shown = ", ".join(sorted(set(duplicates))[:5])
            print(
                f"  ! Peringatan: kunci ganda ditemukan ({shown}); "
                "baris terakhir yang dipakai.",
                file=sys.stderr,
            )
        return indexed

    old_index = index_by_key(old_rows)
    new_index = index_by_key(new_rows)

    result = DiffResult(
        columns=columns,
        row_count_old=len(old_rows),
        row_count_new=len(new_rows),
        key_name=key,
    )

    for key_value, row in new_index.items():
        if key_value not in old_index:
            result.added.append(row)

    for key_value, row in old_index.items():
        if key_value not in new_index:
            result.removed.append(row)
            continue
        new_row = new_index[key_value]
        changes: dict[str, tuple[str, str]] = {}
        for column in columns:
            if column == key:
                continue
            old_value = row.get(column, "")
            new_value = new_row.get(column, "")
            if old_value != new_value:
                changes[column] = (old_value, new_value)
        if changes:
            result.changed.append(
                RowChange(
                    key=key_value,
                    before=row,
                    after=new_row,
                    changed_columns=changes,
                )
            )

    return result


# ---------------------------------------------------------------------------
# Keluaran
# ---------------------------------------------------------------------------

def _format_row(row: dict[str, str], columns: list[str]) -> str:
    return "{" + ", ".join(f"{c}: {row.get(c, '')}" for c in columns) + "}"


def print_summary(
    result: DiffResult,
    old_path: Path,
    new_path: Path,
    colors: Colors,
) -> None:
    line = "=" * 56
    print(line)
    print("  " + colors.bold("PERBANDINGAN CSV"))
    print(line)
    print(f"  File lama : {old_path.name} ({result.row_count_old} baris)")
    print(f"  File baru : {new_path.name} ({result.row_count_new} baris)")
    if result.key_name:
        print(f"  Kolom kunci: {result.key_name}")
    print()

    print(f"  {colors.green('Ditambah')} : {len(result.added)}")
    print(f"  {colors.red('Dihapus ')} : {len(result.removed)}")
    print(f"  {colors.yellow('Diubah  ')} : {len(result.changed)}")

    counts = result.column_change_counts()
    if counts:
        print()
        print("  Kolom yang paling sering berubah:")
        for column, count in counts.most_common():
            print(f"    - {column}: {count} baris")

    print(line)
    if result.has_changes:
        print(colors.yellow(f"  Ditemukan {result.total_changes} perbedaan."))
    else:
        print(colors.green("  Kedua file identik."))
    print(line)


def print_detail(result: DiffResult, colors: Colors) -> None:
    if result.added:
        print()
        print("  " + colors.green(f"+ Ditambah ({len(result.added)})"))
        for row in result.added:
            print("      " + colors.green(_format_row(row, result.columns)))

    if result.removed:
        print()
        print("  " + colors.red(f"- Dihapus ({len(result.removed)})"))
        for row in result.removed:
            print("      " + colors.red(_format_row(row, result.columns)))

    if result.changed:
        print()
        print("  " + colors.yellow(f"~ Diubah ({len(result.changed)})"))
        for change in result.changed:
            label = f"{result.key_name}={change.key}" if result.key_name else change.key
            print("      " + colors.yellow(label))
            for column, (old_value, new_value) in change.changed_columns.items():
                print(
                    f"          {column}: "
                    + colors.red(old_value)
                    + " -> "
                    + colors.green(new_value)
                )


def print_quiet(result: DiffResult) -> None:
    """Keluaran satu baris, cocok untuk skrip/CI."""
    print(
        f"added={len(result.added)} "
        f"removed={len(result.removed)} "
        f"changed={len(result.changed)}"
    )


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="csv-difftool",
        description="Bandingkan dua file CSV dan laporkan perbedaannya.",
    )
    parser.add_argument("old_csv", type=Path, help="File CSV lama (sebelum).")
    parser.add_argument("new_csv", type=Path, help="File CSV baru (sesudah).")
    parser.add_argument(
        "--key",
        metavar="KOLOM",
        help="Bandingkan berdasarkan kolom kunci unik (mis. id).",
    )
    parser.add_argument(
        "--detail",
        action="store_true",
        help="Tampilkan rincian setiap baris yang berubah.",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Hanya cetak ringkasan satu baris (untuk CI).",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Matikan keluaran berwarna.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    # Warna hanya jika output ke terminal dan tidak dimatikan.
    use_color = sys.stdout.isatty() and not args.no_color
    colors = Colors(use_color)

    try:
        old_columns, old_rows = read_csv(args.old_csv)
        new_columns, new_rows = read_csv(args.new_csv)
        columns = resolve_columns(old_columns, new_columns)

        if args.key:
            result = diff_with_key(old_rows, new_rows, columns, args.key)
        else:
            result = diff_without_key(old_rows, new_rows, columns)
    except DiffError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    if args.quiet:
        print_quiet(result)
    else:
        print_summary(result, args.old_csv, args.new_csv, colors)
        if args.detail:
            print_detail(result, colors)

    return 1 if result.has_changes else 0


if __name__ == "__main__":
    raise SystemExit(main())