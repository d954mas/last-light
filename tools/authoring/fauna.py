"""Render and export two pelagic creatures from Blender, using Studio's GLB writer."""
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

def cap(off,count,steps):
    end=off+count*(steps-1)
    for k in range(1,count-1):
        faces.append((off,off+k+1,off+k))
        faces.append((end,end+k,end+k+1))
def spline(rows,steps):
    arr=np.asarray(rows,dtype=float);result=[]
    for k in range(steps):
        u=k/(steps-1)*(len(arr)-1)
        j=min(len(arr)-2,int(u));t=u-j
        a,h,c,d=arr[max(0,j-1)],arr[j],arr[j+1],arr[min(j+2,len(arr)-1)]
        result.append(.5*(2*h+(-a+c)*t+(2*a-5*h+4*c-d)*t*t+(-a+3*h-3*c+d)*t*t*t))
    return result
def frame(d,ref):
    v=d.cross(Vector(ref)).normalized()
    return v.cross(d).normalized(),v
def cup(p,d,t,r,hue):
    u,v=frame(d,t)
    off=len(vertices);count=7
    for j,(height,size,brightness) in enumerate([(-.47,.94,.28),(.36,1.,.88),(.49,.60,1.2),(.07,.29,.061)]):
        for k in range(count):
            a=tau*k/count
            pos=p+r*(u*cos(a)*size*1.10+v*sin(a)*size+d*height)
            w=brightness*hue*U(.86,1.13)
            add(pos,(w*.32,w*.143,w*.103),.31,.042*w if j==2 else 0)
        if j:bridge(off+(j-1)*count,count)
    cap(off,count,4)
def arm(rows,key,steps=56,count=14):
    off=len(vertices)
    cups=[];rings=spline(rows,steps)
    positions=[Vector(r[:3]) for r in rings]
    for i,(_,_,_,r) in enumerate(rings):
        p=positions[i];r=float(r)
        t=(positions[min(steps-1,i+1)]-positions[max(0,i-1)]).normalized()
        u,v=frame(t,(0,0,1))
        twist=.73*sin(4.8*i/steps+key)+.19*sin(8*i/steps+key*.36)
        for j in range(count):
            a=tau*j/count
            d=u*cos(a+twist)+v*sin(a+twist)
            m=sample(*(p+d*r))
            f=.99+.034*sin(i*2.29+cos(a)*2.5)+.033*cos(5*a+sin(i*.33))+.029*m
            skin=(1+.65*m+.17*sin(3*a+i*.61))
            h=g((abs(cos(a*.5))-1)/.044)
            e=g((cos(a)-.61)/.084)*(.6+.36*sin(i*.7+key))**3
            add(p+d*r*f,((.060+.097*h)*skin,(.026+.039*h)*skin,(.043+.025*h)*skin),.18+.1*h+.034*m,e*.46)
        if i:bridge(off+(i-1)*count,count)
        if i>6 and i<steps-4 and (i%3==1 or (i>=steps-14 and i%3==0)):
            for side in (-1,1):
                a=twist+side*.365
                d=u*cos(a)+v*sin(a)
                cups.append((p+r*d,d,t,r*min(.32,(positions[i+1]-p).length*1.22/r),U(.65,1.1)))
    cap(off,count,steps)
    for args in cups:cup(*args)
def kraken():
    arm([(-6,-3,-1,1.44),(-6.9,.4,-1,1.04),(-7.5,2,-.52,.82),(-9.1,3,-.1,.66),(-10.4,4.6,.1,.46),(-10.5,6.3,0,.33),(-9.8,7,-.46,.22),(-8.95,6.85,-.6,.12),(-8.8,6.1,-.3,.018)],.35)
    arm([(-3.5,-3,-2,1.73),(-4.5,.7,-1,1.37),(-4.2,3,-.3,1.06),(-3.55,5.4,.25,.91),(-4.3,7.8,.8,.68),(-5.6,9.1,1,.53),(-5.8,10.55,.5,.39),(-4.72,11.05,.2,.23),(-3.9,10.74,.3,.14),(-3.8,10.04,.6,.07),(-4.28,9.8,.7,.012)],2.)
    arm([(-.6,-3,1,1.4),(-1.2,.36,2,1.05),(-.95,2.3,2.5,.82),(.44,3.66,2.8,.68),(1.06,5.23,2.25,.57),(.68,6.76,1.56,.40),(-.42,7.6,1.38,.31),(-1.46,7.26,1.6,.21),(-1.8,6.35,2,.13),(-1.4,5.84,2.2,.068),(-.87,6.02,2.36,.015)],4.22)
    arm([(3,-3,-2,1.83),(4.2,.38,-.8,1.5),(5.29,2.44,-.21,1.22),(5.47,4.47,0,1.),(4.5,6.4,0,.84),(4.56,8.46,.1,.62),(6.08,9.72,.4,.49),(7.8,9.73,.9,.36),(8.75,8.57,1,.27),(8.38,7.46,1.3,.15),(7.51,7.37,1.44,.072),(7.44,8,1.2,.018)],1.3)
    arm([(6.17,-3,1,1.31),(6.67,.4,2,.92),(8.46,1.85,2.33,.66),(10.26,2.68,2,.44),(11.17,4.23,1.5,.31),(11.,5.78,1.6,.16),(10.34,6.38,1.6,.02)],3.73)
