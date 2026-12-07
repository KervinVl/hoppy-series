import numpy as np, wave, json, sys, os, math
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image, ImageDraw, ImageFont, ImageFilter
cfg=json.load(open(sys.argv[1])); out=cfg["out"]; os.makedirs(out+"/ov",exist_ok=True)
SR=44100; FPS=24
def rd(p):
    w=wave.open(p); a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float64)/32768
    return a.reshape(-1,w.getnchannels()).mean(1)
src={k:rd(v) for k,v in cfg["src"].items()}
def rms(x):
    e=x[np.abs(x)>0.01]; return np.sqrt((e**2).mean()) if len(e) else 1
# timeline
L=cfg["lines"]; t=0.30; spans=[]; cuts=[0.0]
for i,l in enumerate(L):
    d=l["c1"]-l["c0"]
    if i>0:
        p=L[i-1]; pe=spans[-1][1]
        if p["who"]=="H":            # hold on Hoppy after his line, then cut, then Nico starts
            cut=math.ceil((pe+0.70)*FPS-1e-6)/FPS; t=cut+0.12
        else:
            gap=l.get("gap",0.35); cut=math.ceil((pe+gap/2)*FPS-1e-6)/FPS; t=pe+gap
        cuts.append(cut)
    spans.append((round(t,3),round(t+d,3)))
DUR=round(spans[-1][1]+1.1,2); cuts.append(DUR); NF=int(DUR*FPS)
tr={"N":np.zeros(int(DUR*SR)+SR),"H":np.zeros(int(DUR*SR)+SR)}
for l,(a,b) in zip(L,spans):
    s=src[l["src"]][int(l["c0"]*SR):int(l["c1"]*SR)].copy(); f=int(0.012*SR); s[:f]*=np.linspace(0,1,f); s[-f:]*=np.linspace(1,0,f)
    s*=0.1334/rms(s); i=int(a*SR); tr[l["who"]][i:i+len(s)]+=s
mix=(tr["N"]+tr["H"])[:int(DUR*SR)]
k=int(0.006*SR)*2+1; env=sliding_window_view(np.pad(np.abs(mix),k//2,mode='edge'),k).max(1)
g=np.minimum(1.0,0.88/np.maximum(env,1e-9)); ker=np.hanning(k); ker/=ker.sum(); g=np.minimum(g,np.convolve(g,ker,'same')); mix*=g
st=np.stack([mix,mix],1); w=wave.open(out+"/voice.wav","w"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st*32767).astype(np.int16).tobytes()); w.close()
def amps(x):
    hop=SR//FPS; e=np.array([np.sqrt((x[i*hop:(i+1)*hop]**2).mean()) for i in range(NF)])
    ref=np.percentile(e[e>0.01],85) if (e>0.01).any() else 1; a=np.clip(e/ref,0,1)
    a[a<0.10]=0; a=np.where(a>0,0.25+0.75*a**0.7,0)
    b=a.copy()                      # keep the mouth open through gaps shorter than 4 frames
    for i in range(1,NF-1):
        if a[i]==0:
            lo=max(0,i-3); hi=min(NF,i+4)
            if a[lo:i].max(initial=0)>0 and a[i+1:hi].max(initial=0)>0: b[i]=0.3
    c=np.convolve(b,[0.25,0.5,0.25],'same'); return [round(float(v),2) for v in c]
NA=amps(tr["N"]); HA=amps(tr["H"])
SH=[];NX=[];HX=[]; ni=0
for i,l in enumerate(L):
    a,b=cuts[i],cuts[i+1]
    if l["who"]=="N":
        SH.append((a,b,l["cam"],"N",l["expr"],"calm",(l.get("arm","rest"),)*2,None))
        if "expr2" in l: NX+=[(a,round(spans[i][0]+l["expr2_at"],2),l["expr"]),(round(spans[i][0]+l["expr2_at"],2),b,l["expr2"])]
        else: NX.append((a,b,l["expr"]))
    else:
        last=i==len(L)-1
        SH.append((a,b,"Cam_two" if last else "Cam_hoppy","H","tired" if last else "panic","droop" if last else "calm",("rest","rest"),None))
        if last: NX.append((a,b,"tired")); HX.append((a,b,"droop"))
        else: HX+=[(a,round(spans[i][1]+0.18,2),"calm"),(round(spans[i][1]+0.18,2),b,"deadpan")]
rc=cfg["receipt"]; r0=spans[rc[0]][0]; r1=spans[rc[1]][0]
head=f'''
import bpy, math, os
O = bpy.data.objects; R = math.radians
lib = bpy.app.driver_namespace["lib"]
FPS = 24; DUR = {DUR}; NF = int(DUR * FPS); SET = 'C'
NA = {NA}
HA = {HA}
NX = {NX}
HX = {HX}
SHOTS = [
'''+"".join(f" {s},\n" for s in SH)+f''']
TURN = {{"Cam_low": -14, "Cam_med": 6}}
R0 = {r0}; R1 = {r1}
'''
open(out+"/head.txt","w").write(head)
W,H=720,1280; cap=ImageFont.truetype(next(p for p in ["/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"Inter-SemiBold.otf")] if __import__("os").path.exists(p)),36); cache={}
def card(s):
    if s in cache: return cache[s]
    sh=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(sh); tx=Image.new("RGBA",(W,H),(0,0,0,0)); d2=ImageDraw.Draw(tx)
    lines=s.split("\n"); y=int(H*0.205)-len(lines)*23
    for ln in lines:
        w_=d.textlength(ln,font=cap); x=(W-w_)/2
        d.text((x+1,y+3),ln,font=cap,fill=(0,0,0,230)); d2.text((x,y),ln,font=cap,fill=(255,255,255,255)); y+=47
    sh=sh.filter(ImageFilter.GaussianBlur(5)); o=Image.alpha_composite(Image.alpha_composite(Image.alpha_composite(sh,sh),sh),tx); cache[s]=o; return o
blank=Image.new("RGBA",(W,H),(0,0,0,0)); CAPS=[]
for l,(a,b) in zip(L,spans):   # cap is a string, or a list of [offset_seconds, text] pieces for long lines
    c=l["cap"]
    if isinstance(c,str): CAPS.append((a,b+0.15,c))
    else:
        for j,(o,tx_) in enumerate(c): CAPS.append((a+o,(a+c[j+1][0]) if j+1<len(c) else b+0.15,tx_))
for f in range(NF):
    tt=f/FPS; im=blank
    for a,b,s in CAPS:
        if a<=tt<b: im=card(s)
    im.save(f"{out}/ov/o_{f:04d}.png")
json.dump({"DUR":DUR,"NF":NF,"spans":spans,"cuts":cuts},open(out+"/tl.json","w"))
print("DUR",DUR,"NF",NF,"cuts",cuts); print("N open frac while speaking", round(np.mean(np.array(NA)>0.2),2))
