import bpy, bmesh, math, random, json, os, sys
from mathutils import Matrix, Vector, Euler
import argparse
ap=argparse.ArgumentParser(); ap.add_argument("--w",type=int,default=960); ap.add_argument("--h",type=int,default=540); ap.add_argument("--spp",type=int,default=48)
ap.add_argument("--out",default="prev.png"); ap.add_argument("--cam",default="main"); ap.add_argument("--resim",action="store_true"); ap.add_argument("--save",default=""); A=ap.parse_args()
R=os.path.dirname(os.path.abspath(__file__)); TX=R+"/tex/"
random.seed(11); rnd=random.random; U=random.uniform
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; col=sc.collection
L,W,T=.105,.055,.021
# ---------- node helpers
def mat(name):
    m=bpy.data.materials.new(name); 
    try: m.use_nodes=True
    except Exception: pass
    nt=m.node_tree; b=next(n for n in nt.nodes if n.type=="BSDF_PRINCIPLED"); return m,nt,b
def img(nt,f,space="sRGB",ext="REPEAT"):
    n=nt.nodes.new("ShaderNodeTexImage"); n.image=bpy.data.images.load(TX+f,check_existing=True); n.image.colorspace_settings.name=space; n.extension=ext; return n
def N(nt,t,**k):
    n=nt.nodes.new(t)
    for a,v in k.items():
        if a[0]=="_": n.inputs[a[1:].replace("_"," ")].default_value=v
        else: setattr(n,a,v)
    return n
def ramp(nt,src,stops):
    r=N(nt,"ShaderNodeValToRGB"); e=r.color_ramp.elements
    while len(e)<len(stops): e.new(.5)
    for q,(p,c) in zip(e,stops): q.position=p; q.color=(c,c,c,1) if not isinstance(c,tuple) else (*c,1)
    nt.links.new(src,r.inputs[0]); return r.outputs[0]
def mix(nt,fac,a,b,mode="MIX"):
    m=N(nt,"ShaderNodeMix",data_type="RGBA",blend_type=mode)
    for s,v in((0,fac),(6,a),(7,b)):
        if hasattr(v,"links"): nt.links.new(v,m.inputs[s])
        else: m.inputs[s].default_value=v if not isinstance(v,tuple) else (*v,1)
    return m.outputs[2]
def bump(nt,h,b,strength,dist):
    n=N(nt,"ShaderNodeBump",_Strength=strength,_Distance=dist); nt.links.new(h,n.inputs["Height"]); nt.links.new(n.outputs[0],b.inputs["Normal"])
def simple(name,c,rough=.5,metal=0,noise=0):
    m,nt,b=mat(name); b.inputs["Base Color"].default_value=(*c,1); b.inputs["Roughness"].default_value=rough; b.inputs["Metallic"].default_value=metal
    if noise:
        co=N(nt,"ShaderNodeNewGeometry"); n=N(nt,"ShaderNodeTexNoise",_Scale=9.,_Detail=8.,_Roughness=.65); nt.links.new(co.outputs["Position"],n.inputs["Vector"])
        f=ramp(nt,n.outputs[0],[(.42,0.),(.72,1.)]); nt.links.new(mix(nt,f,c,tuple(x*(1-noise)+.05*noise for x in c)),b.inputs["Base Color"]); nt.links.new(ramp(nt,n.outputs[0],[(.3,rough-.12),(.7,rough+.18)]),b.inputs["Roughness"])
    return m
