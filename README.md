# Hoppy series

Working files for the Hoppy animated series (Instagram account askhoppy, made for Hopscotch Labs). The full procedure lives in the Notion page "Hoppy production playbook". This repo is the storage that cloud runs read from and write to.

## Layout

The layout mirrors the `~/HoppySeries` folder the engine expects. A cloud run links it there with `ln -sfn /path/to/hoppy-series ~/HoppySeries`.

- `hoppy_set_v16.blend` the scene (Blender 5.3). The engine text block saved inside it is old. Always run the engine and library from the `.py` files here.
- `hoppy_lib.py` character library. `hoppy_ep.py` episode engine.
- `NAME_cfg.json` one config per episode. `audio/` the voice takes each config points at.
- `brand/` logo images the scene uses.
- `pipeline/render.py` cloud render. `pipeline/build.py` voice track and caption frames. `pipeline/mix.sh` captions, voice and music onto the video. `pad_long.wav` music bed. `Inter-SemiBold.otf` caption font.
- `final/` finished episodes. `captions/` caption text per episode.

## Cloud render (tested Dec 7, 2026)

1. `pip install bpy==5.3.0` (about 430 MB). No GPU is needed, it renders in software.
2. `python3 pipeline/render.py NAME 0 2` renders every second frame of episode NAME at 540 by 960, 4 samples, no motion blur, into `/home/claude/cloud/NAME/`. It skips frames that already exist, so a stopped run resumes.
3. About 13 seconds a frame on 2 cores. A 27 second episode (318 frames at 12 a second) took 67 minutes. Two processes in parallel gave no speedup.
4. Assemble with `ffmpeg -framerate 12 -pattern_type glob -i 'f_*.png' -vf "scale=720:1280:flags=lanczos,fps=24" -c:v libx264 -crf 15 -pix_fmt yuv420p raw.mp4`, then run `build.py` and `mix.sh` as the playbook describes.

Full quality (720 by 1280, 32 samples, motion blur) takes about 88 seconds a frame in the cloud and is not usable there.
