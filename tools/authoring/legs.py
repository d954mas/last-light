"""Lower half of the helmsman's storm suit in eye-relative space."""
from pathlib import Path
from math import sin,cos,tau,pi
import hashlib,json
import bpy as b, bmesh,numpy as np
from mathutils import Vector as V,noise
from mathutils.bvhtree import BVHTree
from ai_studio.assets.tools.blender.lib import glb
root=Path(__file__).resolve().parent
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
ochre=(.555,.223,.022)
hem=(.271,.094,.012)
slate=(.031,.055,.074)
rubber=(.019,.028,.036)
sole=(.009,.013,.019)
steel=(.244,.264,.261)
tape=(.316,.343,.308)
bronze=(.305,.154,.033)
vertices=[];normals=[];triangles=[];colors=[];props=[]
def make(name,vs,faces):
    me=b.data.meshes.new(name);me.from_pydata(vs,[],faces);me.update()
    ob=b.data.objects.new(name,me);s.collection.objects.link(ob)
    for p in me.polygons:p.use_smooth=True
    return ob
def form(rows,c,r,n=20,warp=None,box=1):
    vs=[];fs=[]
    for i,(x,y,z,rx,ry) in enumerate(rows):
        for j in range(n):
            a=j*tau/n
            f,dz=warp(a,z) if warp else (1,0)
            def ell(v):return abs(v)**box*(1 if v>0 else -1)
            vs.append((x+rx*ell(cos(a))*f,y+ry*ell(sin(a))*f,z+dz))
            if i:
                k=i*n+j;p=i*n+(j+1)%n
                fs.append((k-n,p-n,p,k))
    fs.extend([tuple(range(n-1,-1,-1)),tuple(range(len(vs)-n,len(vs)))])
    me=b.data.meshes.new('Suit');me.from_pydata(vs,[],fs);me.update()
    me.calc_loop_triangles()
    base=len(vertices)
    for v in me.vertices:
        vertices.append(tuple(v.co));normals.append(tuple(v.normal))
        k=noise.noise(v.co*43,noise_basis='PERLIN_NEW')
        detail=noise.noise(v.co*139,noise_basis='PERLIN_NEW')
        colors.append(np.array(c)*(.91+.31*k+.26*detail))
        props.append((r+.078*k+.052*detail,0))
    triangles.extend(tuple(base+i for i in t.vertices) for t in me.loop_triangles if t.area>1.e-12)
    b.data.meshes.remove(me)
def patch(x,y,z,dx,dy,dz,c,r=.4):
    form([(x,y,z+a*dz,dx*scale,dy*scale) for a,scale in [(-1,.89),(-.84,1),(.84,1),(1,.89)]],c,r,8,box=.31)