# ---------- materials
def box_mat(f):
    m,nt,b=mat(f); t=img(nt,f+".png"); oi=N(nt,"ShaderNodeObjectInfo"); g=N(nt,"ShaderNodeNewGeometry")
    v=ramp(nt,oi.outputs["Random"],[(0,(.90,.895,.875)),(1,(1.,1.,1.))]); c=mix(nt,1.,t.outputs[0],v,"MULTIPLY")
    # rubbed white paper edges
    n=N(nt,"ShaderNodeTexNoise",_Scale=220.,_Detail=4.); nt.links.new(g.outputs["Position"],n.inputs["Vector"])
    # edge mask from object coords: a point is on an edge when two axes sit within .6 mm of the hull
    oc=N(nt,"ShaderNodeTexCoord"); ab=N(nt,"ShaderNodeVectorMath",operation="ABSOLUTE"); nt.links.new(oc.outputs["Object"],ab.inputs[0]); sp=N(nt,"ShaderNodeSeparateXYZ"); nt.links.new(ab.outputs[0],sp.inputs[0]); acc=None
    for i_,h_ in enumerate((L/2,W/2,T/2)):
        q=N(nt,"ShaderNodeMath",operation="GREATER_THAN"); q.inputs[1].default_value=h_-.0006; nt.links.new(sp.outputs[i_],q.inputs[0])
        if acc is None: acc=q.outputs[0]
        else: ad=N(nt,"ShaderNodeMath",operation="ADD"); nt.links.new(acc,ad.inputs[0]); nt.links.new(q.outputs[0],ad.inputs[1]); acc=ad.outputs[0]
    ed=N(nt,"ShaderNodeMath",operation="GREATER_THAN"); ed.inputs[1].default_value=1.5; nt.links.new(acc,ed.inputs[0])
    mm=N(nt,"ShaderNodeMath",operation="MULTIPLY"); nt.links.new(ed.outputs[0],mm.inputs[0]); nt.links.new(ramp(nt,n.outputs[0],[(.46,0.),(.62,.85)]),mm.inputs[1])
    nt.links.new(mix(nt,mm.outputs[0],c,(.86,.84,.80)),b.inputs["Base Color"])
    b.inputs["Roughness"].default_value=.36; b.inputs["Coat Weight"].default_value=.25; b.inputs["Coat Roughness"].default_value=.18
    tc=N(nt,"ShaderNodeTexCoord"); w=N(nt,"ShaderNodeTexNoise",_Scale=26.,_Detail=2.); a=N(nt,"ShaderNodeVectorMath",operation="ADD"); nt.links.new(tc.outputs["Object"],a.inputs[0]); nt.links.new(oi.outputs["Location"],a.inputs[1]); nt.links.new(a.outputs[0],w.inputs["Vector"]); bump(nt,w.outputs[0],b,.22,.0012); return m
BM=[box_mat("box2"),box_mat("box1")]
def carton_mat(f):
    m,nt,b=mat(f); t=img(nt,f+".png"); oi=N(nt,"ShaderNodeObjectInfo"); nt.links.new(mix(nt,1.,t.outputs[0],ramp(nt,oi.outputs["Random"],[(0,(.80,.78,.75)),(1,(1.05,1.02,1.))]),"MULTIPLY"),b.inputs["Base Color"]); b.inputs["Roughness"].default_value=.82
    tc=N(nt,"ShaderNodeTexCoord"); n=N(nt,"ShaderNodeTexNoise",_Scale=7.,_Detail=5.); nt.links.new(tc.outputs["Object"],n.inputs["Vector"]); bump(nt,n.outputs[0],b,.35,.006); return m
CM=[carton_mat("carton2"),carton_mat("carton1")]; CP=carton_mat("cartonp")
steel=simple("steel",(.40,.44,.47),.42,.0,.35); board=simple("board",(.50,.53,.55),.40,.0,.4); paper=simple("paper",(.83,.81,.77),.8)
tape=simple("tape",(.52,.36,.17),.18); foil=simple("foil",(.80,.81,.83),.26,1.); pill=simple("pill",(.42,.62,.86),.30); wall=simple("wall",(.55,.56,.55),.85,0,.25); dark=simple("dark",(.06,.065,.07),.6); door=simple("door",(.45,.48,.50),.45,.3,.3)
clear,nt,b=mat("clear"); b.inputs["Base Color"].default_value=(.9,.93,.95,1); b.inputs["Roughness"].default_value=.08   # thin PVC film: mostly see-through, glossy at grazing angles
lw=N(nt,"ShaderNodeLayerWeight",_Blend=.35); nt.links.new(ramp(nt,lw.outputs["Facing"],[(0,.10),(1,.62)]),b.inputs["Alpha"])
post,nt,b=mat("post"); t=img(nt,"post.png"); b.inputs["Base Color"].default_value=(.20,.27,.34,1); b.inputs["Roughness"].default_value=.42; nt.links.new(t.outputs["Alpha"],b.inputs["Alpha"])
def imat(f,rough=.5):
    m,nt,b=mat(f); nt.links.new(img(nt,f+".png").outputs[0],b.inputs["Base Color"]); b.inputs["Roughness"].default_value=rough; return m
TAG=[imat("tag%d"%i,.35) for i in range(12)]; SIGN=imat("sign",.35)
def emis(name,c,s):
    m,nt,b=mat(name); b.inputs["Emission Color"].default_value=(*c,1); b.inputs["Emission Strength"].default_value=s; b.inputs["Base Color"].default_value=(0,0,0,1); return m
