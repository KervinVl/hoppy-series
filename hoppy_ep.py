
import bpy, math, os, aud, numpy as np
O = bpy.data.objects; R = math.radians
lib = bpy.app.driver_namespace["lib"]
FPS = 24; SET = 'C'
TURN = {"Cam_low": -14, "Cam_med": 6, "Cam_high": 10, "Cam_medR": -8}
# shoulder (x, y, z) and elbow bend, in degrees. y and z flip sign per side.
ARMS = {"rest": ((0, -6, 0), 0), "hands": ((-35, -38, 0), -118), "wide": ((0, -70, 0), -15), "high": ((-35, -60, 0), -120),
        "vup": ((0, -150, 0), -20), "clutch": ((-20, -150, 0), -110), "one": ((-40, -20, 0), -130), "chest": ((-30, 15, 0), -120)}
EARS = {"calm": (-6, 30), "perk": (-3, 5), "flop": (-6, 75), "back": (-38, 55), "droop": (-80, 85)}
HCAM = {"R": (0.30, -0.95), "L": (-0.42, -1.12), "close": (0.20, -0.84), "front": (0.03, -1.04), "wide": (0.48, -1.35)}
EYES = {"normal": ((1, 1), (1, 1), 1, 0), "wide": ((1.1, 1.2), (1.1, 1.2), 1, 0), "squint": ((1.1, 0.4), (1.1, 0.4), 0, 0), "skeptic": ((1.15, 1.15), (0.95, 0.5), 1, 0),
        "dash": ((1.2, 0.17), (1.2, 0.17), 0, 0), "bar": ((1, 0.75), (1, 0.75), 1, 1)}
G = {}
def build(cfg):
    A = os.path.expanduser("~/HoppySeries/audio/"); snd = {}
    for k, f in cfg["src"].items():
        s = aud.Sound(A + f); d = np.array(s.data()); snd[k] = (d.mean(axis=1) if d.ndim > 1 else d, s.specs[0])
    L = cfg["lines"]; t = 0.30; spans = []; cuts = [0.0]
    for i, l in enumerate(L):
        d = l["c1"] - l["c0"]
        if i > 0:
            pe = spans[-1][1]
            if L[i-1]["who"] == "H": cut = math.ceil((pe + 0.70) * FPS - 1e-6) / FPS; t = cut + 0.12
            else: gap = l.get("gap", 0.35); cut = math.ceil((pe + gap / 2) * FPS - 1e-6) / FPS; t = pe + gap
            cuts.append(cut)
        spans.append((round(t, 3), round(t + d, 3)))
    DUR = round(spans[-1][1] + 1.1, 2); cuts.append(DUR); NF = int(DUR * FPS)
    env = {"N": np.zeros(NF), "H": np.zeros(NF)}
    for l, (a, b) in zip(L, spans):
        x, sr = snd[l["src"]]; seg = x[int(l["c0"] * sr):int(l["c1"] * sr)]; hop = sr / FPS
        n = int(len(seg) / hop) + 1
        e = np.array([np.sqrt((seg[int(j*hop):int((j+1)*hop)] ** 2).mean()) if int(j*hop) < len(seg) - 2 else 0.0 for j in range(n)])
        nz = e[e > 0.003]; ref = np.percentile(nz, 85) if len(nz) else 1.0
        v = np.clip(e / ref, 0, 1); v[v < 0.10] = 0; v = np.where(v > 0, 0.25 + 0.75 * v ** 0.7, 0)
        f0 = int(round(a * FPS))
        for j in range(n):
            if 0 <= f0 + j < NF: env[l["who"]][f0 + j] = max(env[l["who"]][f0 + j], v[j])
    def fin(a):
        b = a.copy()
        for i in range(1, NF - 1):
            if a[i] == 0 and a[max(0, i-3):i].max(initial=0) > 0 and a[i+1:min(NF, i+4)].max(initial=0) > 0: b[i] = 0.3
        return np.convolve(b, [0.25, 0.5, 0.25], 'same')
    SH = []; NX = []; HX = []
    for i, l in enumerate(L):
        a, b = cuts[i], cuts[i+1]; last = i == len(L) - 1
        if l["who"] == "N":
            SH.append((a, b, l["cam"], "N", i))
            if "expr2" in l:
                m = round(spans[i][0] + l["expr2_at"], 2); NX += [(a, m, l["expr"]), (m, b, l["expr2"])]
            else: NX.append((a, b, l["expr"]))
        else:
            SH.append((a, b, "Cam_two" if last else "Cam_hoppy", "H", i))
            if last: NX.append((a, b, "tired")); HX.append((a, b, "droop"))
            else:
                m = round(spans[i][1] + 0.18, 2); HX += [(a, m, "calm"), (m, b, "calm" if "eyes2" in l else "deadpan")]
    rc = cfg["receipt"]
    G.update(DUR=DUR, NF=NF, NA=fin(env["N"]), HA=fin(env["H"]), SHOTS=SH, NX=NX, HX=HX, R0=spans[rc[0]][0], R1=spans[rc[1]][0], spans=spans, cuts=cuts, L=L)
    return G
