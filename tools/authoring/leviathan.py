"""Render and export the arched pelagic leviathan from Blender, using Studio's GLB writer."""
from pathlib import Path
from math import pi, tau, cos, sin, sqrt, exp
import hashlib, json, random
import bpy as b
import numpy as np
from mathutils import Vector, noise
from ai_studio.assets.tools.blender.lib import glb
root=Path(__file__).resolve().parent
rng=random.Random(173)
U=rng.uniform
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
vertices=[]
colors=[]
traits=[]
faces=[]
def add(p,c,r,e=0):
    vertices.append(tuple(p));colors.append((*c,1));traits.append((r,e))
    return len(vertices)-1
def bridge(first,n):
    for k in range(n):
        i=first+k; j=first+(k+1)%n
        faces.extend([(i,j,i+n),(j,j+n,i+n)])
def g(q):return exp(-q*q)
def sample(x,y,z):
    return noise.noise(Vector((x,y,z)),noise_basis='PERLIN_NEW')
def skin(x,t):
    a=x/14
    h=max(0,1-a*a)
    ring=h**.60
    up=cos(t); front=sin(t)
    cz=.285*sin(x*.275)-.02*x
    cy=-.295-2.43*a*a+.092*sin(x*.5)
    ry=3.60*ring*(1-.055*a)
    rz=3.52*ring*(1-.095*a)
    p=Vector((x,cy+up*ry,cz+front*rz))
    n=Vector((.38*a+.26*a*up,up,front)).normalized()
    m=sample(x*.44,p.y*.83,p.z*.83)
    f=sample(1.6*x,2.2*p.y,2.2*p.z)
    micro=sample(4.2*x,6.4*p.y,6.4*p.z)
    fold=t+.068*sin(x*.56+1.7*t)+m*.048+.03*sin(x*.84-t*4.)
    flank=abs(fold)
    keel=.38*g(fold/.118)+.124*g((flank-.235)/.093)+.077*g((flank-.52)/.12)
    furrow=sin(31*fold+.45*sin(x*1.54)+f*.66)
    accent=g((flank-.49)/.37)
    wrinkles=-.075*g((furrow+.92)/.22)*(.35+.65*accent)
    score=sin(x*4.72+7.4*abs(t)+m*2.84+.7*sin(x*2.8-t))
    pleat=g((score+.9)/.25)*g((flank-.75)/.61)
    relief=keel+wrinkles+.13*m+.055*f+.028*micro-.063*pleat
    p+=n*relief*ring
    base=(.019+.011*(1-up))*(1+.59*m+.42*f+.37*micro)*(1-.47*pleat)
    base*=.89+.12*furrow
    line=max(g((flank-.38)/.024),.74*g((flank-.82)/.022))
    light=line*(.14+.69*g((x-2.2)/2.5)+.65*g((x+4.4)/3.3))*max(0,min(1,.45+2.16*f+.56*m))
    c=(base*.66,base*.99+.034*light,base*1.09+.038*light)
    return p,n,c,.20+.043*f+.045*pleat+.022*micro,light
nx=305; nt=138
for i in range(nx):
    x=13.994*sin((i/(nx-1)-.5)*pi)
    for j in range(nt):
        t=(j/nt-.5)*tau
        t-=.415*sin(t)
        p,n,c,r,e=skin(x,t)
        add(p,c,r,e)
    if i:bridge((i-1)*nt,nt)
for j in range(1,nt-1):
    a=(nx-1)*nt
    faces.append((0,j+1,j))
    faces.append((a,a+j,a+j+1))
def frame(normal):
    u=Vector((1,0,0))
    v=normal.cross(u).normalized()
    return v.cross(normal),v
def scale(x,t,size):
    p,n,_,_,_=skin(x,t)
    u,v=frame(n)
    off=len(vertices)
    count=12
    lean=U(.38,.86)
    m=U(.65,1.36)
    for j,(d,r) in enumerate([(-.25,1.06),(.14,.91),(.36,.65),(.72,.31),(.96,.055)]):
        for k in range(count):
            angle=tau*k/count
            point=p+size*(u*(cos(angle)*r*.83+lean*d)+v*(sin(angle)*r*.32)+n*(d+U(-.047,.047)))
            val=(.007+.010*d*d+.004*U(0,1))*m
            add(point,(val*.74,val,val*1.14),.21+.04*sin(angle*3),0)
        if j:bridge(off+(j-1)*count,count)
    top=off+4*count
    for j in range(1,count-1): faces.append((top,top+j,top+j+1))
for row in [-1,0,1]:
    for j in range(28):
        x=-10.6+.764*j+U(-.11,.11)
        t=row*.265+.04*sin(x*.54)
        size=U(.32,.83 if row==0 else .49)*(.46+.54*g(x/8))
        if row==0 and 3<x<6:size*=1.55
        scale(x,t,size)
def barnacle(x,t,r):
    p,n,_,_,_=skin(x,t)
    u,v=frame(n)
    m=U(.35,1.27)
    off=len(vertices); count=8
    for j,(d,w,tone) in enumerate([(-.48,1.13,.036),(.12,1,.125),(.73,.58,.295),(.69,.32,.10),(.25,.22,.012)]):
        for k in range(count):
            a=tau*k/count
            ri=w*U(.85,1.14)
            point=p+r*(u*(ri*cos(a)+.18*d)+v*ri*sin(a)+n*(d+U(-.12,.12)))
            val=m*tone*U(.66,1.08)
            add(point,(val,val*.95,val*.78),.36)
        if j:bridge(off+(j-1)*count,count)
    top=off+4*count
    for j in range(1,count-1): faces.append((top,top+j,top+j+1))