# floor: worn sealed concrete, joints, cracks, dust, painted line
floor,nt,b=mat("floor"); g=N(nt,"ShaderNodeNewGeometry"); P=g.outputs["Position"]
def nz(s,d=8.,r=.6): n=N(nt,"ShaderNodeTexNoise",_Scale=s,_Detail=d,_Roughness=r); nt.links.new(P,n.inputs["Vector"]); return n.outputs[0]
n1,n2,n3=nz(1.1),nz(7.,10.,.7),nz(90.,4.)
c=mix(nt,ramp(nt,n1,[(.3,0.),(.7,1.)]),(.235,.228,.215),(.36,.35,.33)); c=mix(nt,ramp(nt,n2,[(.45,0.),(.75,.75)]),c,(.17,.165,.155)); c=mix(nt,ramp(nt,n3,[(.55,0.),(.72,.45)]),c,(.44,.43,.40))
vo=N(nt,"ShaderNodeTexVoronoi",feature="DISTANCE_TO_EDGE",_Scale=.55); wv=N(nt,"ShaderNodeVectorMath",operation="ADD"); cn=N(nt,"ShaderNodeTexNoise",_Scale=3.,_Detail=6.); nt.links.new(P,cn.inputs["Vector"]); nt.links.new(P,wv.inputs[0])
sv=N(nt,"ShaderNodeVectorMath",operation="SCALE"); sv.inputs["Scale"].default_value=.35; nt.links.new(cn.outputs[1],sv.inputs[0]); nt.links.new(sv.outputs[0],wv.inputs[1]); nt.links.new(wv.outputs[0],vo.inputs["Vector"])
cr=ramp(nt,vo.outputs[0],[(.0,1.),(.0035,0.)]); c=mix(nt,cr,c,(.07,.066,.06))
sx=N(nt,"ShaderNodeSeparateXYZ"); nt.links.new(P,sx.inputs[0])
def band(sock,lo,hi):
    a=N(nt,"ShaderNodeMath",operation="GREATER_THAN"); a.inputs[1].default_value=lo; nt.links.new(sock,a.inputs[0]); d=N(nt,"ShaderNodeMath",operation="LESS_THAN"); d.inputs[1].default_value=hi; nt.links.new(sock,d.inputs[0]); m=N(nt,"ShaderNodeMath",operation="MULTIPLY"); nt.links.new(a.outputs[0],m.inputs[0]); nt.links.new(d.outputs[0],m.inputs[1]); return m.outputs[0]
wear=ramp(nt,n2,[(.36,.92),(.62,.25)])
for lo,hi in((.60,.67),(-.87,-.80)):
    k=N(nt,"ShaderNodeMath",operation="MULTIPLY"); nt.links.new(band(sx.outputs[0],lo,hi),k.inputs[0]); nt.links.new(wear,k.inputs[1]); c=mix(nt,k.outputs[0],c,(.70,.46,.045))
c=mix(nt,band(sx.outputs[1],3.4,3.408),c,(.05,.05,.05)); nt.links.new(c,b.inputs["Base Color"]); nt.links.new(ramp(nt,n2,[(.3,.26),(.7,.62)]),b.inputs["Roughness"]); bump(nt,n2,b,.12,.004)
# ---------- geometry helpers
def obj(name,me,M=None,mats=()):
    o=bpy.data.objects.new(name,me); col.objects.link(o)
    if M is not None: o.matrix_world=M
    for m in mats:
        if len(me.materials)<len(mats): me.materials.append(m)
    return o
def cuboid(name,sx,sy,sz,uvf=None,bev=0,seg=2):
    me=bpy.data.meshes.new(name); bm=bmesh.new(); uv=bm.loops.layers.uv.new()
    X,Y,Z=sx/2,sy/2,sz/2
    F={"top":[(-X,-Y,Z),(X,-Y,Z),(X,Y,Z),(-X,Y,Z)],"bot":[(-X,Y,-Z),(X,Y,-Z),(X,-Y,-Z),(-X,-Y,-Z)],"s0":[(-X,-Y,-Z),(X,-Y,-Z),(X,-Y,Z),(-X,-Y,Z)],"s1":[(X,Y,-Z),(-X,Y,-Z),(-X,Y,Z),(X,Y,Z)],"e0":[(X,-Y,-Z),(X,Y,-Z),(X,Y,Z),(X,-Y,Z)],"e1":[(-X,Y,-Z),(-X,-Y,-Z),(-X,-Y,Z),(-X,Y,Z)]}
    vs={}
    for k,q in F.items():
        f=bm.faces.new([vs.setdefault(p,None) or vs.__setitem__(p,bm.verts.new(p)) or vs[p] for p in q]); r=(uvf or {}).get(k,(0,0,1,1))
        for l,(a,c_) in zip(f.loops,((0,0),(1,0),(1,1),(0,1))): l[uv].uv=(r[0]+(r[2]-r[0])*a,r[1]+(r[3]-r[1])*c_)
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,segments=seg,profile=.6,affect="EDGES")
    bm.to_mesh(me); bm.free()
    if bev:
        for p in me.polygons: p.use_smooth=True
        try: me.set_sharp_from_angle(angle=math.radians(40))
        except Exception: pass
    return me
