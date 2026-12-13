"""Blender authoring and native-resolution first-person review for the walking sailor."""
from pathlib import Path
import bpy as b, bmesh, numpy as np
from mathutils import Vector,Matrix,noise
from mathutils.bvhtree import BVHTree
from math import tau,pi,sin,cos,exp,sqrt
from ai_studio.assets.tools.blender.lib import glb
import hashlib,json,sys
root=Path(__file__).resolve().parent
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
V=Vector
g=lambda v:exp(-v*v)
def make(name,vs,faces):
    me=b.data.meshes.new(name);me.from_pydata(vs,[],faces);me.update()
    ob=b.data.objects.new(name,me);s.collection.objects.link(ob)
    for p in me.polygons:p.use_smooth=True
    return ob
def meshline(name,rows,n=18,up=(0,0,1),seg=3,shape=None):
    arr=np.asarray(rows,dtype=float)
    pts=[]
    for i in range(len(arr)-1):
        a,h,c,d=arr[max(0,i-1)],arr[i],arr[i+1],arr[min(i+2,len(arr)-1)]
        for j in range(seg):
            t=j/seg
            pts.append(.5*(2*h+(-a+c)*t+(2*a-5*h+4*c-d)*t*t+(-a+3*h-3*c+d)*t*t*t))
    pts.append(arr[-1])
    coords=[V(r[:3]) for r in pts]
    vs=[];fs=[]
    ref=V(up)
    for i,r in enumerate(pts):
        p=coords[i]
        axis=(coords[min(i+1,len(pts)-1)]-coords[max(0,i-1)]).normalized()
        u=axis.cross(ref).normalized()
        v=u.cross(axis)
        if abs(axis.dot(ref))>.99:raise ValueError(name)
        for j in range(n):
            a=tau*j/n
            x,y=cos(a)*r[3],sin(a)*r[-1]
            if shape:x,y=shape(i,a,x,y)
            vs.append(p+u*x+v*y)
            if i:
                z=(i-1)*n+j; k=(i-1)*n+(j+1)%n
                fs.append((z,z+n,k+n,k))
    fs.extend([tuple(range(n)),tuple(range(len(vs)-1,len(vs)-n-1,-1))])
    return make(name,vs,fs)
def mm(name,rows,n=18,up=(0,0,1),seg=3,shape=None):
    return meshline(name,np.asarray(rows)*.001,n,up,seg,shape)
def apply(ob,kind,**kw):
    b.context.view_layer.objects.active=ob
    mod=ob.modifiers.new(kind,kind)
    for k,v in kw.items():setattr(mod,k,v)
    b.ops.object.modifier_apply(modifier=mod.name)
def glove():
    palm=mm('Metacarpals',[(363,206,1235,31,33),(363,239,1235,32,34),(363,258,1235,31,35),(364,279,1236,28,39),(365,308,1235,25,48),(368,331,1235,23,51),(369,345,1235,20,49),(368,354,1238,16,42),(367,361,1242,10,32)],32)
    mm('Thenar eminence',[(358,258,1244,16,18),(348,277,1250,21,23),(341,291,1258,19,23),(337,310,1263,17,21),(338,322,1263,10,14)])
    mm('Thumb',[(350,275,1250,17,18),(341,286,1263,19,20),(332,302,1278,17,18),(324,316,1288,15,16),(321,327,1294,14,15),(322,339,1297,13,14),(325,348,1298,11,12),(327,352,1298,8,9),(329,355,1298,3,4)],22)
    for j,(z,scale,length,spread) in enumerate([(1272,1,87,5),(1247,1.04,97,1),(1221,.98,89,-3),(1198,.84,72,-9)]):
        start=(341,343,340,333)[j]
        curve=(.73,.97,1.11,1.22)[j]
        path=[(366,-21,14),(369,-7,15),(372,0,14.6),(374,8,13.25),(374,23,11.6),(371,38,12.5),(365,51,11.9),(356,64,10.8),(346,73,10.9),(336,80,10),(328,84,8.6),(325,85.5,6),(323,86.5,2.7)]
        rows=[]
        for k,(x,y,r) in enumerate(path):
            rows.append((370+(x-370)*curve,start+y*length/87.,z+spread*max(0,y/87.),r*scale*1.04,r*scale))
        mm('Articulated finger',rows,16)
    for ob in s.objects:ob.select_set(True)
    b.context.view_layer.objects.active=palm
    b.ops.object.join()
    palm.data.remesh_voxel_size=.00215
    b.ops.object.voxel_remesh()
    apply(palm,'SMOOTH',iterations=4,factor=.68)
    skin=palm.data
    normals=[p.normal.copy() for p in skin.vertices]
    for p,n in zip(skin.vertices,normals):
        x,y,z=p.co*1000
        w=0.
        for center,width,height,k,l in [(265,2.6,2.4,-.24,.41),(279,2.1,1.65,.21,.54),(292,2.7,1.4,-.33,.48),(302,1.8,1.4,-.41,.43),(320,1.9,1.1,-.51,.51),(340,1.6,1.12,.42,.49),(372,1.6,.97,.14,.31)]:
            q=(y-center+k*(x-330)+l*(z-1287)+1.9*sin(x*.11+z*.072))/width
            w+=height*(.56*g((q-1.1)/1.28)-g(q))
        if y>345:
            w=.8*sin(y*.73+z*.12)*g((y-381)/14.)+.56*sin(y*.94+z*.11)*g((y-410)/8.)
        p.co+=n*(w*.001+.00037*noise.noise(p.co*104))
    skin.update()
    count=sum(len(p.vertices)-2 for p in palm.data.polygons)
    apply(palm,'DECIMATE',ratio=min(1,13500/count),use_collapse_triangulate=True)
    for p in palm.data.polygons:p.use_smooth=True
    return palm
