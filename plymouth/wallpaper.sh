#!/bin/bash
# Build the animated Hyprland wallpaper from the matrix glyph rain loop, on the
# design system's secondary background instead of the black of the boot theme.
#
# Usage: ./wallpaper.sh [WIDTHxHEIGHT]
#   default size: the first monitor's resolution, from hyprctl
#
# Output, in .config/hypr/backgrounds/ (SUPER + F1 to F3 switch between them):
#   1.mp4  glyph rain, no box
#   2.mp4  glyph rain and heartbeat line
#   3.mp4  glyph rain and scrolling log

set -e

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SIZE="${1:-$(hyprctl monitors -j | jq -r '.[0] | "\(.width)x\(.height)"')}"
BG_COLOR="0x1c1c24"  # WALLPAPER_BG in generate.py
OUT_DIR="$REPO_ROOT/.config/hypr/backgrounds"
STYLES=(rain rainpulse rainlog)  # 1.mp4, 2.mp4, 3.mp4

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "=== Rendering the frames ==="
python3 "$REPO_ROOT/plymouth/generate.py" "$TMP" "${STYLES[@]}" matrix wallpaper

for n in "${!STYLES[@]}"; do
    out="$OUT_DIR/$((n + 1)).mp4"
    echo "=== Building the ${SIZE} video for ${STYLES[n]} ==="
    # the frames are 560x560, so the rest of the screen is filled with the same
    # color, centered like the boot animation
    ffmpeg -y -loglevel error -framerate 25 \
        -i "$TMP/sunburst-${STYLES[n]}-matrix-wallpaper/loop-%d.png" \
        -vf "pad=${SIZE/x/:}:(ow-iw)/2:(oh-ih)/2:color=${BG_COLOR}" \
        -c:v libx264 -pix_fmt yuv420p -crf 18 "$out"
    echo "Saved $out"
done