H=2*W+3*T
UVB={"top":(0,1-W/H,1,1),"bot":(0,1-2*W/H,1,1-W/H),"s0":(0,1-(2*W+T)/H,1,1-2*W/H),"s1":(0,T/H,1,2*T/H),"e0":(0,0,W/L,T/H),"e1":(0,0,W/L,T/H)}
BX=[]
for i in(0,1): me=cuboid("rx%d"%i,L,W,T,UVB,.0007); me.materials.append(BM[i]); BX.append(me)
# opened box: hollow sleeve + flaps (board has thickness via solidify)
def openbox(i):
    me=bpy.data.meshes.new("open%d"%i); bm=bmesh.new(); uv=bm.loops.layers.uv.new(); X,Y,Z=L/2,W/2,T/2
    def q(ps,r,mi=0):
        f=bm.faces.new([bm.verts.new(p) for p in ps]); f.material_index=mi
        for l,(a,c_) in zip(f.loops,((0,0),(1,0),(1,1),(0,1))): l[uv].uv=(r[0]+(r[2]-r[0])*a,r[1]+(r[3]-r[1])*c_)
    q([(-X,-Y,Z),(X,-Y,Z),(X,Y,Z),(-X,Y,Z)],UVB["top"]); q([(-X,Y,-Z),(X,Y,-Z),(X,-Y,-Z),(-X,-Y,-Z)],UVB["bot"]); q([(-X,-Y,-Z),(X,-Y,-Z),(X,-Y,Z),(-X,-Y,Z)],UVB["s0"]); q([(X,Y,-Z),(-X,Y,-Z),(-X,Y,Z),(X,Y,Z)],UVB["s1"]); q([(-X,Y,-Z),(-X,-Y,-Z),(-X,-Y,Z),(-X,Y,Z)],UVB["e1"])
    a=math.radians(38); e=(X+T*math.cos(a),Z+T*math.sin(a)); t=(e[0]+.013*math.cos(a-.6),e[1]+.013*math.sin(a-.6))
    q([(X,-Y,Z),(e[0],-Y,e[1]),(e[0],Y,e[1]),(X,Y,Z)],(0,0,W/L,T/H)); q([(e[0],-Y,e[1]),(t[0],-Y+.004,t[1]),(t[0],Y-.004,t[1]),(e[0],Y,e[1])],(.2,.62,.21,.63))
    for s in(-1,1): q([(X,s*Y,-Z+.001),(X+.013,s*(Y+.007),-Z+.004),(X+.013,s*(Y+.007),Z-.004),(X,s*Y,Z-.001)][::s],(.2,.62,.21,.63))
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-5); bm.to_mesh(me); bm.free(); me.materials.append(BM[i]); me.materials.append(paper); return me
OP=[openbox(0),openbox(1)]
def dented(i,seed):
    from mathutils import noise
    me=BX[i].copy(); bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if e.calc_length()>.012],cuts=9,use_grid_fill=True); q=random.Random(seed)
    cs=[Vector((q.choice((-1,1))*L/2,q.choice((-1,1))*W/2,q.choice((-1,1))*T/2)) for _ in range(2)]; amt=[q.uniform(.004,.009),q.uniform(.002,.005)]
    for v in bm.verts:
        p=v.co.copy()
        for c_,a in zip(cs,amt):
            f=max(0,1-(p-c_).length/.030); v.co-=c_.normalized()*a*f*f*(1+.6*noise.noise(p*140+Vector((seed,0,0))))
        e=(1-(2*p.x/L)**4)*(1-(2*p.y/W)**4); v.co.z+=(-.0016*q.choice((1,))*e if p.z>0 else .0008*e)*(.7+noise.noise(p*30+Vector((seed,3,0))))
    bm.to_mesh(me); bm.free(); return me
