#!/bin/bash
S=$(cd "$(dirname "$0")" && pwd); export FILM_WORK=${FILM_WORK:-$S/../work}; mkdir -p $FILM_WORK/hq; cd $FILM_WORK; [ -f venv/bin/activate ] && . venv/bin/activate
r(){ [ -f hq/$1.exr ] || { python $S/$2 hq/tmp_$1.exr "${@:3}" >hq/$1.log 2>&1 && mv hq/tmp_$1.exr hq/$1.exr; echo "$(date +%H:%M:%S) $1"; }; }
R="--samples 80"
r s0 room.py --state 0 $R
r s7m room.py --state 7 --man $R
r s7 room.py --state 7 $R
for i in 1 2 3 4 5 6; do r s$i room.py --state $i $R; done
r door1 room.py --state 7 --man --cam door $R
r door0 room.py --state 7 --man --cam door --lamp 0 $R
r s7m_dark room.py --state 7 --man --lamp 0 $R
r s0_dark room.py --state 0 --lamp 0 $R
r s0_clay room.py --state 0 --clay $R
r s0_clay_dark room.py --state 0 --clay --lamp 0 $R
for l in 0 1 2 3 4 5; do
 r n${l} nested.py --level $l --samples 56; r n${l}m nested.py --level $l --matte
 r n${l}t nested.py --level $l --tight --samples 56; r n${l}tm nested.py --level $l --tight --matte
done
python $S/wires.py >hq/wires.log 2>&1
echo ALL DONE
