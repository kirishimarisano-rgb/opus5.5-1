# render several cameras from the saved .blend
import bpy,sys,os,time
from mathutils import Vector
R=os.path.dirname(os.path.abspath(__file__)); spp,scale=int(sys.argv[1]),int(sys.argv[2])
bpy.ops.wm.open_mainfile(filepath=R+"/warehouse.blend"); sc=bpy.context.scene; cam=sc.camera; cd=cam.data; sc.cycles.samples=spp; sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=2560,1440,scale
for o in bpy.data.objects:
    if o.name.startswith("fill"): o.data.energy=9; o.data.color=(1.,.93,.85)
def em(n,c,v):
    b=next(q for q in bpy.data.materials[n].node_tree.nodes if q.type=="BSDF_PRINCIPLED"); b.inputs["Emission Color"].default_value=(*c,1); b.inputs["Emission Strength"].default_value=v
em("day",(1.,.76,.52),7.); em("led",(.90,.96,1.),66.)
if "sun" not in bpy.data.objects:   # low sun through the half-open dock door
    l=bpy.data.lights.new("sun","SUN"); l.energy=4.6; l.angle=.012; l.color=(1.,.72,.45); so=bpy.data.objects.new("sun",l); sc.collection.objects.link(so)
    so.rotation_euler=Vector((.055,-1.,-.115)).to_track_quat("-Z","Y").to_euler()
    for o in bpy.data.objects:      # let it pass the glowing door card
        if o.type=="MESH" and o.data.materials and o.data.materials[0].name=="day": o.visible_shadow=False
    w=[o for o in bpy.data.objects if o.type=="MESH" and o.data.materials and o.data.materials[0].name=="wall" and abs(o.location.y-12.2)<.05][0]; w.visible_shadow=False
sc.view_settings.look="AgX - High Contrast"
for o in list(bpy.data.objects):
    if o.name.startswith("fall_bl") and abs((o.matrix_world.to_3x3()@Vector((0,0,1))).normalized().z)<.55: bpy.data.objects.remove(o)
if os.environ.get("RESAVE"): bpy.ops.wm.save_as_mainfile(filepath=R+"/warehouse_final.blend",compress=True)
for spec in sys.argv[3:]:
    n,v=spec.split("="); v=[float(q) for q in v.split(",")]; p,t,l,fo,fs,ex=Vector(v[0:3]),Vector(v[3:6]),v[6],Vector(v[7:10]),v[10],v[11]
    cam.location=p; cam.rotation_euler=(t-p).to_track_quat("-Z","Y").to_euler(); cd.lens=l; cd.dof.focus_distance=(fo-p).dot((t-p).normalized()); cd.dof.aperture_fstop=fs; sc.view_settings.exposure=ex
    if os.environ.get("BORDER"):
        q=[float(z) for z in os.environ["BORDER"].split(",")]; sc.render.use_border=sc.render.use_crop_to_border=True; sc.render.border_min_x,sc.render.border_max_x,sc.render.border_min_y,sc.render.border_max_y=q
    sc.render.filepath=R+"/"+n+".png"; t0=time.time(); bpy.ops.render.render(write_still=True); print(n,round(time.time()-t0,1),flush=True)
