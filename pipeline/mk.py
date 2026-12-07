import json,subprocess,sys
U='/mnt/user-data/uploads/HoppySeries/'
n=sys.argv[1]; CAP=json.load(open(sys.argv[2]))
for w in "nh":
    subprocess.run(["ffmpeg","-v","error","-y","-i",U+"audio/"+("nico_" if w=="n" else "hoppy_")+n+".mp3","-ar","44100","-ac","1",f"{n}_{w}.wav"],check=True)
c=json.load(open(U+n+"_cfg.json")); assert len(c["lines"])==len(CAP)
for l,cp in zip(c["lines"],CAP): l["cap"]=cp
c["out"]=f"/home/claude/build/{n}"; c["src"]={"n":f"/home/claude/build/{n}_n.wav","h":f"/home/claude/build/{n}_h.wav"}
json.dump(c,open(n+".json","w"))
r=subprocess.run(["python3","build.py",n+".json"],capture_output=True,text=True)
print(n, r.stdout.split("cuts")[0], r.stderr[-300:])
