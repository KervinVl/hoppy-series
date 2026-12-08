# Renders one shard of an episode's frames. Settings come from requests/current.json, shard from env SHARD / NSHARDS.
import bpy, os, json, time
ROOT=os.path.expanduser("~/HoppySeries/")
req=json.load(open(ROOT+"requests/current.json"))
name=req["name"]; step=int(req.get("step",2)); shard=int(os.environ.get("SHARD",0)); n=int(os.environ.get("NSHARDS",1))
out=os.environ.get("OUT","/tmp/frames/"); os.makedirs(out,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=ROOT+"hoppy_set_v16.blend")
for im in bpy.data.images:
    fp=im.filepath or ""
    if "HoppySeries" in fp:
        im.filepath=ROOT+fp.split("HoppySeries/")[1]
        try: im.reload()
        except Exception: pass
D=bpy.app.driver_namespace
ln={}; exec(open(ROOT+"hoppy_lib.py").read(), ln); D["lib"]=ln
cfg=json.load(open(ROOT+name+"_cfg.json")); ns={}; exec(open(ROOT+"hoppy_ep.py").read(), ns); G=ns["start"](cfg)
sc=bpy.context.scene; r=sc.render
r.use_motion_blur=bool(req.get("blur",False)); r.resolution_x=int(req.get("w",540)); r.resolution_y=int(req.get("h",960)); r.resolution_percentage=100
sc.eevee.taa_render_samples=int(req.get("samples",4)); sc.eevee.shadow_ray_count=int(req.get("rays",4))
r.image_settings.file_format='PNG'
frames=[f for i,f in enumerate(range(0,G["NF"],step)) if i % n == shard]
t0=time.time()
for f in frames:
    sc.frame_set(f); r.filepath=out+"f_%04d.png"%f; bpy.ops.render.render(write_still=True)
dt=time.time()-t0
json.dump({"shard":shard,"frames":len(frames),"seconds":round(dt,1),"per_frame":round(dt/max(1,len(frames)),2),"NF":G["NF"],"DUR":G["DUR"]},open(out+"timing_%02d.json"%shard,"w"))
print("SHARD",shard,"frames",len(frames),"s/frame",round(dt/max(1,len(frames)),2))
