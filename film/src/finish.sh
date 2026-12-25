#!/bin/bash
# join picture and sound, write subtitles. usage: finish.sh out_dir
cd "$(dirname "$0")"; W=${FILM_WORK:-/tmp/claude-0/s/728822231525/scratchpad}; . $W/venv/bin/activate; O=$1; mkdir -p $O
ls $W/frames/?????.mkv | sed "s/.*/file '&'/" > $W/list.txt
python -c "import script; script.srt('$O/blind_spot.en.srt')"
ffmpeg -v error -y -f concat -safe 0 -i $W/list.txt -i $W/audio/mix.wav -map 0:v -map 1:a -c:v libx264 -preset slow -crf ${CRF:-19} -maxrate 12M -bufsize 24M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -movflags +faststart -metadata title="Blind Spot" $O/blind_spot.mp4
ls -la $O
