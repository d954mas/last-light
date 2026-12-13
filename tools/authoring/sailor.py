"""Blender authoring and native-resolution first-person review for the helmsman's gloves."""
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
    palm=mm('Metacarpals',[(378,176,1221,34,32),(369,212,1228,35,34),(356,249,1245,35,37),(348,275,1259,34,41),(342,296,1271,32,45),(334,325,1289,31,52),(332,344,1296,30,55),(333,362,1300,26,55),(333,378,1301,20,50),(333,391,1301,10,40)],32)
    mm('Thenar pad',[(342,277,1267,19,29),(324,299,1281,26,33),(312,315,1300,28,35),(304,328,1318,25,27),(295,339,1330,16,17)],18)
    mm('Opposing thumb',[(320,309,1302,22,25),(305,323,1320,22,23),(291,337,1336,19,20),(277,349,1347,17,18),(267,357,1351,17.7,17.8),(261,366,1348,15.2,16.1),(259,376,1341,14.2,14.8),(258,384,1333,13,13),(258,388,1327,9,10),(258,390,1324,5,6),(258,390.8,1322,1.7,1.6)],24)
    for j,(z,scale,dy) in enumerate([(1343,1.02,-2),(1315,1.06,2),(1288,.98,1),(1264,.87,-5)]):
        dd=(0,1,0,-4)[j]
        path=[(346,333, -10,14),(346,356,-4,16),(342,377,0,15),(336,396,1,13.5),(330,410,0,13.4),(323,422,-1,14.4),(311,430,-2,13.1),(294,434,-2,12.9),(281,432,-3,12.5),(272,425,-3,11.8),(267,418,-4,11),(265,411,-4,10.7),(264,405,-5,8.4),(264,401,-6,3.1)]
        rows=[]
        for k,(x,y,dz,r) in enumerate(path):
            x+=dd
            if j==3 and k>6:x+=1.2*(k-6);y+=max(0,k-7)*1.27
            rows.append((x,y+dy,z+dz,r*scale*(1.09 if k<8 else .88),r*scale))
        mm('Finger',rows,18)
    mm('Thumb arch',[(322,329,1310,22,27),(312,345,1323,21,25),(302,360,1332,18,21),(290,367,1333,12,14)],16)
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
        if x<306:
            q=(y-357-.25*(x-280)+.16*(z-1345))/2.6
            w+=(.86*g((q-.98)/1.2)-1.42*g(q))*g((x-270)/24)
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
    if y < -435:
        t=(-435-y)/560
        return (326-116*t,y,1222+223*t-60*t*t)
    f=(y-230)/560
    back=max(0,-f-.76)
    return (363-42*f-53*f*f-69*back*back, y, 1235+202*f+123*f*f+300*back*back)
def garment(y,a,side=1):
    progress=min(1,max(0,(226-y)/440))
    r=53+29*progress**.76
    folds=[(149,17,.17,13),(105,-15,.2,10),(43,24,-.14,19),(-54,-20,.26,20),(-163,17,.31,26),(-221,-10,.22,21),(-248,16,.22,13),(-279,-15,.26,14)]
    for i,(yy,lean,depth,w) in enumerate(folds):
        h=y-yy-lean*sin(a+i*1.44)-6*sin(2*a+i)-4*sin(a*3.2+i)
        r+=w*depth*(g(h/w)-1.78*g((h+w*.92)/(w*.64)))*(.75+.48*sin(a+i*3))
    r+=1.7*sin(6*a+.015*y)+1.2*sin(9*a-.021*y)+1.6*sin(3*a+.031*y)
    return r
def make_sleeve():
    ys=np.concatenate((np.linspace(-1010,-300,25),np.linspace(-290,-60,36),np.linspace(-55,182,54)))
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
seam([(336,272,1297),(334,276,1301),(330,292,1315),(321,305,1330),(310,317,1341),(296,329,1352),(282,343,1362),(269,353,1369),(259,363,1364),(254,372,1358),(249,381,1346)])
seam([(357,272,1303),(352,288,1318),(349,305,1333),(344,328,1344),(342,347,1353),(339,362,1356),(337,379,1358),(332,397,1358),(324,415,1355),(314,425,1353)])
for j,z in enumerate((1343,1315,1288,1264)):
    path=[(365,326,z-10),(363,345,z-3),(358,367,z-1),(354,383,z),(349,397,z)]
    strip('Glove finger reinforcement',touch(path),.89,welt)