for side in [-1,1]:
    x=.14*side
    def boot(rows,c,r=.29,n=22):
        form([(x,y,z,w,h) for z,y,w,h in rows],c,r,n,box=.81)
    boot([(-1.6,-.018,.069,.15),(-1.595,-.017,.075,.16),(-1.575,-.016,.076,.162),(-1.566,-.016,.074,.16)],sole,.57)
    boot([(-1.576,-.016,.077,.162),(-1.57,-.016,.078,.163),(-1.565,-.016,.077,.162)],hem,.4)
    boot([(-1.566,-.016,.075,.161),(-1.553,-.016,.074,.159),(-1.542,-.016,.072,.158),(-1.526,-.016,.07,.154),(-1.512,-.023,.069,.139),(-1.5,-.044,.068,.113),(-1.477,-.06,.063,.093),(-1.449,-.07,.059,.08),(-1.427,-.074,.061,.077),(-1.412,-.074,.065,.079),(-1.40,-.074,.062,.075),(-1.346,-.074,.072,.082),(-1.25,-.074,.082,.089),(-1.205,-.074,.085,.093)],rubber)
    boot([(-1.564,.069,.072,.078),(-1.55,.073,.072,.075),(-1.53,.074,.07,.07),(-1.518,.068,.066,.067),(-1.51,.066,.054,.052),(-1.508,.066,.036,.039)],(.031,.045,.053),.315)
    for j in range(4):
        y=.015-j*.012;h=-1.504+j*.007
        patch(x,y,h,.04,.003,.003,sole)
    for z in [-1.432,-1.422,-1.223]:
        w=.086 if z> -1.3 else .064
        boot([(z-.004,-.074,w,w+.012),(z,-.074,w+.002,w+.014),(z+.004,-.074,w,w+.012)],sole,.39)
    boot([(-1.223,-.074,.087,.095),(-1.207,-.074,.089,.097),(-1.196,-.074,.087,.095)],hem,.32)
    boot([(-1.205,-.074,.089,.097),(-1.196,-.074,.09,.098),(-1.191,-.074,.088,.096)],ochre,.34)
    patch(x+side*.084,-.08,-1.205,.008,.019,.043,sole)
    patch(x+side*.085,-.079,-1.177,.009,.018,.004,hem)
    for j in range(8):
        for direction in [-1,1]:
            patch(x+direction*.073,-.098+j*.024,-1.588,.005,.007,.009,sole)
    def leg(a,z):
        return 1+.044*sin(a*6+z*13)+.035*cos(a*3-z*26)+.034*sin(z*72+3*a+side)+.028*sin(z*39-a),.012*sin(a*3+z*17)+.006*sin(a*2-z*32)
    rows=[]
    for i in range(38):
        t=i/37
        z=-1.24+t*.52
        cx=side*(.14-.044*t*t)
        cy=-.074+.029*sin(pi*t)-.04*t-.121*max(0,t-.46)/.54-.048*max(0,1-abs(t-.57)/.24)
        w=(.066+.024*t+.005*cos(t*26+side)+.003*sin(t*59))*(1-.39*max(0,t-.46)/.54)
        rows.append((cx,cy,z,w,w*1.15))
    form(rows,slate,.48,24,leg)
    form([(x,y,z,r+.002,h+.003) for x,y,z,r,h in rows[7:9]],(.052,.081,.097),.43,24,leg)
    form([(x,y,z,r+.004,h+.004) for x,y,z,r,h in rows[12:20]],(.023,.035,.046),.53,24,leg)
    for i in [12,18]:
        form([(x,y,z,r+.005,h+.006) for x,y,z,r,h in rows[i:i+2]],rubber,.32,24,leg)
def coat(a,z):
    return 1+.04*sin(7*a+z*4)+.023*sin(11*a-z*7)+.019*sin(5*a+z*27),.01*cos(5*a+z*4)+.006*sin(4*a+z*17)
coatrows=[]
for i in range(33):
    t=i/32
    z=-.947+t*.55
    w=.227-.044*t+.008*cos(17*t)+.006*sin(34*t)
    coatrows.append((0,-.158-.19*t**3,z,w,w*.70))
form(coatrows,ochre,.43,40,coat)
for i,c in [(0,hem),(2,hem),(6,tape),(7,tape),(9,hem)]:
    form([(x,y,z,w+.002,h+.002) for x,y,z,w,h in coatrows[i:i+2]],c,.39,40,coat)
def front(x,i):
    _,y,z,w,h=coatrows[i]
    a=np.arccos(x/w)
    scale,dz=coat(a,z)
    return (x,y+h*sin(a)*scale+.002,z+dz)
for delta,w,c in [(0,.021,hem),(.005,.015,ochre),(-.016,.003,bronze)]:
    form([(*front(delta,i),w,.006) for i in range(33)],c,.44,10,box=.45)
for i in range(2,31,4):
    x,y,z=front(.004,i)
    patch(x,y+.006,z,.006,.004,.006,bronze,.19)
for side in [-1,1]:
    for dx,w,c in [(.127,.043,hem),(.127,.039,ochre)]:
        form([(*front(dx*side,i),w,.016) for i in range(4,16)],c,.39,12,box=.58)
    x,y,z=front(side*.127,15)
    patch(x,y+.007,z,.047,.013,.021,hem)
    patch(x,y+.019,z,.007,.004,.007,bronze,.26)