def prong(rows,steps,count,style):
    pts=spline(rows,steps)
    pos=[Vector(r[:3]) for r in pts]
    off=len(vertices)
    for i,(_,_,_,h,w) in enumerate(pts):
        h=float(h);w=float(w);p=pos[i];t=(pos[min(i+1,steps-1)]-pos[max(0,i-1)]).normalized()
        u,v=frame(t,(0,1,0))
        for j in range(count):
            a=tau*j/count
            d=h*cos(a)*u+w*sin(a)*v
            k=U(.72,1.3)
            if style=='eye':add(p+d,(.008,.104,.141),.122,1.1)
            else:
                e=.59 if j==0 and style=='horn' else .14 if j==0 and style=='tail' else 0
                add(p+d,(.019*k,.046*k,.063*k),.21,e)
        if i:bridge(off+(i-1)*count,count)
    cap(off,count,steps)
def manta():
    count=64;steps=105;off=len(vertices)
    for i in range(steps):
        z=10.8*sin(((i/(steps-1))-.5)*pi*.995)
        a=abs(z)/10.8
        lead=3.95-8.31*a**1.58+.26*g((a-.18)/.12)
        back=-4.21+2.7*(sin(pi*a)**.79)-.18*a
        width=max(.065,(lead-back)*.5)
        center=(lead+back)*.5
        for k in range(count):
            t=k*tau/count;x=center+cos(t)*width
            u=(cos(t)+1)/2
            f=sample(x*1.2,abs(z)*.78,4)
            muscle=.82*g(a/.208)*(.72+.28*u)
            h=(.43*(1-a)**.67+muscle)*sin(t)*(.68+.57*u)
            wave=.24*sin(a*5.2)-1.17*a*a+2.5*a**5
            folds=.16*a*sin(9*abs(z)+3*x)*(1-u)**2*(1-a)
            y=wave+h+folds+.34*g((u-.63)/.39)*sin(pi*a)-.22*(1-u)*a
            crease=.22*g((a-.092)/.046)*g((x-.65)/2.2)
            y+=crease*max(0,sin(t))
            m=(1+.45*f+.11*sin(7*x+5*abs(z)))
            belly=max(0,-sin(t))
            c=(.012+.069*belly,.031+.087*belly,.049+.099*belly)
            tracery=.66*g((u-.8+.15*sin(6*a))/ .021)*g((a-.45)/.35)
            tracer=.54*g((u-.52-.17*sin(4*a))/.023)*g((a-.52)/.38)
            flecks=.58*g((sin(5*abs(z)+x*.25)-.98)/.18)*g((u-.32-.09*sin(7*a))/.048)
            rim=.41*g((u-.98)/.017)*g((a-.7)/.34)
            e=min(.86,tracery+tracer+flecks+rim)
            add(Vector((x,y,z)),tuple(q*m for q in c),.215+.06*f,e)
        if i:bridge(off+(i-1)*count,count)
    cap(off,count,steps)
    for side in [-1,1]:
        prong([(2.35,.07,1.38*side,.41,.53),(3.43,.15,1.91*side,.59,.53),(4.18,.22,2.19*side,.47,.45),(5.11,.52,2.23*side,.35,.29),(5.99,.72,1.81*side,.25,.23),(6.6,.69,1.18*side,.125,.116),(6.77,.51,.78*side,.012,.013)],24,14,'horn')
        prong([(3.13,.52,2.32*side,.055,.081),(3.49,.54,2.36*side,.163,.2),(3.66,.499,2.38*side,.024,.021)],8,10,'eye')
        prong([(-.5,.77,.48*side,.08,.065),(-1.54,1.02,.39*side,.34,.24),(-2.46,1.35,.32*side,.45,.15),(-3.38,1.65,.21*side,.21,.092),(-4.25,2.1,.13*side,.014,.012)],17,10,'fin')
    prong([(-2.32,-.11,0,.61,.72),(-4.01,.04,0,.38,.34),(-5.46,.15,.26,.226,.211),(-7.12,-.18,.86,.153,.141),(-8.9,-.53,1.06,.077,.083),(-10.7,-.3,.53,.047,.046),(-11.66,.24,-.47,.011,.011)],42,12,'tail')