for i in range(27):
    x=U(-9,9);t=rng.choice([-1,1])*U(.3,1.28)
    for j in range(13):
        barnacle(x+rng.gauss(0,.31),t+rng.gauss(0,.073),.034+.12*U(0,1)**2)
V=np.asarray(vertices,dtype='<f4')
F=np.asarray(faces,dtype='<u2')
C=np.array(colors,dtype='<f4')
T=np.array(traits,dtype='<f4')
V[:,1]=np.interp(V[:,1],[V[:,1].min(),V[:,1].max()],[-4,4])
V[:,2]*=3.8/np.abs(V[:,2]).max()
assert len(V)<65000 and int(F.max())<len(V)
mesh=b.data.meshes.new('Stormback')
mesh.from_pydata(V[:,[0,2,1]]*[1,-1,1],[],F.tolist())
mesh.update()
obj=b.data.objects.new('Stormback',mesh);s.collection.objects.link(obj)
for poly in mesh.polygons:poly.use_smooth=True
norm=np.empty(V.shape,dtype='<f4')
mesh.vertices.foreach_get('normal',norm.ravel())
N=np.ascontiguousarray(norm[:,[0,2,1]]*[1,1,-1],dtype='<f4')
assert np.linalg.norm(N,axis=1).min()>.98
assert np.isfinite(V).all() and np.isfinite(N).all()
doc={'asset':{'version':'2.0','generator':'Blender Cycles / AI Studio'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':'Stormback'}],'accessors':[],'bufferViews':[]}
data=bytearray()
for i,(arr,typ) in enumerate([(V,'VEC3'),(N,'VEC3'),(np.ascontiguousarray(C[:,:3]),'VEC3'),(T,'VEC2'),(F.ravel(),'SCALAR')]):
    doc['bufferViews'].append({'buffer':0,'byteOffset':len(data),'byteLength':arr.nbytes,'target':34963 if i==4 else 34962})
    acc={'bufferView':i,'componentType':5123 if i==4 else 5126,'count':len(arr),'type':typ}
    if not i:acc.update(min=V.min(axis=0).tolist(),max=V.max(axis=0).tolist())
    doc['accessors'].append(acc)
    data.extend(arr.tobytes())
doc['buffers']=[{'byteLength':len(data)}]
doc['meshes']=[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'COLOR_0':2,'TEXCOORD_0':3},'indices':4,'mode':4}]}]
dest=root/'leviathan.glb'
glb.write_glb(dest,doc,data)
meta={'origin':'authored','license':'Original project asset, no third-party assets','author':'The Last Light project','provenance':'Original Blender 5.2 geometry, linear skin pigment and optical coefficients generated in leviathan.py. No catalog mesh incorporated.','sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'vertices':len(V),'triangles':len(F),'min':V.min(axis=0).tolist(),'max':V.max(axis=0).tolist(),'roughness':[float(T[:,0].min()),float(T[:,0].max())],'emission':[0,float(T[:,1].max())]}
(root/'leviathan.json').write_text(json.dumps(meta,indent=2))
print(meta,flush=True)
def attribute(name,values):
    a=mesh.color_attributes.new(name=name,type='FLOAT_COLOR',domain='POINT')
    a.data.foreach_set('color',np.asarray(values,dtype='<f4').ravel())
attribute('Pigment',C)
attribute('Glow',np.stack((T[:,1]*.055,T[:,1]*.81,T[:,1],np.ones(len(T))),axis=1))
attribute('Microfacet',np.stack((T[:,0],T[:,0],T[:,0],np.ones(len(T))),axis=1))
mat=b.data.materials.new('Skin');mat.use_nodes=True;mesh.materials.append(mat)
tree=mat.node_tree
bs=tree.nodes.get('Principled BSDF')
for name,socket in [('Pigment','Base Color'),('Glow','Emission Color'),('Microfacet','Roughness')]:
    src=tree.nodes.new('ShaderNodeVertexColor');src.layer_name=name
    tree.links.new(src.outputs['Color'],bs.inputs[socket])
bs.inputs['Emission Strength'].default_value=.84
s.world=b.data.worlds.new('Overcast');s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.09,.16,.215,1)
def area(pos,power,w,h,c):
    d=b.data.lights.new('Softbox','AREA');d.energy=power;d.shape='RECTANGLE';d.size=w;d.size_y=h;d.color=c
    o=b.data.objects.new('Softbox',d);s.collection.objects.link(o);o.location=pos
    o.rotation_euler=(-Vector(pos)).to_track_quat('-Z','Y').to_euler()
area((-5,8,6),3600,19,2,(.59,.82,1))
area((4,-4,10),1400,7,4,(.74,.89,1))
area((13,-6,3),590,2,.7,(1,.57,.3))
d=b.data.cameras.new('Review');d.type='ORTHO';d.ortho_scale=29.5
o=b.data.objects.new('Review',d);s.collection.objects.link(o);o.location=(7,-28,6)
o.rotation_euler=(-o.location).to_track_quat('-Z','Y').to_euler();s.camera=o
s.render.resolution_x=1500;s.render.resolution_y=620;s.render.resolution_percentage=100
s.render.engine='CYCLES';s.cycles.samples=10;s.cycles.use_denoising=True
s.render.filepath=str(root/'leviathan.png')
b.ops.render.render(write_still=True)