DN=[dented(0,s_) for s_ in(1,2,3,4)]+[dented(1,s_) for s_ in(5,6,7)]
# blister card: foil + clear domes + tablets, 7x4
def blister():
    me=bpy.data.meshes.new("blister"); bm=bmesh.new(); X,Y=.0475,.0235
    bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Diagonal((2*X,2*Y,.0005,1)))
    for f in bm.faces: f.material_index=0
    def add(fn,mi):
        k=len(bm.faces); fn(); bm.faces.ensure_lookup_table()
        for f in bm.faces[k:]: f.material_index=mi; f.smooth=True
    for a in range(7):
        for c_ in range(4):
            p=Vector((-.0375+a*.0125,-.0165+c_*.011,.0002)); 
            add(lambda: bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=10,radius=1,matrix=Matrix.Translation(p+Vector((0,0,.0018)))@Matrix.Diagonal((.0031,.0031,.0015,1))),2)
            add(lambda: bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=1,matrix=Matrix.Translation(p)@Matrix.Diagonal((.0046,.0046,.0042,1))),1)
    bm.to_mesh(me); bm.free(); [me.materials.append(m) for m in(foil,clear,pill)]; return me
BL=blister()
CX,CY,CZ=.40,.30,.27
def cmesh(i): me=cuboid("ct%d"%i,CX,CY,CZ,None,.004); [me.materials.append(m) for m in(CM[i],)]; return me
CT=[cmesh(0),cmesh(1)]
UB=cuboid("unit",1,1,1,None,0)
def block(cx,cy,cz,sx,sy,sz,m,bev=0,rot=(0,0,0)):
    me=cuboid("b",sx,sy,sz,None,bev); me.materials.append(m); return obj("b",me,Matrix.Translation((cx,cy,cz))@Euler(rot).to_matrix().to_4x4())
def rb(o,typ,shape="BOX",mass=.03,fr=.5):
    bpy.context.view_layer.objects.active=o; bpy.ops.rigidbody.object_add(type=typ); r=o.rigid_body; r.collision_shape=shape; r.friction=fr; r.restitution=.05; r.use_margin=True; r.collision_margin=.0004
    if typ=="ACTIVE": r.mass=mass; r.linear_damping=.08; r.angular_damping=.15
# ---------- racks
XR,XL=.75,-.95; DEP=.45; LEV=[.10,.52,.94,1.36,1.78]; TOP=2.25; BAY=1.04; NB=11; Y0=-1.10
def plate(o_y0,o_z,x,side):
    x0=x if side>0 else x-DEP
    block(x0+DEP/2,o_y0+BAY/2,o_z-.012,DEP,BAY-.045,.024,board,.002); xf=x if side>0 else x
    block(xf,o_y0+BAY/2,o_z-.012,.004,BAY-.045,.046,board,.001)
for side,X in((1,XR),(-1,XL)):
    for k in range(NB+1):
        y=Y0+k*BAY
        for dx in(0,DEP):
            x=X+side*dx; me=cuboid("post",.004,.042,TOP,{f:(0,0,1,TOP) for f in("e0","e1")},0); me.materials.append(post); obj("post",me,Matrix.Translation((x-side*.003,y,TOP/2)))
            me=cuboid("post",.042,.004,TOP,{f:(0,0,1,TOP) for f in("s0","s1")},0); me.materials.append(post); obj("post",me,Matrix.Translation((x+side*.018,y,TOP/2)))
    for k in range(NB):
        for j,z in enumerate(LEV):
            plate(Y0+k*BAY,z,X,side)
            for q in(.27,.75):
                me=cuboid("tag",.0012,.092,.033,{"e0":(0,0,1,1),"e1":(0,0,1,1)}); me.materials.append(TAG[(k*4+j+int(q>.5))%12]); obj("tag",me,Matrix.Translation((X-side*.003,Y0+k*BAY+q*BAY,z-.012)))
# ---------- stocked boxes. local frames: normal (outward face) toward aisle
def put(me,x,y,z,side,mode,j=1.):
    # map box axes to world so print reads upright from the aisle
    n=Vector((-side,0,0)); up=Vector((0,0,1)); right=up.cross(n)
    if mode=="face": ax,ay,az=right,up,n
    elif mode=="long": ax,ay,az=right,-n,up
    else: ax,ay,az=n,right,up
    M=Matrix((ax,ay,az)).transposed().to_4x4(); a=U(-.035,.035)*j
    return obj("rx",me,Matrix.Translation((x,y,z))@Matrix.Rotation(a,4,"Z")@M)
