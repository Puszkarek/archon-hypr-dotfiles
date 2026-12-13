#!/bin/bash

# Background script: plays <number>.mp4 in a loop with mpvpaper
# Usage: switch-bg.sh [number]

BG_DIR="$HOME/.config/hypr/backgrounds"
BG_NUM="${1:-1}"

pkill -x mpvpaper
# -p pauses the video while windows cover the whole background
setsid -f mpvpaper -p -o "no-audio loop hwdec=auto" ALL "$BG_DIR/${BG_NUM}.mp4" >/dev/null 2>&1
