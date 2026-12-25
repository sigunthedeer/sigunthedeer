# Blind Spot

A short film (5:48, English) that uses the viewer's own eyes as evidence. Every image is computed: there is no camera, no actor and no room.

`blind_spot.en.srt` holds the English subtitles. The video itself is not kept in the repository because of its size (93 MB).

## The parts that are real

- **The room.** Seven things change during the first minute (chair, books, plant, rug, painting, clock, window) and someone arrives. The clock's ticking fades out with the clock.
- **The fog.** The red light and the man are 0.6 frame widths apart, so with the left eye closed he falls on the right eye's blind spot at roughly 1.8 to 2.7 screen widths from the screen.
- **The last shot.** The room is back as it was, except for one thing the film never mentions.

The simulation argument itself is a story, not a proof.

## How it is made

| File | What it does |
| --- | --- |
| `src/script.py` | narration, and the clock everything else runs on |
| `src/room.py`, `src/nested.py`, `src/bl.py` | the scenes, rendered with Blender's Cycles from Python |
| `src/film.py`, `src/look.py` | every frame as a function of time, and the film look |
| `src/audio.py`, `src/voice.py`, `src/sfx.py` | sound design; narration and some effects from ElevenLabs |
| `src/plates.sh`, `src/render.sh`, `src/finish.sh` | scene renders, frames, final encode |

Python 3.13 with `bpy numpy scipy scikit-image opencv-python-headless OpenEXR soundfile pillow`, plus ffmpeg. Set `FILM_WORK` to a working folder and `ELEVENLABS_API_KEY` for the voice. No key is stored here.