def tendril():
    # Uniform axial spacing keeps the cups attached to the same skin sections during bending.
    rows=[(0,4*i,0,2.96*(1-i/14)**.86+.044) for i in range(15)]
    arm(rows,2.24,112,22)

def export(label):
    V=np.asarray(vertices,dtype='<f4')
    F=np.asarray(faces,dtype='<u2')
    C=np.array(colors,dtype='<f4')
    T=np.array(traits,dtype='<f4')
    assert len(F)*3<60000 and len(np.unique(F))==len(V)
    assert len(V)<65000 and int(F.max())<len(V)
    mesh=b.data.meshes.new(label)
    mesh.from_pydata(V[:,[0,2,1]]*[1,-1,1],[],F.tolist())
    mesh.update()
    obj=b.data.objects.new(label,mesh);s.collection.objects.link(obj)
    for poly in mesh.polygons:poly.use_smooth=True
    norm=np.empty(V.shape,dtype='<f4')
    mesh.vertices.foreach_get('normal',norm.ravel())
    N=np.ascontiguousarray(norm[:,[0,2,1]]*[1,1,-1],dtype='<f4')
    assert np.linalg.norm(N,axis=1).min()>.98
    assert np.isfinite(V).all() and np.isfinite(N).all()
    doc={'asset':{'version':'2.0','generator':'Blender Cycles / AI Studio'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0,'name':label}],'accessors':[],'bufferViews':[]}
    data=bytearray()
    for i,(arr,typ) in enumerate([(V,'VEC3'),(N,'VEC3'),(np.ascontiguousarray(C[:,:3]),'VEC3'),(T,'VEC2'),(F.ravel(),'SCALAR')]):
        doc['bufferViews'].append({'buffer':0,'byteOffset':len(data),'byteLength':arr.nbytes,'target':34963 if i==4 else 34962})
        acc={'bufferView':i,'componentType':5123 if i==4 else 5126,'count':len(arr),'type':typ}
        if not i:acc.update(min=V.min(axis=0).tolist(),max=V.max(axis=0).tolist())
        doc['accessors'].append(acc)
        data.extend(arr.tobytes())
    doc['buffers']=[{'byteLength':len(data)}]
    doc['meshes']=[{'primitives':[{'attributes':{'POSITION':0,'NORMAL':1,'COLOR_0':2,'TEXCOORD_0':3},'indices':4,'mode':4}]}]
    dest=root/(label+'.glb')
    glb.write_glb(dest,doc,data)
    meta={'origin':'authored','license':'Original project asset, no third-party assets','author':'The Last Light project','provenance':'Original Blender 5.2 geometry, linear skin pigment and optical coefficients generated in fauna.py. No catalog mesh incorporated.','sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),'vertices':len(V),'triangles':len(F),'min':V.min(axis=0).tolist(),'max':V.max(axis=0).tolist(),'roughness':[float(T[:,0].min()),float(T[:,0].max())],'emission':[0,float(T[:,1].max())]}
    (root/(label+'.json')).write_text(json.dumps(meta,indent=2))
    print(meta,flush=True)
    if label=="tendril":return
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
    area((-5,8,13),4900,19,2,(.59,.82,1))
    area((4,-4,13),2100,7,4,(.74,.89,1))
    area((10,-6,5),740,2,.7,(1,.57,.3))
    d=b.data.cameras.new('Review');d.type='ORTHO';d.ortho_scale=25.8
    o=b.data.objects.new('Review',d);s.collection.objects.link(o)
    s.render.resolution_x=1400;s.render.resolution_y=850;s.render.resolution_percentage=100
    s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True
    if label=='kraken':
        target=Vector((0,0,4.98))
        o.location=(.5,-32,6)
        b.ops.mesh.primitive_plane_add(size=5000,location=(0,0,-.06))
        water=b.data.materials.new('Surface');water.use_nodes=True;water.node_tree.nodes.get("Principled BSDF").inputs[0].default_value=(.022,.056,.078,1)
        b.context.object.data.materials.append(water)
    else:
        target=Vector((-.85,0,0))
        o.location=(10,-24,16)
        obj.rotation_euler=(.12,-.06,-.46)
        d.ortho_scale=25.
    o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler();s.camera=o
    s.render.filepath=str(root/(label+'.png'))
    b.ops.render.render(write_still=True)

for build in (kraken,manta,tendril):
    vertices.clear();faces.clear();colors.clear();traits.clear()
    for ob in list(s.objects):b.data.objects.remove(ob,do_unlink=True)
    build()
    print(build.__name__,len(vertices),len(faces)*3,flush=True)
    export(build.__name__)
