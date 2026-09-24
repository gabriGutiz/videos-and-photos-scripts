#!/usr/bin/env bash

set -e

echo "Installing Python dependencies..."
pip install -r requirements.txt

echo ""
echo "Checking for ffmpeg (optional, for better video metadata support)..."
if command -v ffmpeg &> /dev/null; then
    echo "ffmpeg is already installed."
else
    echo "ffmpeg is not installed. Please install ffmpeg manually for full video support."
fi

echo ""
echo "Setup complete."