nstock=0
def stock(side,X,k,j,mode,var,fill=1.,deep=2):
    global nstock; z0=LEV[j]; y0=Y0+k*BAY+.035; y1=Y0+(k+1)*BAY-.035; hmax=.345
    if mode=="carton":
        y=y0+.21
        while y+.20<y1+.02:
            for l in range(1): obj("ct",CT[var],Matrix.Translation((X+side*(.17+U(0,.03)),y,z0+CZ/2+l*CZ))@Matrix.Rotation((-math.pi/2 if side>0 else math.pi/2)+U(-.04,.04),4,"Z"))
            y+=.43+U(0,.04)
        return
    w,h,d={"face":(L,W,T),"long":(L,T,W),"end":(W,T,L)}[mode]; cols=int((y1-y0)/(w+.0035)); gap=(y1-y0-cols*w)/cols; base=int(hmax*fill/h); lvl=base
    for c_ in range(cols):
        if rnd()<.30: lvl=max(1,min(int(hmax/h),base+random.choice([-3,-2,-1,-1,0,0,1] if h<.03 else [-1,0,0,0,1])))
        y=y0+(c_+.5)*(w+gap); off=U(0,.008)
        for dd in range(deep if mode!="face" else deep*2+1):
            top=lvl if dd==0 else min(int(hmax/h),lvl+(0 if rnd()<.6 else 1))
            for l in range(top):
                if dd and l<top-4 and l<lvl-1: continue
                put(BX[var],X+side*(.012+off+d/2+dd*(d+.0015)+U(0,.0035)),y+U(-.0014,.0014),z0+h*(l+.5)+.0004*l,side,mode); nstock+=1
SPK,SPJ=2,2       # the bay/level that lost its stock
random.seed(5)
modes=["face","long","face","end","long","face"]
for side,X in((1,XR),(-1,XL)):
    for k in range(NB):
        for j in range(5):
            if A.resim or (side>0 and k==SPK and j==SPJ): continue
            v=(k+j+(side<0))%2
            if j==4 or (j==0 and k%3!=2): stock(side,X,k,j,"carton",v)
            else: stock(side,X,k,j,modes[(k*2+j*3+(side<0))%6],v,U(.72,1.),2 if k<6 else 1)
print("stocked",nstock)
# ---------- shell
fl=block(0,5,-.05,16,24,.1,floor); block(0,5,5.2,16,24,.1,dark); block(0,12.2,2.5,16,.2,5.4,wall); block(-6,5,2.5,.2,24,5.4,wall); block(6,5,2.5,.2,24,5.4,wall)
block(0,-4.2,2.5,16,.2,5.4,wall)
dl=emis("day",(1.,.87,.70),9.); block(-.1,12.08,.62,2.3,.02,1.24,dl)
for i in range(16): block(-.1,12.03,1.30+i*.11,2.4,.05,.10,door,.018)
for x in(-1.36,1.16): block(x,12.0,1.6,.12,.16,3.2,steel,.01)
for y in range(0,13,3): block(0,y,4.7,14,.10,.30,steel); block(0,y,4.35,14,.05,.05,steel)
# LED battens
led=emis("led",(.94,.975,1.),62.); leds=[-.4,2.0,4.6,7.2,9.8]
for i,y in enumerate(leds):
    block(-.1,y,2.98,.11,1.25,.05,steel,.008)
    if i!=3: block(-.1,y,2.945,.085,1.2,.022,led,.008)
    for dy in(-.5,.5): block(-.1,y+dy,3.6,.004,.004,1.2,dark)
me=cuboid("sign",.62,.02,.386,{"s0":(0,0,1,1)}); me.materials.append(SIGN); obj("sign",me,Matrix.Translation((-.1,4.0,2.42)))
for x in(-.36,.16): block(x,4.0,3.2,.004,.004,1.2,dark)
# ---------- tipped carton (open top faces camera/left), walls are real slabs
CMx=Matrix.Translation((.02,2.42,CZ/2+.006))@Matrix.Rotation(math.radians(-100),4,"Z")   # local +X = open side
walls=[]; th=.005
def cw(cx,cy,cz,sx,sy,sz,rot=None,m=CP):
    me=cuboid("cw",sx,sy,sz,None,.0012); me.materials.append(m); o=obj("cw",me,CMx@Matrix.Translation((cx,cy,cz))@(rot or Matrix())); walls.append(o); return o
h2=CZ/2; D_=.34; 
cw(-D_/2,0,0,th,CX,CZ); cw(0,-CX/2,0,D_,th,CZ,None,CP); cw(0,CX/2,0,D_,th,CZ); cw(0,0,-h2,D_,CX,th); cw(0,0,h2,D_,CX,th)
me=cuboid("lab",.0008,.001,.001); 
for s,ang in((1,.5),(-1,.25)): cw(D_/2+.065*math.cos(ang),s*(CX/2+.065*math.sin(ang)),0,.13,th,CZ-.01,Matrix.Rotation(s*ang,4,"Z"))
cw(D_/2+.066,0,-h2+.001,.13,CX-.01,th*.7); cw(D_/2+.06*math.cos(.9),0,h2+.06*math.sin(.9),.13,CX-.01,th,Matrix.Rotation(-.9,4,"Y"))
# ---------- rigid bodies
cache=R+"/sim.json"; random.seed(21); act=[]
def spawn(kind,x,y,z,e): 
    me={"b0":BX[0],"b1":BX[1],"o0":OP[0],"o1":OP[1],"bl":BL}[kind]; o=obj("fall_"+kind,me,Matrix.Translation((x,y,z))@Euler(e).to_matrix().to_4x4()); act.append(o); return o