hand=glove()
pigment={}
def finish(o,color,rough):
    pigment[o]=(np.array(color),rough)
    return o
finish(hand,(.104,.069,.042),.43)
thread=(.465,.32,.164)
welt=(.042,.027,.017)
rubber=(.017,.022,.025)
ochre=(.555,.223,.022)
def strip(name,path,r,col,up=(0,0,1),res=6):
    return finish(mm(name,[(*p,r) for p in path],res,up,2),col,.45)
def stitches(path,r,col):
    for a,c in zip(path[:-1],path[1:]):
        direction=V(c)-V(a)
        ref=(1,0,0) if abs(direction.normalized().x)<.8 else (0,0,1)
        strip('Lockstitch',[V(a)+direction*.13,V(a)+direction*.82],r,col,ref,4)
def center(y):
    return (363,y,1235)
def garment(y,a,side=1):
    progress=min(1,max(0,(226-y)/440))
    r=53+29*progress**.76
    folds=[(149,17,.17,13),(105,-15,.2,10),(43,24,-.14,19),(-54,-20,.26,20),(-163,17,.31,26),(-221,-10,.22,21),(-248,16,.22,13),(-279,-15,.26,14)]
    for i,(yy,lean,depth,w) in enumerate(folds):
        h=y-yy-lean*sin(a+i*1.44)-6*sin(2*a+i)-4*sin(a*3.2+i)
        r+=w*depth*(g(h/w)-1.78*g((h+w*.92)/(w*.64)))*(.75+.48*sin(a+i*3))
    r+=1.7*sin(6*a+.015*y)+1.2*sin(9*a-.021*y)+1.6*sin(3*a+.031*y)
    if y < -345:r*=max(.035,sqrt(max(0,1-((y+345)/80)**2)))
    return r
def make_sleeve():
    ys=np.concatenate((np.linspace(-425,-300,20),np.linspace(-290,-60,36),np.linspace(-55,182,54)))
    rows=[(*center(y),1,1) for y in ys]
    def folds(i,a,x,z):
        r=garment(ys[i],a)
        return x*r,z*.93*r
    finish(mm('Storm canvas',rows,36,seg=1,shape=folds),ochre,.43)
    for y0,y1,col in [(-87,-60,(.48,.46,.32)),(-90,-87,rubber),(-60,-57,rubber)]:
        yy=np.linspace(y0,y1,6 if y1-y0>5 else 2)
        def hi(i,a,x,z):
            r=garment(yy[i],a)+1.75
            return x*r,z*.93*r
        finish(mm('Reflective tape',[(*center(y),1,1) for y in yy],36,seg=1,shape=hi),col,.33)
    def cuff(name,rows,c,r=.35):
        def wrinkle(i,a,x,z):
            k=1+.016*sin(a*6+.16*i)+.023*sin(a*4+.18*i)
            return x*k,z*k
        return finish(mm(name,[(*center(y),w,h) for y,w,h in rows],32,seg=2,shape=wrinkle),c,r)
    cuff('Tight gathered sleeve',[(153,52,49),(165,57,55),(178,55,52),(190,52,48),(199,51,47),(212,52,47),(221,50,46),(225,48,45),(226,42,38)],ochre)
    cuff('Wrist seal',[(212,44,41),(225,46,44),(235,45,43),(239,46,44),(244,44,43),(249,45,44),(253,45,44),(259,45,44),(261,44,43),(262,42,41)],rubber)
    cuff('Leather belt',[(172,60,56),(174,61,57),(193,57,53),(200,56,52),(204,55,51)],(.065,.038,.019))
    cuff('Bound edge',[(211,54.5,50),(216,54,50),(218,53,49)],(.29,.105,.013))
    cuff('Gasket piping',[(242,47,45),(246,47,45),(248,46,45)],(.072,.061,.043))
    for y in [182,198]:
        x,_,z=center(y)
        path=[(x+59*cos(a),y-20*sin(a),z+50.3*sin(a)) for a in np.linspace(.24,2.98,25)]
        stitches(path,.74,thread)
    x,y,z=center(190)
    finish(mm('Brass stud',[(x-14,172,z+47,9),(x-14,170,z+53,9),(x-14,169,z+54,7)],14,(1,0,0),1),(.33,.19,.075),.26)
