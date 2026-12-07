#!/bin/bash
# usage: finish.sh NAME "Final name"
n=$1; out="/home/claude/build/$2.mp4"
bash mix.sh /mnt/user-data/uploads/HoppySeries/ep_$n/${n}_raw.mp4 /home/claude/build/$n "$out" || exit 1
ffprobe -v error -show_entries format=duration -of csv=p=0 "$out"
rm -rf sheet_$n; mkdir sheet_$n
ffmpeg -v error -y -i "$out" -vf "fps=2,scale=150:-1" sheet_$n/f_%03d.png
ffmpeg -v error -y -framerate 1 -i sheet_$n/f_%03d.png -vf "tile=11x6" -frames:v 1 sheet_$n.png
# music floor per 5 s block
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$out")
python3 - "$out" "$D" <<'PY'
import subprocess,sys,numpy as np
o=sys.argv[1]
raw=subprocess.run(["ffmpeg","-v","error","-i",o,"-ac","1","-ar","8000","-f","s16le","-"],capture_output=True).stdout
a=np.frombuffer(raw,dtype=np.int16).astype(float)/32768
res=[]
for i in range(0,len(a),40000):
    b=a[i:i+40000]
    if len(b)<8000: break
    w=[np.sqrt((b[j:j+800]**2).mean()) for j in range(0,len(b)-800,800)]
    res.append(round(20*np.log10(max(min(w),1e-9)),1))
print("floor dB per 5s",res)
PY
