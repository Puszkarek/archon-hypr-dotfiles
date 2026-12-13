#!/bin/bash

# Background script: plays <number>.mp4 in a loop with mpvpaper
# Usage: switch-bg.sh [number]
#   without a number it plays the last one picked (1 the first time)

BG_DIR="$HOME/.config/hypr/backgrounds"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/hypr/background"

BG_NUM="${1:-$(cat "$STATE" 2>/dev/null)}"
[ -f "$BG_DIR/${BG_NUM}.mp4" ] || BG_NUM=1

mkdir -p "$(dirname "$STATE")"
echo "$BG_NUM" > "$STATE"

pkill -x mpvpaper
# -p pauses the video while windows cover the whole background
setsid -f mpvpaper -p -o "no-audio loop hwdec=auto" ALL "$BG_DIR/${BG_NUM}.mp4" >/dev/null 2>&1
