#!/bin/bash
# usage: mix.sh RAW.mp4 BUILD_DIR OUT.mp4   (BUILD_DIR holds voice.wav, ov/, tl.json from build.py)
D=$(python3 -c "import json,sys;print(json.load(open('$2/tl.json'))['DUR'])")
F=$(python3 -c "print($D-1.85)")
ffmpeg -v error -y -i "$1" -framerate 24 -i "$2/ov/o_%04d.png" -i "$2/voice.wav" -i "$(dirname "$0")/pad_long.wav" -filter_complex "[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v];[3:a]atrim=0:$D,lowpass=f=1800,volume=-25dB,afade=t=in:d=1.5,afade=t=out:st=$F:d=1.8[mu];[2:a][mu]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]" -map "[v]" -map "[a]" -c:v libx264 -crf 18 -c:a aac -b:a 192k -t $D -movflags +faststart "$3"
