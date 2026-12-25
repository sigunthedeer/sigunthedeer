#!/bin/bash
# join picture and sound, write subtitles. usage: finish.sh out_dir
# blind_spot_master.mp4: high bitrate. blind_spot.mp4: under 100 MB, for sharing.
cd "$(dirname "$0")"; export FILM_WORK=${FILM_WORK:-$(cd .. && pwd)/work}; W=$FILM_WORK; [ -f $W/venv/bin/activate ] && . $W/venv/bin/activate; O=$1; mkdir -p $O
ls $W/frames/?????.mkv | sed "s/.*/file '&'/" > $W/list.txt
python -c "import script; script.srt('$O/blind_spot.en.srt')"
IN="-f concat -safe 0 -i $W/list.txt -i $W/audio/mix.wav -map 0:v"; C="-pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709"; A="-map 1:a -c:a aac -movflags +faststart"
ffmpeg -v error -y $IN -vf hqdn3d=1.2:1.0:5:4 -c:v libx264 -preset fast -crf 20 -tune film -maxrate 14M -bufsize 28M -threads 2 $C $A -b:a 320k -metadata title="Blind Spot" $O/blind_spot_master.mp4 &
V="-vf hqdn3d=2:1.5:7:5 -c:v libx264 -preset medium -b:v 1950k -maxrate 9M -bufsize 18M -aq-mode 3 -threads 3 -passlogfile $W/2p"
ffmpeg -v error -y $IN $V $C -pass 1 -an -f null - && ffmpeg -v error -y $IN $V $C -pass 2 $A -b:a 192k -metadata title="Blind Spot" $O/blind_spot.mp4
wait; ls -la $O
