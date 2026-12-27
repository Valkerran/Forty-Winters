#!/bin/sh
# record_hw.sh OUT SECONDS - records the machine's HDMI output through a USB capture stick (MS2109):
# the picture to OUT.mkv (SIZE=1280x720, or 720x576 for the machine's 576p output) and the sound,
# untouched, to OUT.wav. The sound has a big buffer of its own, so that a busy disk loses nothing.
V=/dev/v4l/by-id/usb-MACROSILICON_USB_Video-video-index0
O=${1%.mkv}
arecord -q -D hw:CARD=MS2109 -f S16_LE -c 2 -r 48000 --buffer-time=500000 -d "$2" "$O.wav" 2> "$O.log" &
ffmpeg -hide_banner -loglevel error -nostdin -y \
  -f v4l2 -input_format mjpeg -video_size "${SIZE:-1280x720}" -framerate 50 -i $V \
  -t "$2" -fps_mode passthrough -an -c:v libx264 -preset veryfast -crf 14 "$O.mkv"
wait
cat "$O.log"
