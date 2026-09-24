# Image & Video Scripts

A collection of personal scripts for organizing and manipulating photos and videos.

## Scripts

| Script | Description |
|--------|-------------|
| `organize_by_date.py` | Copies standard images, RAW images, and videos to a destination organized by `year/month/day`. |
| `change_dates.py` | Adjusts the date/time of photos and videos when the camera clock was wrong. |
| `download_youtube.py` | Downloads one YouTube video as a merged MP4 using `yt-dlp`. |
| `cut_video.py` | Extracts a section of a video using FFmpeg. |
| `create_black_video.py` | Creates a 20-minute black video with silent audio using FFmpeg. |

## Setup

Run the setup script to install required dependencies:

```bash
./setup.sh
```

> **Safety tip:** Use `--dry-run` first to preview file operations or video
> processing without changing files or contacting YouTube.
