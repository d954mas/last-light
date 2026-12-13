"""Blender 5.2 offline authoring recipe. World is Z-up, the GLB is Y-up."""
import bpy, math, random, json, sys, struct, hashlib
from pathlib import Path
from math import pi, tau, sin, cos, exp
from mathutils import Vector
from mathutils.noise import noise
from mathutils.bvhtree import BVHTree

root=Path(__file__).resolve().parent
rng=random.Random(1407)
U=rng.uniform
V=Vector
verts=[]; faces=[]; materials=[]; smooth=[]
# RGB is linear. U carries perceptual roughness and V the lamp mask.
lime=(.63,.62,.53,.59,0)
cap=(.334,.353,.32,.4,0)
green=(.046,.095,.097,.29,0)
iron=(.042,.048,.052,.3,0)
rust=(.188,.079,.032,.42,0)
brass=(.32,.174,.054,.24,0)
tread=(.17,.186,.164,.29,0)
oak=(.265,.163,.092,.373,0)
hemp=(.426,.315,.201,.56,0)
oxide=(.184,.129,.079,.26,0)
bronze=(.412,.258,.093,.213,0)
bead=(.158,.184,.179,.181,0)
tar=(.08,.042,.024,.33,0)
rock=(.109,.124,.136,.38,0)
light=(1.,.469,.116,.16,1.)
glass=(.93,.344,.063,.19,.53)
dark=(.026,.047,.053,.18,0)
def tint(m,k):
    return (*[min(1.,c*k) for c in m[:3]],*m[3:])
def part(vs,fs,m,soft=False):
    offset=len(verts);verts.extend(V(v) for v in vs)
    for f in fs:
        for j in range(1,len(f)-1):
            faces.append((offset+f[0],offset+f[j],offset+f[j+1]))
            materials.append(m);smooth.append(soft)
def ring(a,r,z):
    return V((sin(a)*r,-cos(a)*r,z))
def lathe(base,levels,m,n=28,soft=False,phase=0):
    n=min(n,20)
    verts0=[V(base)+ring(phase+tau*j/n,r,z) for z,r in levels for j in range(n)]
    fs=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(len(levels)-1) for i in range(n)]
    if not soft:
        if levels[-1][0]-levels[0][0]>.08:fs.append(tuple(reversed(range(n))))
        fs.append(tuple(range(len(verts0)-n,len(verts0))))
    part(verts0,fs,m,soft)
def pole(a,b,r,m,n=6):
    n=3
    a=V(a);b=V(b);up=(b-a).normalized();u=up.orthogonal().normalized()*r;v=up.cross(u)
    section=[u*cos(tau*i/n)+v*sin(tau*i/n) for i in range(n)]
    pts=[end+q for end in (a,b) for q in section]
    fs=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    part(pts,fs,m)
quads=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(c,d,m,a=0):
    u=V((cos(a),sin(a),0))*d[0]/2;v=V((-sin(a),cos(a),0))*d[1]/2;h=V((0,0,d[2]/2))
    part([V(c)+p+q for q in (-h,h) for p in (-u-v,u-v,u+v,-u+v)],quads,m)
def slice_(a,b,ri,ro,z0,z1,m):
    part([ring(q,r,z) for z in (z0,z1) for q,r in ((a,ri),(a,ro),(b,ro),(b,ri))],quads,m)
def globe(pos,r):
    lathe(pos,[(0,.85*r),(1.4*r,.85*r)],light,5)
# The central causeway stays dry. The sharp inner boundary of the basalt hides below the stringers.
for i in range(370):
    a=U(0,tau);r=U(3.5,24)
    x=sin(a)*r*1.14;y=-cos(a)*r*.86
    if y<0 and abs(x)<2.9:continue
    h=6.49*max(.05,1-r/25)**.72+U(-.95,.83)
    if y<0 and abs(x)<5.5:h=min(h,1+(y+18)*5/14-.65)
    if r<8:h=min(h,5.22)
    radius=U(.73,2.65)
    n=rng.randint(5,7);angles=[tau*j/n+U(-.14,.14) for j in range(n)]
    rr=[radius*U(.8,1.25)for j in range(n)]
    tilt=U(-.5,.5)
    vs=[(x+sin(q)*w*k+(h-z)*tilt,y-cos(q)*w*k,z+U(-.37,.37)) for z,k in ((-4,1.32),(h-.53,.94),(h,.73)) for q,w in zip(angles,rr)]
    fs=[(j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k) for j in range(2) for k in range(n)]
    fs.append(tuple(range(2*n,3*n)))
    if i%4 or r>15:part(vs,fs,tint(rock,U(.49,1.16)))
    else:U(.49,1.16)
