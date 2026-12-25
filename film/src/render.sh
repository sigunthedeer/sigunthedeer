#!/bin/bash
# picture: 4 workers over short chunks -> joined; then sound; then the final encode.
# usage: render.sh [first_frame last_frame]   (finished chunks are kept; delete frames/ to start over)
cd "$(dirname "$0")"; export FILM_WORK=${FILM_WORK:-$(cd .. && pwd)/work}; W=$FILM_WORK; [ -f $W/venv/bin/activate ] && . $W/venv/bin/activate; mkdir -p $W/frames
N=$(python -c "import film; print(film.TOTAL)"); C=96; A=${1:-0}; B=${2:-$N}
seq $((A/C*C)) $C $((B-1)) | xargs -P 4 -I{} bash -c 'f='$W'/frames/$(printf %05d {}).mkv; [ -f $f ] || { python film.py range {} $(({}+'$C')) ${f%.mkv}.part.mkv && mv ${f%.mkv}.part.mkv $f || echo "FAILED {}"; }'
echo "chunks: $(ls $W/frames/*.mkv | grep -vc part) of $(( (N+C-1)/C ))"
