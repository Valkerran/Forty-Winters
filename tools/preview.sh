#!/bin/sh
# preview.sh REFERENCE.mkv OUT.mp4 - the show as a video: the emulator's picture (one pass, 21164
# frames) with the offline mix, at the PAL machine's true speed of 50.125 pictures a second
exec nice ffmpeg -hide_banner -loglevel error -nostdin -y -r 985248/19656 -i "$1" -i build/music_sp.wav -frames:v 21164 \
  -vf "crop=352:240:24:16,scale=1408:960:flags=neighbor,format=yuv420p" -c:v libx264 -preset medium -crf 20 -threads 6 -c:a aac -b:a 192k -af "volume=3dB" -movflags +faststart -shortest "$2"