make_sleeve()
surface=BVHTree.FromPolygons([v.co for v in hand.data.vertices],[p.vertices[:] for p in hand.data.polygons])
def touch(path,d=.12):
    result=[]
    for item in path:
        p,n,_,_=surface.find_nearest(V(item)*.001)
        result.append(p*1000+n*d)
    return result
def seam(path,r=.88):
    path=touch(path)
    strip('Bound glove seam',path,r,welt,(.31,.95,.1) if r>1 else (1,0,0))
    chain=[]
    for a,bp in zip(path[:-1],path[1:]):
        n=max(1,round((V(bp)-V(a)).length/5))
        for k in range(n):chain.append(V(a).lerp(V(bp),k/n)+V((0,-.55,.72)))
    stitches(touch(chain+[path[-1]],1.1),.48,thread)
seam([(358,263,1272),(362,284,1278),(365,309,1282),(366,327,1285),(368,345,1286),(370,364,1287),(368,386,1286),(359,401,1286),(343,414,1286),(335,420,1285)])
seam([(345,261,1261),(339,275,1276),(333,290,1289),(327,305,1297),(322,320,1307),(322,336,1310),(325,346,1307)])
seam([(341,267,1210),(334,268,1225),(333,268,1242),(340,269,1267),(358,270,1275),(378,270,1261),(391,269,1245),(394,269,1225),(385,269,1212)],1.18)
for z in [1257,1235,1213]:
    path=[(391,280,z),(391,295,z),(390,308,z),(390,319,z),(389,332,z),(388,342,z)]
    strip('Reinforcement',touch(path),1.05,welt)
def bake():
    v=[];n=[];f=[];c=[];t=[]
    for ob,(base,rough) in pigment.items():
        me=ob.data
        me.calc_loop_triangles()
        count=len(v)
        for p in me.vertices:
            x,y,z=p.co
            k=noise.noise(p.co*42,noise_basis='PERLIN_NEW')
            m=noise.noise(p.co*118,noise_basis='PERLIN_NEW')
            color=base*(.88+.32*k+.29*m)
            if ob==hand:
                if x<.345 and y>.272:color*=np.array((.70,.76,.82))
                if y>.34:color*=.76+.32*max(p.normal.z,0)
            v.append(tuple(p.co));n.append(tuple(p.normal));c.append(color);t.append((rough+.064*k+.057*m,0))
        f.extend([tuple(count+i for i in tri.vertices) for tri in me.loop_triangles if tri.area>1.e-13])
    return [np.asarray(q) for q in (v,n,c,t,f)]
v,n,c,t,f=bake()
print('per side',len(v),len(f),flush=True)
for o in list(s.objects):b.data.objects.remove(o,do_unlink=True)
def axis(y):
    def smooth(x,w):
        return .5*(x+sqrt(x*x+w*w))
    t=y+.043
    elbow=np.array([.296,-.045,-.515])
    upper=np.array([.256,.083,-.967])
    lower=np.array([-.021,.58,-.809])
    hand=np.array([.035,.31,-.95])
    return elbow+upper*t+(lower-upper)*smooth(t,.055)+(hand-lower)*smooth(y-.25,.034)
def mirrored(side):
    p=[]
    for x,y,z in v:
        tangent=axis(y+.0001)-axis(y-.0001)
        tangent/=np.linalg.norm(tangent)
        across=np.cross(tangent,[0.,1.,0.])
        across/=np.linalg.norm(across)
        forward=np.cross(across,tangent)
        q=axis(y)+(x-.363)*across+(z-1.235)*forward
        q[0]*=side
        p.append(q)
    p=np.array(p)
    triangles=f if side==1 else f[:,::-1]
    geo=make('Normal field',p,triangles.tolist())
    nor=np.empty(p.shape,dtype='<f4')
    geo.data.vertices.foreach_get('normal',nor.ravel())
    b.data.objects.remove(geo,do_unlink=True)
    return p,nor
