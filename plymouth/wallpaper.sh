#!/bin/bash
# Build the animated Hyprland wallpaper from the matrix glyph rain loop, on the
# design system's secondary background instead of the black of the boot theme.
#
# Usage: ./wallpaper.sh
#
# Output, in .config/hypr/backgrounds/ (SUPER + F1 to F3 switch between them):
#   1.mp4  glyph rain, no box
#   2.mp4  Laika heart monitor, Soviet glyph rain, 14.4s loop
#   3.mp4  glyph rain and scrolling log
#
# Each video is one loop of the 560x560 frames. switch-bg.sh has mpv keep the
# frames in memory and repeat them, show them 1.5x bigger and fill the rest of
# the screen with the background color, so the size of the screen doesn't
# matter here.

set -e

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="$REPO_ROOT/.config/hypr/backgrounds"
STYLES=(rain rainlaika rainlog)  # 1.mp4, 2.mp4, 3.mp4

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "=== Rendering the frames ==="
python3 "$REPO_ROOT/plymouth/generate.py" "$TMP" "${STYLES[@]}" matrix wallpaper

for n in "${!STYLES[@]}"; do
    out="$OUT_DIR/$((n + 1)).mp4"
    echo "=== Building the video for ${STYLES[n]} ==="
    # kept in RGB (libx264rgb) instead of the usual YUV: going to YUV and back
    # turns the #1c1c24 background into a slightly different color, which
    # shows as a box against the color mpv fills the rest of the screen with
    ffmpeg -y -loglevel error -framerate 25 \
        -i "$TMP/sunburst-${STYLES[n]}-matrix-wallpaper/loop-%d.png" \
        -vf format=rgb24 -c:v libx264rgb -crf 18 "$out"
    echo "Saved $out"
done
