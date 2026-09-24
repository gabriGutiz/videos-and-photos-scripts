#!/usr/bin/env python3
"""Download one YouTube video with yt-dlp.

Usage:
    python download_youtube.py YOUTUBE_URL [OUTPUT_DIRECTORY]

Examples:
    python download_youtube.py "https://www.youtube.com/watch?v=VIDEO_ID"
    python download_youtube.py --cookies-from-browser firefox URL
    python download_youtube.py --cookies cookies.txt URL downloads/

Dependencies:
    Install yt-dlp in the active environment and make sure ffmpeg is in PATH:

        python -m pip install yt-dlp

Cookie options:
    Use --cookies-from-browser when the video requires your browser session.
    Supported browser names commonly include firefox, chrome, chromium, edge,
    and brave. Alternatively, use --cookies with an exported Netscape-format
    cookie file. These options cannot be used together.

Output:
    The script downloads one video, does not expand playlists, selects the
    best available video and audio, and writes a merged MP4 file named from
    the video title and ID.
"""

import argparse
import shutil
import sys
from pathlib import Path

import yt_dlp


def build_parser():
    parser = argparse.ArgumentParser(
        description="Download one YouTube video as an MP4 file."
    )
    parser.add_argument("url", help="YouTube video URL.")
    parser.add_argument(
        "output_directory",
        nargs="?",
        default=".",
        help="Existing directory for the downloaded video (default: current directory).",
    )
    parser.add_argument(
        "--cookies-from-browser",
        metavar="BROWSER",
        help=(
            "Read cookies from a browser, for example firefox, chrome, "
            "chromium, edge, or brave."
        ),
    )
    parser.add_argument(
        "--cookies",
        metavar="FILE",
        help="Read cookies from an exported Netscape-format cookie file.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show the planned download without contacting YouTube.",
    )
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if args.cookies_from_browser and args.cookies:
        parser.error("--cookies-from-browser and --cookies cannot be used together.")

    output_directory = Path(args.output_directory)

    if not output_directory.is_dir():
        parser.error(f"output directory does not exist: {output_directory}")

    if args.cookies:
        cookie_file = Path(args.cookies)

        if not cookie_file.is_file():
            parser.error(f"cookie file does not exist: {cookie_file}")

    if shutil.which("ffmpeg") is None:
        parser.error("ffmpeg was not found in PATH.")

    options = {
        "noplaylist": True,
        "format": "bestvideo*+bestaudio/best",
        "merge_output_format": "mp4",
        "restrictfilenames": True,
        "outtmpl": str(output_directory / "%(title)s [%(id)s].%(ext)s"),
    }

    if args.cookies_from_browser:
        options["cookiesfrombrowser"] = (args.cookies_from_browser,)
    elif args.cookies:
        options["cookiefile"] = str(args.cookies)

    if args.dry_run:
        print(f"Would download: {args.url}")
        print(f"Output template: {options['outtmpl']}")
        return 0

    try:
        with yt_dlp.YoutubeDL(options) as downloader:
            return downloader.download([args.url])
    except yt_dlp.utils.DownloadError as exc:
        print(f"yt-dlp failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
