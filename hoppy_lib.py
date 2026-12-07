
import bpy, math, os
O = bpy.data.objects; R = math.radians
EXP = {
 "neutral":  dict(lid=0.40, brow_z=0.0,   brow=(3, 3),     corner=0.008, open=1.0, teeth=False, tilt=(0, 0, 0),   pupil=(0, 0)),
 "hopeful":  dict(lid=0.20, brow_z=0.03,  brow=(3, 3),     corner=0.022, open=1.6, teeth=False,  tilt=(-3, 3, 0),  pupil=(0, 0.008)),
 "panic":    dict(lid=0.03, brow_z=0.04,  brow=(-14, -14), corner=None,  open=3.0, teeth=False, tilt=(-5, 0, 0),  pupil=(0, 0)),
 "scheming": dict(lid=0.70, brow_z=-0.01, brow=(12, -6),   corner=0.016, open=1.0, teeth=False, tilt=(3, -5, 0),  pupil=(0.022, 0)),
 "tired":    dict(lid=1.0,  brow_z=-0.005,brow=(-10, -10), corner=-0.004,open=1.0, teeth=False, tilt=(6, 0, 0),   pupil=(0, -0.01)),
 "side_eye": dict(lid=0.55, brow_z=0.0,   brow=(8, 8),     corner=0.0,   open=1.0, teeth=False, tilt=(0, 0, 0),   pupil=(0.028, 0)),
}
def _z0(o, key="z0"):
    if key not in o: o[key] = o.location.z
    return o[key]
def nico(expr="neutral", turn=14):
    e = EXP[expr]
    for s, sd in ((-1, "L"), (1, "R")):
        O[f"Nico_lid_pivot_{sd}"].scale = (1, 1, max(e["lid"], 0.02))
        b = O[f"Nico_brow_{sd}"]; b.rotation_euler = (0, R(e["brow"][0 if sd == "L" else 1] * s), 0); b.location.z = _z0(b) + e["brow_z"]
        c = O[f"Nico_mouth_corner_{sd}"]; show = e["corner"] is not None and e["corner"] > 0.012
        c.hide_render = c.hide_viewport = not show; c.location.z = _z0(c) + (e["corner"] or 0)
        p = O[f"Nico_pupil_{sd}"]
        if "x0" not in p: p["x0"] = p.location.x
        p.location.x = p["x0"] + e["pupil"][0]; p.location.z = _z0(p) + e["pupil"][1]
    O["Nico_mouth"].scale = (0.8 if e["open"] > 2 else 1, 1, e["open"])
    O["Nico_teeth"].hide_render = O["Nico_teeth"].hide_viewport = not e["teeth"]
    t = e["tilt"]; O["Nico_head_pivot"].rotation_euler = (R(t[0]), R(t[1]), R(turn + t[2]))
ARMS = {"rest": ((0, -6, 0), (0, 0, 0)), "hands": ((-35, -38, 0), (-118, 0, 0)), "up": ((0, -148, 0), (-25, 0, 0)), "shrug": ((-15, -30, 0), (-100, 0, 0)),
        "point": ((-75, 0, 0), (-10, 0, 0)), "facepalm": ((-100, 30, 0), (-125, 0, 0)), "head": ((0, -120, 0), (-120, 0, 0))}
def arms(left="rest", right="rest"):
    for sd, s, pose in (("L", -1, left), ("R", 1, right)):
        a, b = ARMS[pose]
        O[f"Nico_shoulder_{sd}"].rotation_euler = (R(a[0]), R(a[1] * s), R(a[2] * s)); O[f"Nico_elbow_{sd}"].rotation_euler = (R(b[0]), 0, 0)
HEXP = {"calm": dict(lid=0.02, earL=-6, earR=30, mouth=1.9, smile=False, visor=0),
        "deadpan": dict(lid=0.28, earL=-6, earR=30, mouth=2.4, smile=False, visor=0),
        "droop": dict(lid=0.25, earL=-80, earR=85, mouth=1.5, smile=False, visor=0),
        "happy": dict(lid=0.02, earL=-3, earR=5, mouth=1.9, smile=True, visor=0),
        "hide": dict(lid=0.9, earL=-60, earR=65, mouth=1.2, smile=False, visor=-0.05)}
def hoppy(expr="calm"):
    e = HEXP[expr]
    for sd in "LR":
        O[f"Hoppy_lid_pivot_{sd}"].scale.z = max(e["lid"], 0.02); O[f"Hoppy_lid_{sd}"].hide_render = O[f"Hoppy_lid_{sd}"].hide_viewport = e["lid"] < 0.05
        sm = O[f"Hoppy_smile_{sd}"]; sm.hide_render = sm.hide_viewport = not e["smile"]
    O["Hoppy_ear_pivot_L"].rotation_euler = (0, R(e["earL"]), 0); O["Hoppy_ear_pivot_R"].rotation_euler = (R(-10), R(e["earR"]), 0)
    O["Hoppy_mouth"].scale = (e["mouth"], 1, 1.5)
    for n in ("Hoppy_visor_band", "Hoppy_visor_brim"):
        v = O[n]; v.location.z = _z0(v) + e["visor"]
def receipt(amount=0.0): O["Hoppy_receipt_pivot"].scale = (1, 1, max(amount, 0.001))
def variant(v):
    for cn in ("SetA", "SetB", "SetC"):
        if cn in bpy.data.collections:
            for o in bpy.data.collections[cn].objects: o.hide_render = o.hide_viewport = (cn != "Set" + v)
    O["S_desk"].hide_render = O["S_desk"].hide_viewport = (v == "A")
    O["A_hoppy_pad"].hide_render = O["A_hoppy_pad"].hide_viewport = (v != "A")
    O["L_hoppy_glow"].hide_render = (v != "A")
    h = O["Hoppy_root"]
    if v == "A": h.location = (1.0, -0.30, 0.40); h.rotation_euler = (0, 0, R(-12))
    else:        h.location = (1.0, -0.42, 0.10); h.rotation_euler = (0, 0, R(-12))
    O["L_hoppy_glow"].location = (h.location.x, h.location.y - 0.05, h.location.z - 0.12)
    O["L_hoppy_key"].location = (h.location.x - 0.7, h.location.y - 1.4, h.location.z + 0.95)
    O["L_hoppy_fill"].location = (h.location.x + 1.0, h.location.y - 0.5, h.location.z + 0.2)
def shot(cam): bpy.context.scene.camera = O[cam]
def rend(name, pct=50):
    r = bpy.context.scene.render; r.resolution_percentage = pct
    r.filepath = os.path.expanduser(f"~/HoppySeries/renders/{name}.png"); bpy.ops.render.render(write_still=True)

def hoppy_cam():
    bpy.context.view_layer.update(); p = O["Hoppy_head"].matrix_world.translation
    O["Cam_hoppy"].location = (p.x + 0.30, p.y - 0.95, p.z - 0.10); O["Cam_hoppy_tgt"].location = (p.x, p.y, p.z - 0.06)
