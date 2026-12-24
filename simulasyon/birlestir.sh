#!/usr/bin/env bash
# Parçaları ve sesi tek mp4 yapar: birlestir.sh PARCA_KLASORU SES.wav CIKTI.mp4 [kbit/sn]
set -euo pipefail; D=$1; A=$2; O=$3; B=${4:-3000}; L=$D/liste.txt
ls "$D"/p-?????.mp4 | sort | sed "s|.*/|file '|;s|$|'|" > "$L"
X="-c:v libx264 -preset slow -b:v ${B}k -maxrate $((B*4))k -bufsize $((B*6))k -x264-params aq-mode=3:aq-strength=0.9:deblock=-1,-1:keyint=96 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709"
ffmpeg -v error -y -f concat -i "$L" $X -pass 1 -passlogfile "$D/gecis" -an -f null /dev/null
ffmpeg -v error -y -f concat -i "$L" -i "$A" $X -pass 2 -passlogfile "$D/gecis" -c:a aac -b:a 224k -ar 48000 -movflags +faststart -shortest "$O"
