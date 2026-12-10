#!/usr/bin/env python3
"""
organize_by_date.py

Copies standard images, RAW images, and videos from a source folder (e.g., SD card)
to a destination folder (e.g., SSD), organized by date in a `year/month/day` folder
structure.

Features:
    - Organizes files by date: year/month/day/
    - Extracts original date from photo EXIF data when available
    - Reads creation_time metadata from videos when available
    - Falls back to file modification time for other files
    - Handles duplicate files (renames with counter)
    - Dry-run mode to preview changes
    - Preserves file metadata during copy

Usage:
    python organize_by_date.py /path/to/sd_card /path/to/ssd/Photos
    python organize_by_date.py /media/user/SD_CARD /mnt/ssd/Photos --dry-run

Dependencies:
    pip install Pillow
"""
import argparse
import os
import shutil
import textwrap
from datetime import datetime
from pathlib import Path

from PIL import Image
from PIL.ExifTags import TAGS

from common import (
    ALL_EXTENSIONS,
    VID_EXTENSIONS,
    get_date_from_file,
    get_date_from_video,
)


def get_date_from_exif(file_path):
    try:
        with Image.open(file_path) as img:
            exif = img._getexif()
            if exif:
                for tag_id, value in exif.items():
                    tag = TAGS.get(tag_id, tag_id)
                    if tag == "DateTimeOriginal":
                        return datetime.strptime(value, "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass
    return None


def get_file_date(file_path):
    ext = Path(file_path).suffix.lower()
    if ext in VID_EXTENSIONS:
        date = get_date_from_video(file_path)
        if date:
            return date
    date = get_date_from_exif(file_path)
    if date:
        return date
    return get_date_from_file(file_path)


def format_date_path(date):
    return f"{date.year}/{date.month:02d}/{date.day:02d}"


def copy_file(src, dst, dry_run=False):
    if os.path.exists(dst):
        base, ext = os.path.splitext(dst)
        counter = 1
        while os.path.exists(dst):
            dst = f"{base}_{counter:03d}{ext}"
            counter += 1

    if dry_run:
        print(f"  [DRY-RUN] Would copy: {src} -> {dst}")
        return True

    try:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
        print(f"  Copied: {src} -> {dst}")
        return True
    except Exception as e:
        print(f"  ERROR copying {src}: {e}")
        return False


def process_files(source, destination, dry_run=False):
    source_path = Path(source)
    destination_path = Path(destination)

    if not source_path.exists():
        print(f"Error: Source path does not exist: {source}")
        return

    stats = {"total": 0, "copied": 0, "skipped": 0, "errors": 0}

    print(f"Scanning {source}...")
    files = [
        f
        for f in source_path.rglob("*")
        if f.is_file() and f.suffix.lower() in ALL_EXTENSIONS
    ]
    print(f"Found {len(files)} media files\n")

    for file_path in files:
        stats["total"] += 1

        file_date = get_file_date(str(file_path))

        if not file_date:
            print(f"  WARNING: Could not determine date for {file_path}")
            stats["errors"] += 1
            continue

        date_folder = format_date_path(file_date)
        relative_path = file_path.relative_to(source_path)
        dest_file = destination_path / date_folder / relative_path.name

        if copy_file(str(file_path), str(dest_file), dry_run):
            stats["copied"] += 1
        else:
            stats["errors"] += 1

    print(f"\n{'='*50}")
    print("Summary:")
    print(f"  Total files: {stats['total']}")
    print(f"  Copied: {stats['copied']}")
    print(f"  Skipped (duplicates): {stats['skipped']}")
    print(f"  Errors: {stats['errors']}")
    if dry_run:
        print("\n  *** This was a DRY RUN - no files were actually copied ***")


def main():
    epilog = textwrap.dedent(
        """\
        Examples:
          Organize photos and videos from an SD card to an SSD:
            python organize_by_date.py /media/user/SD_CARD /mnt/ssd/Photos

          Preview what would be copied without making changes:
            python organize_by_date.py /media/user/SD_CARD /mnt/ssd/Photos --dry-run

        Safety:
          Always use --dry-run first to preview changes.
          This script only copies files; it never deletes originals.
    """
    )

    parser = argparse.ArgumentParser(
        description=(
            "Copy and organize photos and videos by date (year/month/day). "
            "Extracts dates from photo EXIF and video metadata when available, "
            "and falls back to file modification time for other files. "
            "Duplicate files are automatically renamed."
        ),
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("source", help="Source directory (e.g., /media/user/SD_CARD)")
    parser.add_argument(
        "destination", help="Destination directory (e.g., /mnt/ssd/Photos)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without actually copying",
    )

    args = parser.parse_args()

    print(f"Photo & Video Organizer")
    print(f"Source: {args.source}")
    print(f"Destination: {args.destination}")
    if args.dry_run:
        print("Mode: DRY RUN (no files will be copied)")
    print("=" * 50 + "\n")

    process_files(args.source, args.destination, args.dry_run)


if __name__ == "__main__":
    main()