lathe((0,0,0),[(-4,6.65),(4.78,5.5),(5.96,5.23)],rock,48)
lathe((0,0,0),[(5.67,5.28),(6,5.28)],cap,48)
for p in verts:
    if abs(p.x)<1.46 and p.y< -4.01:
        p.z=min(p.z,1+(p.y+18)*5/14-.07)
box((0,-26.5,.83),(3.51,17,.34),oak)
for side in (-1,1):
    for k in range(9):
        x=side*1.72;y=-34.78+2.05*k
        lathe((x,y,0),[(-1,.172),(1.45,.158)],tar,5)
        if k in (1,7):
            pole((x,y,1.39),(x,y,2.34),.052,iron)
            globe((x,y,2.36),.168)
    pole((side*1.39,-18,2),(side*1.39,-4,7),.063,green)
    for k in range(8):
        z=1+k*.625;y=-18+k*1.75
        pole((side*1.39,y,z),(side*1.39,y,z+1),.055,green)
        if k in (0,4):globe((side*1.39,y,z+1.1),.142)
for j in range(32):
    y=-18+j*14/32;z=1+(j+1)*5/32
    box((0,y+7/32,z*.5),(2.96,14/32,z),cap)
lathe((0,0,0),[(6,3.16),(6.38,3.16),(6.45,3.04)],green,64)
for j in range(24):
    h=6.45+j*.96
    lathe((0,0,0),[(h,3.001),(h+.96,3.001)],lime,64,True)
for h in (7,13.75,21.75,29.1):
    lathe((0,0,0),[(h,3.024),(h+.095,3.024),(h+.15,3)],cap,64)
for j in range(12):
    a=j*pi/2;h=6+j*2
    z=h+1.57
    def trim(dx,dz,r,w,d,h,m):
        c=ring(a,r,z+dz)+V((cos(a),sin(a),0))*dx
        box(c,(w,d,h),m,a)
    trim(0,0,3,.87,.19,1.56,green)
    trim(0,0,3.108,.64,.04,1.28,glass if j%3!=1 else dark)
    trim(0,0,3.144,.056,.033,1.29,iron)
for j in range(96):
    a=tau*j/32;b=tau*(j+1)/32;h=6+j/4
    p=[ring(a,3,h),ring(a,4.95,h),ring(b,4.95,h+.25),ring(b,3,h+.25)]
    part(p+[p[1]-V((0,0,.16)),p[2]-V((0,0,.16))],[(0,1,2,3),(1,4,5,2)],tread)
    pole(ring(a,4.89,h+1.04),ring(b,4.89,h+1.29),.052,green)
    if j%2==0:
        pole(ring(a,4.89,h-.08),ring(a,4.89,h+1.04),.055,green)
        if j%8==0 and j:globe(ring(a,4.89,h+1.03),.115)
lathe((0,0,0),[(29.3,3.01),(29.84,3.23),(30,3.23)],green,64)
for j in range(48):
    a=tau*j/48;b=tau*(j+1)/48
    if j<33: part([ring(a,3.,30),ring(a,5.09,30),ring(b,5.09,30),ring(b,3.,30),ring(a,5.09,29.79),ring(b,5.09,29.79)],[(0,1,2,3),(1,4,5,2)],cap)
    if j%3==0:pole(ring(a,5,29.84),ring(a,5,31.12),.059,green)
    pole(ring(a,5,31.12),ring(b,5,31.12),.052,iron)
