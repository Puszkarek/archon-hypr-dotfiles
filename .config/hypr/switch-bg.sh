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
# it down to 840/1600 of it, 840px on a 1600px tall screen: the 560px frames
# 1.5x bigger, so the 4px scanlines become 6px with no moire.
# The rest of the screen is the background color, #1c1c24
# (--secondary-background in documentation/design.css) as r/g/b from 0 to 1,
# since mpvpaper drops the "#" form. Each is the middle of the step (28.5/255,
# 36.5/255): mpv cuts 28/255 down to 27, which shows as a box around the video.
FRAMES=$(ffprobe -v error -select_streams v -show_entries stream=nb_frames -of csv=p=0 "$VIDEO")
OPTS="no-audio hwdec=no vf=lavfi=[loop=loop=-1:size=${FRAMES}:start=0]"
OPTS+=" video-zoom=-0.929611 background=color background-color=0.1118/0.1118/0.1431"

pkill -x mpvpaper
# -p pauses the video while windows cover the whole background
setsid -f mpvpaper -p -o "$OPTS" ALL "$VIDEO" >/dev/null 2>&1