ys=Y0+SPK*BAY; zs=LEV[SPJ]
def tilt(a=.6): return (U(-a,a)+(math.pi if rnd()<.22 else 0),U(-a,a),U(-3.14,3.14))
n=0
for l in range(38):                                    # main spill under the empty shelf
    for a in range(7): spawn("b0" if rnd()<.86 else "b1",U(.26,.70),ys+BAY*.5+U(-.36,.36),.08+l*.075+U(0,.03),tilt(.9))
for l in range(11):                                    # leftovers on the shelf
    for a in range(5): spawn("b0",XR+U(.05,.36),ys+.12+a*.2+U(-.03,.03),zs+.03+l*.045,(U(-.25,.25),U(-.25,.25),math.pi/2+U(-.7,.7)))
for l in range(9):                                     # inside the carton, pouring out
    for a in range(4):
        p=CMx@Vector((U(-.10,.20),-.13+a*.085,-.10+l*.024)); spawn("b1",p.x,p.y,p.z,(U(-.1,.1),U(-.1,.1),math.radians(-100)+U(-.4,.4)))
for a in range(26): p=CMx@Vector((U(.22,.50),U(-.2,.2),0)); spawn("b1",p.x,p.y,.06+a*.03,tilt())
for a in range(30): spawn(random.choice(["b0","b0","b1"]),U(-.55,.55),U(.25,1.6),.04+rnd()*.5,tilt(.9))   # strays
for i,(x,y) in enumerate([(-.10,.72),(.30,.62),(.10,1.05),(-.32,1.30),(.42,1.3)]): spawn(["o0","o1","o0","o0","o1"][i],x,y,.9+i*.05,(U(-.2,.2),0,[-.7,2.2,-2.1,-1.2,2.8][i]))
for i,(x,y) in enumerate([(.04,.60),(.22,.80),(-.20,.92),(.36,1.05),(.0,1.35),(.30,1.55)]): spawn("bl",x,y,1.3+i*.06,(U(-.2,.2),U(-.2,.2),U(-3,3)))
print("falling",len(act))
if A.resim:
    bpy.ops.rigidbody.world_add(); w=sc.rigidbody_world; w.substeps_per_frame=24; w.solver_iterations=30
    for o in list(bpy.data.objects):
        if o in walls: rb(o,"PASSIVE",fr=.6)
        elif o is fl: rb(o,"PASSIVE",fr=.55)
        elif o.name.startswith("b") and o.type=="MESH":
            d=o.dimensions; p=o.matrix_world.translation
            if p.x>.5 and p.x<1.4 and p.y<4 and p.z<2.0 and max(d)<1.2 and .2<max(d): rb(o,"PASSIVE",fr=.5)
        elif o.name.startswith("post") and .5<o.matrix_world.translation.x<1.3 and o.matrix_world.translation.y<4: rb(o,"PASSIVE")
    bk=block(XR+DEP+.01,ys+BAY/2,zs+.2,.01,BAY,.4,board); rb(bk,"PASSIVE")
    for o in act: rb(o,"ACTIVE",mass=.012 if "bl" in o.name else .03,fr=.62)
    sc.frame_end=170; w.point_cache.frame_end=170
    for f in range(1,171): sc.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get(); Ms=[[list(r) for r in o.evaluated_get(dg).matrix_world] for o in act]; json.dump(Ms,open(cache,"w")); print("sim done"); sys.exit()
    bpy.data.objects.remove(bk); bpy.ops.rigidbody.world_remove()
Ms=json.load(open(cache)); low=0
for o in act:
    if o.name.startswith('fall_b0') and rnd()<.33: o.data=random.choice(DN[:4])
    elif o.name.startswith('fall_b1') and rnd()<.33: o.data=random.choice(DN[4:])
for o,M in zip(act,Ms): o.matrix_world=Matrix(M); low+=o.matrix_world.translation.z<-.01
print("fell through:",low)
for o in act:
    if o.name.startswith("fall_o"):       # blister half slid out of the opened box
        obj("bl_in",BL,o.matrix_world@Matrix.Translation((.036,0,-.004))@Matrix.Rotation(.05,4,"Y"))