lathe((0,0,0),[(30,2.48),(30.33,2.48),(30.42,2.21),(31.57,2.21),(31.73,2.41),(31.86,2.41)],green,48)
lathe((0,0,0),[(31.86,1.37),(32.08,1.6),(33.91,1.6),(34.14,1.38)],light,48)
for j in range(16):
    a=tau*j/16
    pole(ring(a,2.13,31.83),ring(a,2.13,34.3),.074,iron,6)
lathe((0,0,0),[(34.16,2.52),(34.37,2.51),(35.48,.62),(35.85,.22),(36.08,.217),(36.22,.078),(37.72,.054)],green,32)

def bake():
    bvh=BVHTree.FromPolygons(verts,faces,all_triangles=True)
    if '--check' in sys.argv:raise SystemExit(0)
    directions=[V((cos(j*2.4),sin(j*2.4),.39+j*.185)).normalized() for j in range(7)]
    ao_cache={}
    def ambient(i,n):
        k=(i,*[round(q*8) for q in n])
        if k in ao_cache:return ao_cache[k]
        p=verts[i]+n*.012
        ax=n.orthogonal().normalized();ay=n.cross(ax)
        hits=[bvh.ray_cast(p,ax*d.x+ay*d.y+n*d.z,.91)[3] for d in directions]
        ao_cache[k]=1-.79*sum(1-dist/.91 for dist in hits if dist is not None)/len(hits)
        return ao_cache[k]
    vv=bytearray();ii=bytearray();cache={};lo=[999]*3;hi=[-999]*3
    cols=[]
    pools=[V((side*1.72,-34.78+2.05*k,2.49)) for side in (-1,1) for k in (1,7)]
    pools+=[V((side*1.39,-18+7*k,2.23+2.5*k)) for side in (-1,1) for k in (0,1)]
    glow_cache={}
    def lantern(v,n):
        x,y,z=v
        key=(round(x*15),round(y*15),round(z*15))
        if key not in glow_cache:
            if y<-8:
                lamps=pools
            elif z>5.5:
                j=round((z-7.1)/2)
                lamps=[ring(k*pi/2,4.89,7.1+k*2) for k in (j-1,j,j+1) if 0<k<12]
                lamps+=[ring(k*pi/2,3.16,7.57+2*k) for k in (j-1,j,j+1) if 0<=k<12 and k%3!=1]
            else:lamps=[]
            glow_cache[key]=sum(exp(-1.24*(v-q).length_squared) for q in lamps if (v-q).length_squared<7)
        return glow_cache[key]*(.65+.35*max(0,n.z))
    for tri,m,soft in zip(faces,materials,smooth):
        p,q,r=[verts[i] for i in tri]
        normal=(q-p).cross(r-p).normalized()
        for i in tri:
            v=verts[i];x,y,z=v
            n=V((x,y,0)).normalized() if soft and abs(normal.z)<.9 else normal
            ao=ambient(i,n) if not m[4] else 1
            f=noise(V((x*2.7,y*2.9,z*1.4)))
            base=m[:3]
            if m==lime:
                f=noise(V((x*7.1,y*7.1,z*.51)))+.55*noise(V((x*1.7,y*1.7,z*2)))
                if f<-.35:base=(.422,.406,.35)
                f*=.64
            if m in (iron,green) and f<-.33:base=rust[:3]
            if m[3]==rock[3]:
                shore=noise(V((x*.6,y*.6,z*.31)))
                if z<.91+.55*shore:base=(.041,.073,.068)
                elif z<1.52+.43*shore:base=(.137,.144,.119)
                elif shore>.24:base=(.169,.155,.139)
                if n.z>.6:ao*=1.18
            if 0.94<z<1.03 and y< -18 and abs(x)<1.85:
                f=noise(V((x*1.83,y*15.84,z*5.67)))+.22*noise(V((x*.38,y*2.58,z)))
                ao*=.87+.14*min(1.,abs(x)/1.26)
            k=(max(.21,.85+.48*f)*ao if not m[4] else 1)
            lit=lantern(v,n) if not m[4] else 0.
            rgb=[min(1.,max(.014,c*k)*(1+lit*t)) for c,t in zip(base,(1.95,.74,.19))]
            cols.append((*rgb,1))
            glow=m[4] if m[4] else min(.055,lit*.078*ao)
            a,b,c=n
            key=struct.pack('<11f',x,z,-y,a,c,-b,*rgb,max(.09,min(1,m[3]+.1*f)),glow)
            if key not in cache:
                cache[key]=len(cache);vv.extend(key)
                for j,val in enumerate((x,z,-y)):
                    lo[j]=min(lo[j],val);hi[j]=max(hi[j],val)
            ii.extend(struct.pack('<I',cache[key]))
    attrs={'POSITION':0,'NORMAL':1,'COLOR_0':2,'TEXCOORD_0':3}
    access=[dict(bufferView=0,byteOffset=o,componentType=5126,count=len(cache),type=t) for o,t in [(0,'VEC3'),(12,'VEC3'),(24,'VEC3'),(36,'VEC2')]]
    access[0].update(min=lo,max=hi)
    access.append(dict(bufferView=1,componentType=5125,count=len(ii)//4,type='SCALAR'))
    meta=dict(asset=dict(version='2.0',generator='Last Light | Blender island_far.py'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],meshes=[dict(primitives=[dict(attributes=attrs,indices=4)])],accessors=access,buffers=[dict(byteLength=len(vv)+len(ii))],bufferViews=[dict(buffer=0,byteLength=len(vv),byteStride=44,target=34962),dict(buffer=0,byteOffset=len(vv),byteLength=len(ii),target=34963)])
    data=json.dumps(meta).encode();data+=b' '*(-len(data)%4)
    glb=struct.pack('<4s4I',b'glTF',2,28+len(data)+len(vv)+len(ii),len(data),0x4e4f534a)+data+struct.pack('<II',len(vv)+len(ii),0x004e4942)+vv+ii
    (root/'island_far.glb').write_bytes(glb)
    info={'source':'island_far.py','origin':'Original Blender authoring for The Last Light, no external assets','license':'Project-owned original work','sha256':hashlib.sha256(glb).hexdigest(),'triangles':len(faces),'vertices':len(cache),'bounds':[lo,hi],'attributes':attrs,'texcoord':['roughness','emission'],'export':'Blender 5.2 --background --factory-startup -P island_far.py'}
    (root/'island_far-provenance.json').write_text(json.dumps(info,indent=2))
    print(info)
    return cols
cols=bake()
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.refresh_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
s.cycles.device='GPU';s.cycles.samples=8
mesh=bpy.data.meshes.new('Breakwater')
mesh.from_pydata(verts,[],faces);mesh.update()
ob=bpy.data.objects.new('Tower',mesh);s.collection.objects.link(ob)
tint_attr=mesh.color_attributes.new(name='Patina',type='FLOAT_COLOR',domain='CORNER')
for i,c in enumerate(cols):tint_attr.data[i].color=c
for name,em in [('Stone',0.),('Lamp',5.)]:
    m=bpy.data.materials.new(name);m.use_nodes=True
    t=m.node_tree;n=t.nodes.get('Principled BSDF')
    v=t.nodes.new('ShaderNodeVertexColor');v.layer_name='Patina'
    t.links.new(v.outputs[0],n.inputs['Base Color'])
    if em:t.links.new(v.outputs[0],n.inputs['Emission Color']);n.inputs['Emission Strength'].default_value=em
    mesh.materials.append(m)
for i,m in enumerate(materials):mesh.polygons[i].material_index=int(m[4]>0)
s.world=bpy.data.worlds.new('Cloud');s.world.color=(.12,.19,.28)
bpy.ops.object.light_add(type='SUN',location=(12,-20,19));sun=bpy.context.object
sun.rotation_euler=(.63,-.48,-.64);sun.data.energy=2.4;sun.data.angle=.3
bpy.ops.object.camera_add();s.camera=bpy.context.object
s.render.resolution_percentage=100;s.render.resolution_x=760;s.render.resolution_y=880
for name,p,target,lens in [('island_far',(-22,-130,2),(0,0,15),93)]:
    s.camera.location=p;s.camera.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler();s.camera.data.lens=lens
    s.render.filepath=str(root/(name+'-preview.png'))
    bpy.ops.render.render(write_still=True)
