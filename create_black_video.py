#!/usr/bin/env python3
"""Create a 20-minute black video with silent audio using FFmpeg.

Usage:
    python create_black_video.py [OUTPUT]

The output defaults to ``black_screen_20min.mp4`` in the current directory.
FFmpeg must be installed and available in PATH.
"""

import argparse
import shlex
import shutil
import subprocess
import sys
from pathlib import Path


DURATION_SECONDS = 20 * 60


def main():
    parser = argparse.ArgumentParser(
        description="Create a 20-minute black video with silent audio."
    )
    parser.add_argument(
        "output",
        type=Path,
        nargs="?",
        default=Path("black_screen_20min.mp4"),
        help="Output video file (default: black_screen_20min.mp4).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show the FFmpeg command without creating the output file.",
    )
    args = parser.parse_args()

    if args.output.parent != Path(".") and not args.output.parent.is_dir():
        parser.error(f"output directory does not exist: {args.output.parent}")

    ffmpeg_path = shutil.which("ffmpeg")

    if ffmpeg_path is None:
        parser.error("ffmpeg was not found in PATH.")

    command = [
        ffmpeg_path,
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=black:s=1920x1080:r=30",
        "-f",
        "lavfi",
        "-i",
        "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-t",
        str(DURATION_SECONDS),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "mpeg4",
        "-b:v",
        "100k",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "128k",
        "-movflags",
        "+faststart",
        str(args.output),
    ]

    if args.dry_run:
        print("Would run:")
        print(shlex.join(command))
        return 0

    try:
        result = subprocess.run(command, check=False)
    except OSError as exc:
        print(f"Could not start FFmpeg: {exc}", file=sys.stderr)
        return 1

    if result.returncode != 0:
        return result.returncode

    print(f"Created: {args.output}")
    print("Duration: 20 minutes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