vertices=[(x,y+.082*min(1,max(0,(-z-.975)/.45)),z) for x,y,z in vertices]
tree=BVHTree.FromPolygons(vertices,triangles,all_triangles=True)
rays=[V((cos(i*2.4),sin(i*2.4),.13+i*.14)).normalized() for i in range(10)]
for i,(p,n) in enumerate(zip(vertices,normals)):
    n=V(n)
    u=n.orthogonal().normalized();v=u.cross(n)
    start=V(p)+.002*n
    blocked=0
    for r in rays:
        hit=tree.ray_cast(start,u*r.x+v*r.y+n*r.z,.27)[3]
        if hit is not None:blocked+=1-hit/.27
    colors[i]*=1-.77*blocked/len(rays)
pos,normal,col,surf,faces=map(np.asarray,(vertices,normals,colors,props,triangles))
assert faces.size<65000 and np.linalg.norm(normal,axis=1).min()>.94

def to_game(mat):return mat[:,[0,2,1]]*[1,1,-1]
coords=to_game(pos)
data=np.column_stack([coords,to_game(normal),col,surf]).astype('<f4')
index=faces.astype('<u4')
access=[dict(bufferView=0,byteOffset=o,componentType=5126,count=len(pos),type=t) for o,t in [(0,'VEC3'),(12,'VEC3'),(24,'VEC3'),(36,'VEC2')]]
access[0].update(min=coords.min(axis=0).tolist(),max=coords.max(axis=0).tolist())
access.append(dict(bufferView=1,componentType=5125,count=index.size,type='SCALAR'))
doc=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],meshes=[dict(primitives=[dict(attributes={'POSITION':0,'NORMAL':1,'COLOR_0':2,'TEXCOORD_0':3},indices=4)])],accessors=access,buffers=[dict(byteLength=data.nbytes+index.nbytes)],bufferViews=[dict(buffer=0,byteLength=data.nbytes,byteStride=44,target=34962),dict(buffer=0,byteOffset=data.nbytes,byteLength=index.nbytes,target=34963)])
dest=root/'legs.glb'
glb.write_glb(dest,doc,data.tobytes()+index.tobytes())

meta={'origin':'authored','license':'Original project asset, no third-party inputs','author':'The Last Light project','provenance':'Hand-shaped oilskin storm jacket, fitted rain trousers and rubber sea boots in Blender. Catalog checked for boots. No external meshes or textures. Eye origin, forward -Z, ground -1.6 m.','sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'vertices':len(pos),'triangles':len(index),'source':'legs.py'}
(root/'legs.json').write_text(json.dumps(meta,indent=2))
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

shaded('Suit',pos,faces,col,surf)
s.world=b.data.worlds.new('Overcast');s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.089,.139,.21,1)
target=V((0,-.06,-1.1))
def area(p,power,w,h,c):
    d=b.data.lights.new('Softbox','AREA');d.energy=power;d.shape='RECTANGLE';d.size=w;d.size_y=h;d.color=c
    o=b.data.objects.new('Softbox',d);s.collection.objects.link(o);o.location=p
    o.rotation_euler=(target-V(p)).to_track_quat('-Z','Y').to_euler()

area((-.7,1.2,.43),86,1.8,.52,(.59,.82,1))
area((.3,-.4,.3),18,.9,.9,(.74,.89,1))
area((1,.43,-.59),15,.6,.12,(1,.56,.28))
d=b.data.cameras.new('Review');o=b.data.objects.new('Review',d);s.collection.objects.link(o);s.camera=o
s.render.resolution_percentage=100;s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.use_denoising=True
for label,loc,angle,lens in [('eye',(0,0,0),0,42),('suit',(.8,1.8,-.42),1,49)]:
    d.lens=lens;o.location=loc
    o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler() if angle else (0,0,0)
    s.render.resolution_x=800;s.render.resolution_y=800
    s.render.filepath=str(root/(label+'.png'))
    b.ops.render.render(write_still=True)