pts=[o.matrix_world.translation.copy() for o in act]
def leaflet(x,y,a):
    me=bpy.data.meshes.new("leaf"); bm=bmesh.new(); uv=bm.loops.layers.uv.new(); nx,ny=24,16; sx,sy=.148,.20; g_=[]
    for i in range(nx+1):
        for j in range(ny+1):
            u,v=i/nx,j/ny; fold=abs((u*4)%1-.5)*2; z=.0012+.0075*(1-fold)**1.4*(.5+.5*math.sin(3*u+1))+.004*abs(((v*2)%1)-.5)*2*v; g_.append(bm.verts.new(((u-.5)*sx,(v-.5)*sy,z)))
    for i in range(nx):
        for j in range(ny):
            f=bm.faces.new([g_[i*(ny+1)+j],g_[(i+1)*(ny+1)+j],g_[(i+1)*(ny+1)+j+1],g_[i*(ny+1)+j+1]]); f.smooth=True
            for l,(p_,q_) in zip(f.loops,((i,j),(i+1,j),(i+1,j+1),(i,j+1))): l[uv].uv=(p_/nx,q_/ny)
    bm.to_mesh(me); bm.free(); me.materials.append(imat("leaf",.7)); return obj("leaf",me,Matrix.Translation((x,y,0))@Matrix.Rotation(a,4,"Z"))
best=max(((min((Vector((x/100,y/100,0))-Vector((q.x,q.y,0))).length for q in pts),x/100,y/100) for x in range(-45,30,3) for y in range(55,125,3)),key=lambda t:t[0]); print("leaflet gap",best); leaflet(best[1],best[2],.5)
# ---------- camera
cd=bpy.data.cameras.new("cam"); cam=obj.__globals__["bpy"].data.objects.new("cam",cd); col.objects.link(cam); sc.camera=cam
CAMS={"main":((-.50,-.22,.90),(.34,1.55,.50),25,(.28,1.10,.12),4.5),"floor":((-.34,-.05,.30),(.22,1.35,.22),32,(.10,.75,.05),3.2),"wide":((-.42,-1.6,1.45),(.12,2.6,.85),24,(.35,1.3,.3),5.6)}
p,t,f,foc,fs=CAMS[A.cam]; cam.location=p; cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat("-Z","Y").to_euler(); cd.lens=f; cd.dof.use_dof=True; cd.dof.focus_distance=(Vector(foc)-Vector(p)).dot((Vector(t)-Vector(p)).normalized()); cd.dof.aperture_fstop=fs; cd.clip_start=.01
wd=bpy.data.worlds.new("w"); sc.world=wd
try: wd.use_nodes=True
except Exception: pass
bg=next(n for n in wd.node_tree.nodes if n.type=="BACKGROUND"); bg.inputs[0].default_value=(.55,.65,.8,1); bg.inputs[1].default_value=.03
for yy in(.3,3.2):   # bounce from off-screen light walls (translucent roof panels on the left aisle)
    ld=bpy.data.lights.new('fill','AREA'); ld.shape='RECTANGLE'; ld.size=.9; ld.size_y=2.4; ld.energy=26; ld.color=(1.,.95,.88); lo=bpy.data.objects.new('fill',ld); col.objects.link(lo); lo.location=(-.75,yy,2.75); lo.rotation_euler=(Vector((.8,yy+.5,.7))-lo.location).to_track_quat('-Z','Y').to_euler(); lo.visible_glossy=False
sc.render.engine="CYCLES"; cy=sc.cycles; cy.device="CPU"; cy.samples=A.spp; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.012; cy.use_denoising=True; cy.max_bounces=8; cy.diffuse_bounces=4; cy.glossy_bounces=4; cy.transmission_bounces=8; cy.transparent_max_bounces=12; cy.sample_clamp_indirect=6; cy.caustics_refractive=False; cy.caustics_reflective=False
sc.view_settings.view_transform="AgX"; sc.view_settings.look="AgX - Medium High Contrast"; sc.view_settings.exposure=.0
r=sc.render; r.resolution_x,r.resolution_y=A.w,A.h; r.resolution_percentage=100; r.filepath=R+"/"+A.out; r.image_settings.file_format="PNG"; r.use_persistent_data=False
if A.save: bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=R+"/"+A.save,compress=True); print("saved")
import time; t0=time.time(); bpy.ops.render.render(write_still=True); print("render s",round(time.time()-t0,1))