def lerp(a, b, u): return a + (b - a) * max(0.0, min(1.0, u))
def ease(u):
    u = max(0.0, min(1.0, u)); c = 1.4; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
def sm(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def arm_pair(v): return (v, v) if isinstance(v, str) else tuple(v)
def set_arms(pl, pr, pl0, pr0, s):
    for sd, sg, p, p0 in (("L", -1, pl, pl0), ("R", 1, pr, pr0)):
        (a, b), (a0, b0) = ARMS[p], ARMS[p0]
        x = [a0[i] + (a[i] - a0[i]) * s for i in range(3)]; el = b0 + (b - b0) * s
        O[f"Nico_shoulder_{sd}"].rotation_euler = (R(x[0]), R(x[1] * sg), R(x[2] * sg)); O[f"Nico_elbow_{sd}"].rotation_euler = (R(el), 0, 0)
def apply_t(t):
    NF = G["NF"]; f = min(NF - 1, max(0, int(t * FPS)))
    SH = G["SHOTS"]; k = next((i for i, s in enumerate(SH) if s[0] <= t < s[1]), len(SH) - 1)
    st, en, cam, spk, li = SH[k]; l = G["L"][li]; ls, le = G["spans"][li]
    nexp = next((e for a_, b_, e in G["NX"] if a_ <= t < b_), "neutral")
    hexp = next((e for a_, b_, e in G["HX"] if a_ <= t < b_), "calm")
    lib["nico"](nexp, TURN.get(cam, 14)); lib["hoppy"](hexp)
    for n in ("Nico_mouth_corner_L", "Nico_mouth_corner_R", "Nico_teeth", "Hoppy_lid_L", "Hoppy_lid_R", "Hoppy_smile_L", "Hoppy_smile_R"):
        o = O[n]
        if "s0" not in o: o["s0"] = list(o.scale)
        off = o.hide_render or n.startswith("Nico_mouth_corner") or n == "Nico_teeth"
        o.scale = (0, 0, 0) if off else tuple(o["s0"])
        o.hide_render = False; o.hide_viewport = False
    O["Nico_mouth"].scale = (1.12, 1, 1.0 + 3.0 * float(G["NA"][f]))
    O["Hoppy_mouth"].scale = (1.6, 1, 1.5 + 3.3 * float(G["HA"][f]))
    hp = O["Nico_head_pivot"]; e = list(hp.rotation_euler); dz = 0.0
    if spk == "N":
        # gesture: move into the pose at the shot start, optionally change gesture mid-line
        p1 = arm_pair(l.get("arm", "rest")); tilt = l.get("tilt", 0.0); d = 1 if tilt >= 0 else -1
        if "arm2" in l and t >= ls + l["arm2_at"]:
            p2 = arm_pair(l["arm2"]); s2 = ease((t - ls - l["arm2_at"]) / 0.32); set_arms(p2[0], p2[1], p1[0], p1[1], s2)
            tilt = lerp(tilt, l.get("tilt2", -tilt * 0.6), sm((t - ls - l["arm2_at"]) / 0.32)); dz = -0.012 * math.sin(math.pi * min(1.0, (t - ls - l["arm2_at"]) / 0.32))
        else:
            s = ease((t - st) / 0.38) if k > 0 else 1.0; set_arms(p1[0], p1[1], "rest", "rest", s)
            q = 1 - s; e = [e[0] + R(7) * q, e[1], e[2] + R(11 * d) * q]; dz = -0.025 * q
        e[1] += R(tilt)
        # small nods on loud syllables
        e[0] += R(2.2) * float(G["NA"][f])
    else:
        set_arms("rest", "rest", "rest", "rest", 1.0)
    hp.rotation_euler = (e[0] + R(0.4 * math.sin(2 * math.pi * 0.23 * t)), e[1] + R(0.3 * math.sin(2 * math.pi * 0.31 * t)), e[2] + R(0.6 * math.sin(2 * math.pi * 0.17 * t)))
    O["Nico_root"].location.z = dz + 0.002 * math.sin(2 * math.pi * 0.3 * t)
    # hoppy: per shot turn, tilt, ears, a small bounce when he starts talking, and a reaction after the line
    hr = O["Hoppy_root"]; hturn = -12.0; htilt = 0.0; ears = EARS["droop" if hexp == "droop" else "calm"]; hs_ = 1.0
    if spk == "H":
        hturn += l.get("turn", 0.0); htilt = l.get("tilt", 0.0); e1 = EARS[l.get("ears", "calm")]
        if hexp == "droop": e1 = EARS["droop"]
        ears = e1
        if "ears2" in l:
            t2 = ls + l["ears2_at"] if "ears2_at" in l else le + 0.12; u2 = sm((t - t2) / 0.45); e2 = EARS[l["ears2"]]
            ears = (lerp(e1[0], e2[0], u2), lerp(e1[1], e2[1], u2)); htilt = lerp(htilt, l.get("tilt2", htilt), u2)
        ub = (t - ls) / 0.28
        if 0 <= ub < 1: hs_ = 1.0 + 0.07 * math.sin(math.pi * ub)
    ey = "normal"
    if spk == "H" and hexp != "droop":
        ey = l.get("eyes", "normal")
        if "eyes2" in l and t >= (ls + l["eyes2_at"] if "eyes2_at" in l else le + 0.12): ey = l["eyes2"]
    eL, eR, shine, bar = EYES[ey]
    O["Hoppy_eye_L"].scale = (1.3 * eL[0], 1, 1.3 * eL[1]); O["Hoppy_eye_R"].scale = (1.3 * eR[0], 1, 1.3 * eR[1])
    for sd in "LR": O[f"Hoppy_eyeshine_{sd}"].scale = (shine, shine, shine)
    O["Hoppy_browbar"].scale = (5.0, 1, 0.36) if bar else (0, 0, 0)
    hr.rotation_euler = (0, 0, R(hturn)); hr.scale = (1 / math.sqrt(hs_), 1 / math.sqrt(hs_), hs_)
    O["Hoppy_ear_pivot_L"].rotation_euler = (0, R(ears[0]), 0); O["Hoppy_ear_pivot_R"].rotation_euler = (R(-10), R(ears[1]), 0)
    O["Hoppy_head_pivot"].rotation_euler = (R(-3.0 * float(G["HA"][f])), R(htilt + 0.6 * math.sin(2 * math.pi * 0.4 * t)), R(1.2 * math.sin(2 * math.pi * 0.27 * t)))
    if (t % 2.9) < 0.13 and nexp != "panic":
        for sd in "LR": O[f"Nico_lid_pivot_{sd}"].scale = (1, 1, 1.0)
    if ((t + 1.2) % 3.4) < 0.13 and hexp != "hide":
        for sd in "LR": O[f"Hoppy_lid_pivot_{sd}"].scale.z = 0.95; O[f"Hoppy_lid_{sd}"].scale = tuple(O[f"Hoppy_lid_{sd}"]["s0"])
    lib["receipt"](0.05 if t < G["R0"] else lerp(0.05, 0.60, (t - G["R0"]) / max(0.5, G["R1"] + 0.9 - G["R0"])))
    c = O[cam]; tg = O[cam + "_tgt"]; u = (t - st) / (en - st); b = c["base"]
    if cam == "Cam_hoppy":
        hx, hy, hz = G["HP"]; v = HCAM[l.get("hcam", "R")]; b = (hx + v[0], hy + v[1], hz - 0.22)
    c.location = tuple(b[i] + (tg.location[i] - b[i]) * 0.05 * u for i in range(3))
def apply(f): apply_t(f / FPS)
def handler(scene, *a): apply_t((scene.frame_current + scene.frame_subframe) / FPS)
def setup():
    scn = bpy.context.scene
    lib["variant"](SET); lib["hoppy_cam"]()
    for cn in ("Cam_cu", "Cam_hoppy", "Cam_two"):
        if "base" in O[cn]: del O[cn]["base"]
    O["Cam_cu"].location = (0.50, -2.05, 0.66); O["Cam_two"].location = (0.50, -4.3, 0.50)
    for cn in ("Cam_cu", "Cam_hoppy", "Cam_two"):
        if "base" not in O[cn]: O[cn]["base"] = list(O[cn].location)
    scn.render.fps = FPS; scn.frame_start = 0; scn.frame_end = G['NF'] - 1
    for m in list(scn.timeline_markers): scn.timeline_markers.remove(m)
    for i, s in enumerate(G['SHOTS']):
        m = scn.timeline_markers.new(f"S{i}", frame=int(round(s[0] * FPS))); m.camera = O[s[2]]
    hs = bpy.app.handlers.frame_change_pre
    for h in list(hs):
        if getattr(h, "__name__", "") == "handler": hs.remove(h)
    hs.append(handler)


def mkcam(name, loc, tgt, lens=50, fstop=2.8):
    if name in O: c = O[name]; t = O[name + "_tgt"]
    else:
        src = O["Cam_cu"]; c = src.copy(); c.data = src.data.copy(); c.name = name
        t = O["Cam_cu_tgt"].copy(); t.name = name + "_tgt"
        for o in (c, t): O["Cam_cu"].users_collection[0].objects.link(o)
        for k in c.constraints:
            if k.type == 'TRACK_TO': k.target = t
    c.location = loc; t.location = tgt; c.data.lens = lens; c.data.dof.aperture_fstop = fstop; c["base"] = list(loc)
def tune():
    if "Hoppy_browbar" not in O:
        b = O["Hoppy_eye_L"].copy(); b.name = "Hoppy_browbar"; O["Hoppy_eye_L"].users_collection[0].objects.link(b)
        b.location = (0.0, -0.139, 0.447); b.scale = (0, 0, 0)
    c = O["Cam_hoppy"]; tg = O["Cam_hoppy_tgt"]
    O["Hoppy_root"].rotation_euler = (0, 0, R(-12)); O["Hoppy_root"].scale = (1, 1, 1); bpy.context.view_layer.update()
    p = O["Hoppy_head"].matrix_world.translation; G["HP"] = (p.x, p.y, p.z)
    tg.location = (p.x, p.y, p.z - 0.01)
    for k in c.constraints:
        if k.type == 'TRACK_TO': k.use_target_z = True
    tg.rotation_euler = (0, R(5), 0)
def start(cfg):
    r = bpy.context.scene.render; r.use_motion_blur = True; r.motion_blur_shutter = 0.5; r.motion_blur_position = 'START'
    build(cfg)
    mkcam("Cam_low", (-0.58, -2.55, 0.30), (0.02, 0.0, 0.90)); mkcam("Cam_med", (0.28, -2.6, 0.50), (0.02, 0.0, 0.76), 50, 4.0); mkcam("Cam_high", (0.50, -2.15, 1.45), (0.02, 0.0, 0.80)); mkcam("Cam_medR", (-0.38, -2.5, 0.62), (0.02, 0.0, 0.78), 50, 4.0)
    setup(); tune(); return G
