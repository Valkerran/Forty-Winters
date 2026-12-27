#!/bin/bash
# record_video.sh OUT [SECONDS] - one complete pass of the show from the real machine, for a video:
# the capture stick's own MJPEG pictures, copied untouched, to OUT.mkv and the sound to OUT.wav.
#
# - The show is started after the HDMI mode is set: changing the mode while it runs stretches the picture.
# - 576p gives back the C64's pixels best; the stick passes only 30 pictures a second at 1080p.
# - 60 fps catches each of the machine's 50 pictures; every sixth is a repeat (video_from_hw.py drops them).
# - The stick's default contrast and saturation clip bright colours; 0/128/128 is true to the palette.
# Needs the REU data in the machine already (run_hw.py). Nothing may talk to the machine while this runs.
O=${1%.mkv}; N=${2:-440}; V=/dev/v4l/by-id/usb-MACROSILICON_USB_Video-video-index0; cd "$(dirname "$0")/.."
go() { python3 - "$1" <<'E'
import sys,time; sys.path.insert(0,"tools")
from u64 import U64,DEMO
u=U64()
if sys.argv[1]=="set": u.reset(); time.sleep(1); u.set("U64 Specific Settings","HDMI Scan Resolution","SD (480p/576p)"); u.apply(DEMO)
else: u.run_prg(open("build/forty-winters.prg","rb").read())
E
}
go set; sleep 3
trap 'v4l2-ctl -d $V -c brightness=-11 -c contrast=148 -c saturation=180' EXIT      # the stick's own defaults again
v4l2-ctl -d $V -c brightness=0 -c contrast=128 -c saturation=128
arecord -q -D hw:CARD=MS2109 -f S16_LE -c 2 -r 48000 --buffer-time=500000 -d "$N" "$O.wav" 2> "$O.log" &
ffmpeg -hide_banner -loglevel error -nostdin -y -f v4l2 -input_format mjpeg -video_size 720x576 -framerate 60 \
  -i $V -t "$N" -an -c copy "$O.mkv" 2>> "$O.log" &
sleep 3
# both must be running before the show starts, otherwise the take is worthless
if [ "$(jobs -r | wc -l)" != 2 ] || [ -s "$O.log" ] || [ "$(stat -c %s "$O.mkv")" -lt 1000000 ]; then cat "$O.log"; echo "capture did not start"; kill $(jobs -p); exit 1; fi
go run; wait
cat "$O.log"; ls -la "$O".mkv "$O".wav
