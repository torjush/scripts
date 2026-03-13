#!/usr/bin/env python3
"""
Organize RAW (and JPEG) photos into YYYY/MM/DD folder hierarchy using EXIF capture date.
Requires: exiftool (brew install exiftool)

Usage:
    python3 organize-photos.py <source_dir> [--dest <dest_dir>] [--copy] [--dry-run]

    source_dir          Directory containing photos to organize
    --dest <dir>        Destination root (default: same as source_dir)
    --copy              Copy files instead of moving them
    --dry-run           Preview what would happen without making changes
"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

RAW_EXTENSIONS = {
    ".dng", ".cr2", ".cr3", ".nef", ".nrw", ".arw", ".srf", ".sr2",
    ".raf", ".orf", ".rw2", ".pef", ".dcs", ".dcr", ".drf", ".k25",
    ".kdc", ".mrw", ".mdc", ".3fr", ".fff", ".iiq", ".cap", ".eip",
    ".rwl", ".x3f", ".srw",
}
PHOTO_EXTENSIONS = RAW_EXTENSIONS | {".jpg", ".jpeg", ".heic", ".tiff", ".tif"}


def get_capture_date(file_path: Path) -> tuple[str, str, str] | None:
    """Return (year, month, day) from EXIF DateTimeOriginal, or None if unavailable."""
    result = subprocess.run(
        ["exiftool", "-j", "-DateTimeOriginal", str(file_path)],
        capture_output=True, text=True
    )
    if result.returncode != 0:
        return None
    try:
        data = json.loads(result.stdout)
        dt_str = data[0].get("DateTimeOriginal")  # e.g. "2025:07:16 13:49:04"
        if not dt_str:
            return None
        date_part = dt_str.split(" ")[0]           # "2025:07:16"
        year, month, day = date_part.split(":")
        return year, month, day
    except (json.JSONDecodeError, IndexError, ValueError, KeyError):
        return None


def organize(source_dir: Path, dest_dir: Path, copy: bool, dry_run: bool) -> None:
    files = [
        f for f in source_dir.rglob("*")
        if f.is_file()
        and not f.name.startswith("._")          # skip macOS resource forks
        and f.suffix.lower() in PHOTO_EXTENSIONS
    ]

    if not files:
        print("No photo files found.")
        return

    skipped = []
    for f in sorted(files):
        date = get_capture_date(f)
        if not date:
            skipped.append(f)
            print(f"  SKIP (no date): {f.name}")
            continue

        year, month, day = date
        target_dir = dest_dir / year / month / day
        target = target_dir / f.name

        action = "COPY" if copy else "MOVE"
        print(f"  {action}: {f.relative_to(source_dir)}  ->  {year}/{month}/{day}/{f.name}")

        if not dry_run:
            target_dir.mkdir(parents=True, exist_ok=True)
            if copy:
                shutil.copy2(f, target)
            else:
                f.rename(target)

    if dry_run:
        print("\n[dry-run] No files were changed.")
    if skipped:
        print(f"\n{len(skipped)} file(s) skipped (no EXIF date): {[s.name for s in skipped]}")


def main():
    parser = argparse.ArgumentParser(description="Organize photos into YYYY/MM/DD folders.")
    parser.add_argument("source", type=Path, help="Source directory")
    parser.add_argument("--dest", type=Path, default=None, help="Destination root (default: source)")
    parser.add_argument("--copy", action="store_true", help="Copy instead of move")
    parser.add_argument("--dry-run", action="store_true", help="Preview without making changes")
    args = parser.parse_args()

    source = args.source.resolve()
    dest = args.dest.resolve() if args.dest else source

    if not source.is_dir():
        print(f"Error: {source} is not a directory.", file=sys.stderr)
        sys.exit(1)

    print(f"Source:  {source}")
    print(f"Dest:    {dest}")
    print(f"Action:  {'copy' if args.copy else 'move'}{' (dry-run)' if args.dry_run else ''}\n")

    organize(source, dest, args.copy, args.dry_run)


if __name__ == "__main__":
    main()
