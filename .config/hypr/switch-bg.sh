#!/bin/bash

# Background script: plays <number>.mp4 in a loop with mpvpaper
# Usage: switch-bg.sh [number]
#   without a number it plays the last one picked (1 the first time)

BG_DIR="$HOME/.config/hypr/backgrounds"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/hypr/background"

BG_NUM="${1:-$(cat "$STATE" 2>/dev/null)}"
[ -f "$BG_DIR/${BG_NUM}.mp4" ] || BG_NUM=1
VIDEO="$BG_DIR/${BG_NUM}.mp4"

mkdir -p "$(dirname "$STATE")"
echo "$BG_NUM" > "$STATE"

# The video is a single loop. The loop filter keeps its frames in memory and
# repeats them, so mpv never goes back to the start of the file, which would
# hold the last frame a bit too long each time.
# Size: mpv fits the video to the screen height, and video-zoom (log2) brings
# it down to 700/1600 of it, 700px on a 1600px tall screen: the 560px frames
# 1.25x bigger, so the 4px scanlines become 5px with no moire.
# The rest of the screen is the background color, #1c1c24
# (--secondary-background in documentation/design.css) as r/g/b from 0 to 1,
# since mpvpaper drops the "#" form.
FRAMES=$(ffprobe -v error -select_streams v -show_entries stream=nb_frames -of csv=p=0 "$VIDEO")
OPTS="no-audio hwdec=no vf=lavfi=[loop=loop=-1:size=${FRAMES}:start=0]"
OPTS+=" video-zoom=-1.192645 background=color background-color=0.1098/0.1098/0.1412"

pkill -x mpvpaper
# -p pauses the video while windows cover the whole background
setsid -f mpvpaper -p -o "$OPTS" ALL "$VIDEO" >/dev/null 2>&1
