#!/usr/bin/env python3
"""Cut a section from a video with FFmpeg.

Usage:
    python cut_video.py INPUT START END OUTPUT

Examples:
    python cut_video.py players.mp4 00:01:30 00:02:15 clip.mp4
    python cut_video.py players.mp4 90 135 clip.mp4

Times may be seconds or HH:MM:SS[.milliseconds]. The default mode re-encodes
the video for accurate cuts and preserves the original audio. Add --copy for
faster stream-copy cutting; that mode cuts at nearby keyframes and may not be
frame-accurate.

Dependency:
    FFmpeg must be installed and available in PATH.
"""

import argparse
import shlex
import shutil
import subprocess
import sys
from pathlib import Path


def parse_time(value):
    """Parse seconds or HH:MM:SS into a non-negative number of seconds."""
    try:
        seconds = float(value)
    except ValueError:
        parts = value.split(":")

        if len(parts) not in (2, 3):
            raise argparse.ArgumentTypeError(
                f"Invalid time '{value}'. Use seconds or HH:MM:SS."
            )

        try:
            if len(parts) == 2:
                hours = 0.0
                minutes, seconds_text = parts
            else:
                hours, minutes, seconds_text = parts

            hours = float(hours)
            minutes = float(minutes)
            seconds_value = float(seconds_text)

            if minutes >= 60 or seconds_value >= 60:
                raise ValueError("minutes and seconds must be less than 60")

            seconds = hours * 3600 + minutes * 60 + seconds_value
        except ValueError as exc:
            raise argparse.ArgumentTypeError(
                f"Invalid time '{value}'. Use seconds or HH:MM:SS."
            ) from exc

    if seconds < 0:
        raise argparse.ArgumentTypeError("Time cannot be negative.")

    return seconds


def main():
    parser = argparse.ArgumentParser(
        description="Cut a section from a video while preserving its audio."
    )
    parser.add_argument("input", type=Path, help="Input video file.")
    parser.add_argument("start", type=parse_time, help="Start time.")
    parser.add_argument("end", type=parse_time, help="End time.")
    parser.add_argument("output", type=Path, help="Output video file.")
    parser.add_argument(
        "--copy",
        action="store_true",
        help="Use fast stream copying instead of accurate re-encoding.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show the FFmpeg command without creating the output file.",
    )
    args = parser.parse_args()

    if not args.input.is_file():
        parser.error(f"input video does not exist: {args.input}")

    if args.end <= args.start:
        parser.error("end time must be greater than start time")

    if args.output.parent != Path(".") and not args.output.parent.is_dir():
        parser.error(f"output directory does not exist: {args.output.parent}")

    ffmpeg_path = shutil.which("ffmpeg")

    if ffmpeg_path is None:
        parser.error("ffmpeg was not found in PATH.")

    duration = args.end - args.start

    command = [
        ffmpeg_path,
        "-y",
        "-ss",
        f"{args.start:.3f}",
        "-i",
        str(args.input),
        "-t",
        f"{duration:.3f}",
        "-map",
        "0:v:0",
        "-map",
        "0:a?",
    ]

    if args.copy:
        command.extend(["-c", "copy"])
    else:
        command.extend(
            [
                "-c:v",
                "mpeg4",
                "-q:v",
                "3",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
            ]
        )

    command.extend(["-movflags", "+faststart", str(args.output)])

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
    print(f"Cut: {args.start:.3f}s to {args.end:.3f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
