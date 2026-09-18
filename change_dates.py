#!/usr/bin/env python3
"""
change_dates.py

Changes the date/time of photos and videos. Useful when your camera had the wrong date set.

Supported formats:
    Standard Images: .jpg, .jpeg, .tiff, .tif, .png, .bmp, .webp, .gif
    RAW Images:      .nef (Nikon), .cr2/.cr3 (Canon), .arw (Sony), .dng, .raf (Fuji),
                     .orf (Olympus), .pef (Pentax), .rw2 (Panasonic), .sr2 (Sony),
                     .x3f (Sigma), .kdc (Kodak), .mos, .iiq, .3fr (Hasselblad),
                     .erf (Epson), .mef, .raw, .rwl (Leica)
    Videos:          .mp4, .mov, .avi, .mkv, .m4v, .mts, .m2ts, .3gp, .flv,
                     .wmv, .mpg, .mpeg, .dv, .webm

How it works:
    - Photos (JPEG/TIFF/PNG): Updates EXIF DateTimeOriginal, DateTimeDigitized, and DateTime
    - RAW files: Tries EXIF update, falls back to file modification time
    - Videos: Updates file modification time (and reads creation_time metadata if available)

Usage:
    python change_dates.py /path/to/photos \\
        --from-date 2022/08/01 --from-time "7:36 PM" \\
        --to-date 2026/09/16 --to-time "9:36 AM"

    python change_dates.py /path/to/photos \\
        --from-date 2022/08/01 --from-time "7:36 PM" \\
        --to-date 2026/09/16 --to-time "9:36 AM" \\
        --dry-run

Dependencies:
    pip install Pillow piexif
"""
import argparse
import os
import sys
import textwrap
from datetime import datetime
from pathlib import Path

from PIL import Image

from common import (
    ALL_EXTENSIONS,
    IMG_EXTENSIONS,
    RAW_EXTENSIONS,
    VID_EXTENSIONS,
    get_date_from_file,
    get_date_from_video,
)


def update_image_exif(image_path, offset, dry_run=False):
    try:
        import piexif
    except ImportError:
        print("    ERROR: piexif library not installed. Run: pip install piexif")
        return False

    try:
        img = Image.open(image_path)

        try:
            exif_dict = piexif.load(img.info.get("exif", b""))
        except Exception:
            exif_dict = {"0th": {}, "1st": {}, "Exif": {}, "GPS": {}, "Interop": {}}

        date_tags = [
            ("Exif", piexif.ExifIFD.DateTimeOriginal),
            ("Exif", piexif.ExifIFD.DateTimeDigitized),
            ("0th", piexif.ImageIFD.DateTime),
        ]

        updated = False
        changes = []

        for ifd, tag in date_tags:
            if tag in exif_dict.get(ifd, {}):
                old_value = (
                    exif_dict[ifd][tag].decode("utf-8")
                    if isinstance(exif_dict[ifd][tag], bytes)
                    else exif_dict[ifd][tag]
                )
                try:
                    old_date = datetime.strptime(old_value, "%Y:%m:%d %H:%M:%S")
                    new_date = old_date + offset
                    new_value = new_date.strftime("%Y:%m:%d %H:%M:%S")

                    exif_dict[ifd][tag] = new_value.encode("utf-8")
                    changes.append(f"    {ifd}.{tag}: {old_value} -> {new_value}")
                    updated = True
                except Exception:
                    pass

        if changes:
            for change in changes:
                print(change)

        if not updated:
            print(f"    No date tags found")
            return False

        if dry_run:
            img.close()
            return True

        exif_bytes = piexif.dump(exif_dict)
        img.save(image_path, exif=exif_bytes)
        img.close()

        return True

    except Exception as e:
        print(f"    ERROR: {e}")
        return False


def update_video_metadata(video_path, offset, dry_run=False):
    try:
        old_date = get_date_from_video(video_path)
        if old_date:
            date_source = "metadata creation_time"
        else:
            old_date = get_date_from_file(video_path)
            if not old_date:
                print("    ERROR: could not determine video date")
                return False
            date_source = "file modification time"

        new_date = old_date + offset
        print(f"    {date_source}: {old_date} -> {new_date}")

        if dry_run:
            return True

        new_timestamp = new_date.timestamp()
        os.utime(video_path, (new_timestamp, new_timestamp))

        return True

    except Exception as e:
        print(f"    ERROR: {e}")
        return False


def update_file_modification_time(file_path, offset, dry_run=False):
    try:
        old_date = get_date_from_file(file_path)
        if not old_date:
            print("    ERROR: could not read file modification time")
            return False

        new_date = old_date + offset

        print(f"    File modification time: {old_date} -> {new_date}")

        if dry_run:
            return True

        new_timestamp = new_date.timestamp()
        os.utime(file_path, (new_timestamp, new_timestamp))

        return True

    except Exception as e:
        print(f"    ERROR: {e}")
        return False


def process_file(file_path, offset, dry_run=False):
    ext = file_path.suffix.lower()

    if ext in IMG_EXTENSIONS:
        return update_image_exif(str(file_path), offset, dry_run)
    elif ext in RAW_EXTENSIONS:
        success = update_image_exif(str(file_path), offset, dry_run)
        if not success:
            print(f"    Trying file modification time for RAW...")
            return update_file_modification_time(file_path, offset, dry_run)
        return success
    elif ext in VID_EXTENSIONS:
        return update_video_metadata(file_path, offset, dry_run)
    else:
        return update_file_modification_time(file_path, offset, dry_run)


