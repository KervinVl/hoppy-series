# usage: python3 render.py NAME START STEP   (renders frames START, START+STEP, ... of episode NAME, skipping ones already done)
import bpy, os, json, sys, time
name=sys.argv[1]; start=int(sys.argv[2]); step=int(sys.argv[3])
P=os.path.expanduser("~/HoppySeries/")
out=f"/home/claude/cloud/{name}/"; os.makedirs(out,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=P+"hoppy_set_v16.blend")
for im in bpy.data.images:
    fp=im.filepath or ""
    if "HoppySeries" in fp:
        im.filepath=P+fp.split("HoppySeries/")[1]
        try: im.reload()
        except Exception: pass
D=bpy.app.driver_namespace
ln={}; exec(open(P+"hoppy_lib.py").read(), ln); D["lib"]=ln
cfg=json.load(open(P+name+"_cfg.json")); ns={}; exec(open(P+"hoppy_ep.py").read(), ns); G=ns["start"](cfg)
sc=bpy.context.scene; r=sc.render
r.use_motion_blur=False; r.resolution_x=540; r.resolution_y=960; r.resolution_percentage=100; sc.eevee.taa_render_samples=4; sc.eevee.shadow_ray_count=4  # 4 shadow rays per sample removes the shadow grain seen at 1 ray
r.image_settings.file_format='PNG'
open(out+"info.json","w").write(json.dumps({"NF":G["NF"],"DUR":G["DUR"]}))
for f in range(start,G["NF"],step):
    fp=out+"f_%04d.png"%f
    if os.path.exists(fp): continue
    sc.frame_set(f); r.filepath=fp; bpy.ops.render.render(write_still=True)
open(out+f"done_{start}.txt","w").write("ok")