right,nr=mirrored(1);left,nl=mirrored(-1)
pos=np.concatenate([right,left]);normal=np.concatenate([nr,nl]);col=np.tile(c,(2,1));surf=np.tile(t,(2,1))
faces=np.concatenate([f,f[:,::-1]+len(v)])
assert len(faces)<=65000 and len(pos)<65000
assert np.linalg.norm(normal,axis=1).min()>.94
def to_game(mat):return mat[:,[0,2,1]]*[1,1,-1]
coords=to_game(pos)
data=np.column_stack([coords,to_game(normal),col,surf]).astype('<f4')
index=faces.astype('<u4')
access=[dict(bufferView=0,byteOffset=o,componentType=5126,count=len(pos),type=t) for o,t in [(0,'VEC3'),(12,'VEC3'),(24,'VEC3'),(36,'VEC2')]]
access[0].update(min=coords.min(axis=0).tolist(),max=coords.max(axis=0).tolist())
access.append(dict(bufferView=1,componentType=5125,count=index.size,type='SCALAR'))
doc=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],meshes=[dict(primitives=[dict(attributes={'POSITION':0,'NORMAL':1,'COLOR_0':2,'TEXCOORD_0':3},indices=4)])],accessors=access,buffers=[dict(byteLength=data.nbytes+index.nbytes)],bufferViews=[dict(buffer=0,byteLength=data.nbytes,byteStride=44,target=34962),dict(buffer=0,byteOffset=data.nbytes,byteLength=index.nbytes,target=34963)])
dest=root/'walker.glb'
glb.write_glb(dest,doc,data.tobytes()+index.tobytes())
meta={'origin':'authored','license':'Original project asset, no third-party inputs','author':'The Last Light project','provenance':'Custom anatomically posed Blender sculpt, voxel-remeshed leather shells with fitted fingers and cuff pieces. Catalog checked for hands/gloves. No third-party mesh incorporated. Oilskin apparel and glove pipeline adapted from original The Last Light helmsman. No external inputs.','sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'vertices':len(pos),'triangles':len(index),'source':'walker.py'}
(root/'walker.json').write_text(json.dumps(meta,indent=2))
print(meta,flush=True)
def shaded(name,p,faces,colors,surfaces):
    ob=make(name,p,faces.tolist());me=ob.data
    mat=b.data.materials.new(name);mat.use_nodes=True;me.materials.append(mat)
    tree=mat.node_tree
    bs=tree.nodes.get('Principled BSDF')
    for name,values,socket in [('Pigment',colors,'Base Color'),('Gloss',np.tile(surfaces[:,0:1],(1,3)),'Roughness')]:
        a=me.color_attributes.new(name=name,type='FLOAT_COLOR',domain='POINT')
        a.data.foreach_set('color',np.column_stack([values,np.ones(len(values))]).astype('<f4').ravel())
        src=tree.nodes.new('ShaderNodeVertexColor');src.layer_name=name
        tree.links.new(src.outputs['Color'],bs.inputs[socket])
    return ob
shaded('Gloves',pos,faces,col,surf)
s.world=b.data.worlds.new('Overcast');s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.089,.139,.21,1)
target=V((0,.07,-.55))
def area(p,power,w,h,c):
    d=b.data.lights.new('Softbox','AREA');d.energy=power;d.shape='RECTANGLE';d.size=w;d.size_y=h;d.color=c
    o=b.data.objects.new('Softbox',d);s.collection.objects.link(o);o.location=p
    o.rotation_euler=(target-V(p)).to_track_quat('-Z','Y').to_euler()
area((-.7,1.2,.55),43,1.8,.52,(.59,.82,1))
area((.3,-.4,.3),12,.9,.9,(.74,.89,1))
area((0,.03,-.48),1.3,.6,.12,(1,.56,.28))
d=b.data.cameras.new('Review');o=b.data.objects.new('Review',d);s.collection.objects.link(o);s.camera=o
s.render.resolution_percentage=100;s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.use_denoising=True
for label,at,eye,lens,w,h in [('walker',target,(1.35,2.3,-.87),78,1100,920),('down',V((0,.25,-.90)),(0,0,0),16,1100,850),('glove',V((.292,.175,-.83)),(-.112,.58,-.806),54,760,760)]:
    o.location=eye
    d.lens=lens
    o.rotation_euler=(at-o.location).to_track_quat('-Z','Y').to_euler()
    s.render.resolution_x=w;s.render.resolution_y=h
    s.render.filepath=str(root/(label+'.png'))
    b.ops.render.render(write_still=True)