seam([(318,264,1259),(312,265,1281),(314,267,1296),(328,265,1303),(344,263,1305),(361,263,1298),(377,264,1288),(383,265,1268)],1.25)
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
                d=sqrt((sqrt(x*x+(z-1.30)**2)-.294)**2+(y-.4)**2)
                color=color*(.32+.68*min(1,max(0,(d-.02)/.014)))
                if y>.28:
                    color*=1+.36*max(p.normal.z,0)
                if x<.324 and z<1.335 and y>.28:color*=np.array((.52,.62,.7))
                if z>1.335 and x<.286:color*=np.array((1.19,1.21,1.17))
            v.append(tuple(p.co));n.append(tuple(p.normal));c.append(color);t.append((rough+.064*k+.057*m,0))
        f.extend([tuple(count+i for i in tri.vertices) for tri in me.loop_triangles if tri.area>1.e-13])
    return [np.asarray(q) for q in (v,n,c,t,f)]
v,n,c,t,f=bake()
print('per side',len(v),len(f),flush=True)
for o in list(s.objects):b.data.objects.remove(o,do_unlink=True)
def mirrored(side):
    p=v.copy();nor=n.copy()
    p[:,0]*=side;nor[:,0]*=side
    a=(-.061 if side==-1 else -.021)*np.clip((v[:,1]-.065)/.18,0,1)
    h=p[:,2]-1.3
    p[:,0],p[:,2]=np.cos(a)*p[:,0]-np.sin(a)*h,np.sin(a)*p[:,0]+np.cos(a)*h+1.3
    nor[:,0],nor[:,2]=np.cos(a)*nor[:,0]-np.sin(a)*nor[:,2],np.sin(a)*nor[:,0]+np.cos(a)*nor[:,2]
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
dest=root/'sailor.glb'
glb.write_glb(dest,doc,data.tobytes()+index.tobytes())
meta={'origin':'authored','license':'Original project asset, no third-party inputs','author':'The Last Light project','provenance':'Custom anatomically posed Blender sculpt, voxel-remeshed leather shells with fitted fingers and cuff pieces. Catalog checked for hands/gloves. No third-party mesh incorporated. Wheel used in preview only.','sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'vertices':len(pos),'triangles':len(index),'source':'sailor.py'}
(root/'sailor.json').write_text(json.dumps(meta,indent=2))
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
wheel=glb.Glb.load(root.parents[1]/'assets/models/wheel.glb')
shaded('Wheel',wheel.accessor(0)[:,[0,2,1]]*[1,-1,1],wheel.accessor(4).reshape(-1,3),wheel.accessor(2),wheel.accessor(3))
s.world=b.data.worlds.new('Overcast');s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.089,.139,.21,1)
target=V((0,.40,1.30))
def area(p,power,w,h,c):
    d=b.data.lights.new('Softbox','AREA');d.energy=power;d.shape='RECTANGLE';d.size=w;d.size_y=h;d.color=c
    o=b.data.objects.new('Softbox',d);s.collection.objects.link(o);o.location=p
    o.rotation_euler=(target-V(p)).to_track_quat('-Z','Y').to_euler()
area((-.7,1.2,2.55),57,1.8,.52,(.59,.82,1))
area((.3,-.4,2.3),12,.9,.9,(.74,.89,1))
area((0,.03,1.56),1.6,.6,.12,(1,.56,.28))
d=b.data.cameras.new('Review');o=b.data.objects.new('Review',d);s.collection.objects.link(o);o.location=(0,-.88,1.98);s.camera=o
s.render.resolution_percentage=100;s.render.engine='CYCLES';s.cycles.samples=5;s.cycles.use_denoising=True
for label,at,lens,w,h in [('helm',V((0,.4,1.241)),18,1440,900),('pair',target,48,1600,950),('left',V((-.328,.33,1.303)),146,880,720),('right',V((.328,.33,1.278)),146,880,720)]:
    d.lens=lens
    o.rotation_euler=(at-o.location).to_track_quat('-Z','Y').to_euler()
    s.render.resolution_x=w;s.render.resolution_y=h
    s.render.filepath=str(root/(label+'.png'))
    b.ops.render.render(write_still=True)
