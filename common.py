#!/usr/bin/env python3
"""Common helpers and constants for photo/video scripts."""

import os
import subprocess
from datetime import datetime

IMG_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".tiff",
    ".tif",
    ".png",
    ".bmp",
    ".webp",
    ".gif",
}
RAW_EXTENSIONS = {
    ".nef",
    ".cr2",
    ".cr3",
    ".arw",
    ".dng",
    ".raf",
    ".orf",
    ".pef",
    ".rw2",
    ".sr2",
    ".x3f",
    ".kdc",
    ".mos",
    ".iiq",
    ".3fr",
    ".erf",
    ".mef",
    ".raw",
    ".rwl",
}
VID_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".avi",
    ".mkv",
    ".m4v",
    ".mts",
    ".m2ts",
    ".3gp",
    ".flv",
    ".wmv",
    ".mpg",
    ".mpeg",
    ".dv",
    ".webm",
}

ALL_EXTENSIONS = IMG_EXTENSIONS | RAW_EXTENSIONS | VID_EXTENSIONS


def get_date_from_file(file_path):
    """Return the file modification time as a datetime, or None on error."""
    try:
        timestamp = os.path.getmtime(file_path)
        return datetime.fromtimestamp(timestamp)
    except Exception:
        return None


def get_date_from_video(file_path):
    """Return the creation_time from video metadata using ffprobe, or None."""
    try:
        result = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format_tags=creation_time",
                "-of",
                "default=noprint_wrappers=1:nokey=1",
                str(file_path),
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode == 0 and result.stdout.strip():
            date_str = result.stdout.strip()
            return datetime.fromisoformat(date_str.replace("Z", "+00:00")).replace(
                tzinfo=None
            )
    except Exception:
        pass
    return None