def parse_datetime(date_str, time_str):
    datetime_str = f"{date_str} {time_str}"
    formats = [
        "%Y/%m/%d %I:%M %p",
        "%Y-%m-%d %I:%M %p",
        "%Y/%m/%d %H:%M",
        "%Y-%m-%d %H:%M",
        "%Y/%m/%d %I:%M%p",
        "%Y-%m-%d %I:%M%p",
        "%Y/%m/%d %I.%M %p",
        "%Y-%m-%d %I.%M %p",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(datetime_str, fmt)
        except ValueError:
            continue
    raise ValueError(f"Could not parse datetime: {datetime_str}")


def process_folder(folder_path, old_datetime, new_datetime, dry_run=False):
    folder = Path(folder_path)

    if not folder.exists():
        print(f"Error: Folder does not exist: {folder_path}")
        return

    offset = new_datetime - old_datetime
    print(f"\nDate offset: {offset}")
    print(f"  Old datetime: {old_datetime}")
    print(f"  New datetime: {new_datetime}")
    days = offset.days
    hours = offset.seconds // 3600
    minutes = (offset.seconds // 60) % 60
    if offset.total_seconds() < 0:
        print(f"  Difference: -{abs(days)} days, {hours} hours, {minutes} minutes")
    else:
        print(f"  Difference: +{days} days, {hours} hours, {minutes} minutes")
    print()

    files = [
        f
        for f in folder.rglob("*")
        if f.is_file() and f.suffix.lower() in ALL_EXTENSIONS
    ]

    print(f"Found {len(files)} media files:")
    image_count = sum(1 for f in files if f.suffix.lower() in IMG_EXTENSIONS)
    raw_count = sum(1 for f in files if f.suffix.lower() in RAW_EXTENSIONS)
    video_count = sum(1 for f in files if f.suffix.lower() in VID_EXTENSIONS)
    if image_count:
        print(f"  - Standard images: {image_count}")
    if raw_count:
        print(f"  - RAW images: {raw_count}")
    if video_count:
        print(f"  - Videos: {video_count}")
    print()

    stats = {"total": 0, "updated": 0, "skipped": 0, "errors": 0}

    for file_path in files:
        stats["total"] += 1
        print(f"[{stats['total']}/{len(files)}] {file_path}")

        if process_file(file_path, offset, dry_run):
            stats["updated"] += 1
        else:
            stats["skipped"] += 1

    print(f"\n{'='*50}")
    print("Summary:")
    print(f"  Total files: {stats['total']}")
    print(f"  Updated: {stats['updated']}")
    print(f"  Skipped (no dates): {stats['skipped']}")
    print(f"  Errors: {stats['errors']}")
    if dry_run:
        print("\n  *** This was a DRY RUN - no files were actually modified ***")


def main():
    epilog = textwrap.dedent(
        """\
        Examples:
          Fix photos where camera was set to 2022/08/01 7:36 PM
          but should be 2026/09/16 9:36 AM:
            python change_dates.py /path/to/photos \\
                --from-date 2022/08/01 --from-time "7:36 PM" \\
                --to-date 2026/09/16 --to-time "9:36 AM"

          Preview changes without modifying files:
            python change_dates.py /path/to/photos \\
                --from-date 2022/08/01 --from-time "7:36 PM" \\
                --to-date 2026/09/16 --to-time "9:36 AM" \\
                --dry-run

        Accepted formats:
          Dates: 2022/08/01 or 2022-08-01
          Times: 7:36 PM, 19:36, 7.36 PM

        Safety:
          Always use --dry-run first to preview changes.
          This script only modifies files; it never deletes originals.
    """
    )

    parser = argparse.ArgumentParser(
        description=(
            "Change EXIF date/time of photos and videos by applying a calculated offset. "
            "Useful when your camera had the wrong date/time set. "
            "Supports JPEG, PNG, TIFF, many RAW formats, and common video files."
        ),
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("folder", help="Folder containing photos and videos")
    parser.add_argument(
        "--from-date", required=True, help="Original incorrect date (e.g., 2022/08/01)"
    )
    parser.add_argument(
        "--from-time",
        required=True,
        help="Original incorrect time (e.g., '7:36 PM' or 19:36)",
    )
    parser.add_argument(
        "--to-date", required=True, help="Correct date (e.g., 2026/09/16)"
    )
    parser.add_argument(
        "--to-time", required=True, help="Correct time (e.g., '9:36 AM' or 09:36)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be done without modifying files",
    )

    args = parser.parse_args()

    try:
        old_datetime = parse_datetime(args.from_date, args.from_time)
        new_datetime = parse_datetime(args.to_date, args.to_time)
    except ValueError as e:
        print(f"Error: {e}")
        sys.exit(1)

    print(f"Photo/Video Date Changer")
    print(f"Folder: {args.folder}")
    if args.dry_run:
        print("Mode: DRY RUN (no files will be modified)")
    print("=" * 50)

    process_folder(args.folder, old_datetime, new_datetime, args.dry_run)


if __name__ == "__main__":
    main()
