import bpy as b, math, random, sys, os, numpy as np
from math import sin,cos,pi,tau
from mathutils import Vector
rand=random.Random(16)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
p=b.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX'
p.refresh_devices()
for d in p.devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU'
s.cycles.samples=36 if 'final' in sys.argv else 12
s.cycles.use_denoising=True
s.cycles.max_bounces=3
s.cycles.transparent_max_bounces=8
s.render.resolution_x=1280
s.render.resolution_y=720
s.render.resolution_percentage=100 if 'final' in sys.argv else 65
s.render.image_settings.file_format='PNG'
s.render.filepath=os.path.join(os.path.dirname(__file__),'frame.png')
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=0.4
b.ops.object.camera_add(location=(0,0,1.55),rotation=(pi/2-.066,0,0))
cam=s.camera=b.context.object
cam.data.angle=math.radians(80)
cam.data.clip_end=2400
def node(t,k,**kwargs):
 n=t.nodes.new(k)
 for a,v in kwargs.items():setattr(n,a,v)
 return n
def put(t,n,i,v):
 if isinstance(v,b.types.NodeSocket):t.links.new(v,n.inputs[i])
 else:n.inputs[i].default_value=v
def make(t,k,inputs={},out=0,**kwargs):
 n=node(t,'ShaderNode'+k,**kwargs)
 for i,v in inputs.items():put(t,n,i,v)
 return n.outputs[out]
def op(t,k,a,c=0):return make(t,'Math',{0:a,1:c},operation=k)
def ramp(t,a,stops):
 r=node(t,'ShaderNodeValToRGB')
 put(t,r,0,a)
 for i,(pos,col) in enumerate(stops):
  e=r.color_ramp.elements[i] if i<2 else r.color_ramp.elements.new(pos)
  e.position=pos;e.color=(*col,1)
 return r.outputs[0]
def mix(t,a,c,f):return make(t,'MixRGB',{0:f,1:a,2:c})
def noise(t,a,size,detail=5):
 return make(t,'TexNoise',{0:a,'Scale':size,'Detail':detail,'Roughness':.62})
def mat(name,col,rough=.3,metal=0):
 m=b.data.materials.new(name);m.use_nodes=True
 t=m.node_tree;n=t.nodes.get('Principled BSDF')
 n.inputs['Base Color'].default_value=(*col,1)
 n.inputs['Roughness'].default_value=rough
 n.inputs['Metallic'].default_value=metal
 return m
def worn(name,base,patch,scale,metal=.1,rough=.24):
 m=mat(name,base,rough,metal);t=m.node_tree;n=t.nodes.get('Principled BSDF')
 a=make(t,'NewGeometry')
 u=noise(t,a,scale,7)
 put(t,n,'Base Color',ramp(t,u,[(.31,patch),(.414,patch),(.43,base),(.72,tuple(i*.35 for i in base))]))
 put(t,n,'Normal',make(t,'Bump',{'Height':noise(t,a,scale*6),'Strength':.44,'Distance':.014}))
 return m
def luminous(name,col,power):
 m=mat(name,col);t=m.node_tree
 put(t,t.nodes.get('Material Output'),0,make(t,'Emission',{0:(*col,1),1:power}))
 return m
def mesh(name,v,f,m,smooth=False):
 me=b.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
 o=b.data.objects.new(name,me);s.collection.objects.link(o);me.materials.append(m)
 if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(f),dtype=bool))
 return o
def curve(name,pts,w,m):
 c=b.data.curves.new(name,'CURVE');c.dimensions='3D';c.bevel_depth=w;c.bevel_resolution=2
 sp=c.splines.new('POLY');sp.points.add(len(pts)-1)
 sp.points.foreach_set('co',np.array([(*v,1) for v in pts],np.float32).ravel())
 ob=b.data.objects.new(name,c);s.collection.objects.link(ob);c.materials.append(m)
 return ob
def lathe(x,y,levels,m,n=64):
 v=[(x+r*cos(i*tau/n),y+r*sin(i*tau/n),z) for z,r in levels for i in range(n)]
 f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(levels)-1) for i in range(n)]
 f+=[list(range(n*(len(levels)-1),len(v)))]
 return mesh(m.name,v,f,m,True)
def light(kind,loc,col,power,size,target=None):
 b.ops.object.light_add(type=kind,location=loc);o=b.context.object;o.data.color=col;o.data.energy=power
 if kind=='AREA':o.data.shape='DISK';o.data.size=size
 else:o.data.shadow_soft_size=size
 if target:o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
 return o
s.world=b.data.worlds.new('Squall');s.world.use_nodes=True
t=s.world.node_tree
a=make(t,'TexCoord',out='Normal')
z=make(t,'SeparateXYZ',{0:a},out=2)
u=make(t,'VectorMath',{0:a,1:(2,2,5)},operation='MULTIPLY')
cloud=noise(t,u,1.25,9)
sky=ramp(t,op(t,'ADD',op(t,'MULTIPLY',z,-.32),cloud),[(.27,(.35,.52,.72)),(.5,(.07,.128,.176)),(.78,(.009,.018,.033))])
put(t,t.nodes['Background'],'Color',sky)
put(t,t.nodes['Background'],'Strength',.18)
light('AREA',(-30,65,27),(.56,.8,1),12300,36,(0,7,0))
sea=mat('Cold seawater',(.003,.024,.033),.18)
t=sea.node_tree;n=t.nodes['Principled BSDF']
put(t,n,'IOR',1.337)
a=make(t,'NewGeometry')
attr=make(t,'Attribute',out='Fac',attribute_name='whitecap')
u=noise(t,a,6.25,9)
f=op(t,'ADD',attr,op(t,'MULTIPLY',u,1.02))
foam=ramp(t,f,[(.963,(0,0,0)),(1.09,(1,1,1))])
color=ramp(t,attr,[(.0,(.003,.014,.021)),(.4,(.008,.059,.072)),(.8,(.042,.23,.234))])
put(t,n,'Base Color',mix(t,color,(.48,.64,.69,1),foam))
put(t,n,'Roughness',mix(t,(.131,.131,.131,1),(.55,.55,.55,1),foam))
put(t,n,'Normal',make(t,'Bump',{'Strength':.59,'Distance':.037,'Height':noise(t,a,5,6)}))
N,M=940,990
Y,X=np.meshgrid(np.geomspace(.65,550,M),np.linspace(-1.1,1.1,N),indexing='ij')
X*=Y
rng=np.random.default_rng(747)
Z=np.zeros_like(Y);Q=Z.copy();dx=Z.copy();dy=Z.copy()
for j in range(65):
 w=35*.924**j
 theta=rng.normal(.28,.39 if j<14 else .74)
 k=tau/w; ph=(cos(theta)*Y+sin(theta)*X)*k+rng.uniform(-pi,pi)
 amp=.058/k*(1 if j<13 else .61)
 h=np.sin(ph);u=np.cos(ph)
 Z+=amp*h
 Q+=h*(.069 if j<14 else .036)
 dx-=amp*.73*u*sin(theta);dy-=amp*.73*u*cos(theta)
Z+=.53*np.sin(Y*.52-X*.16+1.7)
Z*=np.clip((Y-1)*.13,.06,1)
Z-=np.maximum(Y-50,0)*.009
def grid(n,m):
 g=np.arange(n*m).reshape(m,n)[:-1,:-1].ravel()
 return np.stack((g,g+1,g+1+n,g+n),axis=1)
water=mesh('Ocean',np.stack([X+dx,Y+dy,Z],axis=-1).reshape(-1,3).tolist(),grid(N,M).tolist(),sea,True)
wa=water.data.attributes.new('whitecap','FLOAT','POINT')
wa.data.foreach_set('value',np.asarray(Q*.62+Z*.093+.04,np.float32).ravel())

rock=worn('Basalt',(.016,.023,.031),(.004,.009,.014),.48,0,.43)
wall=worn('Limewash',(.5,.52,.49),(.21,.21,.195),.63,0,.53)
steel=worn('Black iron',(.032,.036,.039),(.12,.066,.028),4,.83,.28)
lamp=luminous('Fresnel optic',(1,.4,.078),125)
x,y=52,145
for i in range(155):
 a=rand.uniform(-1,1);d=rand.uniform(-1,1);u=x+a*28;v=y+d*12
 z=2.2+10*math.exp(-a*a*4-d*d*1.7)+rand.uniform(-1,1.2)
 r=rand.uniform(1.25,4.4)
 shape=lathe(u,v,[(-4,1.35*r),(z*.68,r),(z,.68*r)],rock,rand.randint(5,8))
 for pt in shape.data.vertices:pt.co+=Vector((rand.uniform(-.6,.6),rand.uniform(-.6,.6),rand.uniform(-.65,.65)))
 for f in shape.data.polygons:f.use_smooth=False
lathe(x,y,[(10,3.6),(13,3.6),(13.3,3.2),(29,2.1),(29.3,2.36),(29.8,2.7)],wall)
lathe(x,y,[(29.8,2.85),(30.12,2.85),(30.13,1.61),(31,1.61)],steel)
lathe(x,y,[(31,1.56),(33.1,1.56)],lamp)
lathe(x,y,[(33.1,1.86),(33.24,1.85),(34.42,.33),(35,.09),(36,.05)],steel)
for j in range(14):
 a=tau*j/14
 for r,z1,z2 in [(1.58,31,33.1),(2.7,30,31.15)]:
  curve('Baluster',[(x+r*cos(a),y+r*sin(a),z) for z in (z1,z2)],.057,steel)
curve('Rail',[(x+2.7*cos(a),y+2.7*sin(a),31.15)for a in np.linspace(0,tau,70)],.074,steel)
for z in (17,22,27):
 curve('Window',[(x-.78,y-3.7+.07*(z-10),z+a) for a in (-.5,.5)],.34,steel)
light('POINT',(x,y-4,32),(1,.36,.1),7200,2)
light('AREA',(x,y-5,33),(1,.45,.15),10300,6,(0,3,0))
ochre=worn('Chipped ochre',(.73,.295,.043),(.038,.024,.017),12,.27,.28)
dark=worn('Wet planks',(.081,.054,.034),(.013,.018,.019),4,.14,.41)
rope=worn('Hemp',(.23,.159,.089),(.08,.058,.038),34,.0,.51)
def hull(q,side):
 return (side*(1.05*(1-q**2.35)+.036),.4+2.65*q,.42+.22*q**3)
for side in (-1,1):
 points=[hull(q,side) for q in np.linspace(0,1,90)]
 v=[(a-w*side,u,z-h) for a,u,z in points for w,h in [(0,1),(0,0),(.089,0),(.089,1)]]
 mesh('Gunwale',v,grid(4,len(points)).tolist(),ochre)
 curve('Cap',points,.033,steel)
 curve('Cap lining',[(a-.088*side,u,z) for a,u,z in points],.014,steel)
 for q in np.arange(.14,.999,.145):
  a,u,z=hull(q,side)
  curve('Rib',[(a-.12*side,u,z-h) for h in (.02,.78)],.041,steel)
 for q in np.arange(.12,.99,.045):
  a,u,z=hull(q,side);lathe(a-.037*side,u,[(z,.013),(z+.008,.012)],steel,8)
for q in np.arange(.015,.98,.044):
 a,u,z=hull(q,1);a*=.94
 mesh('Seat',[(-a,u,.25),(a,u,.25),(a-.022,u+.112,.25),(-a+.022,u+.112,.25)],[(0,1,2,3)],dark)
for j in range(3):
 pts=[]
 for a in np.linspace(0,11.25*tau,2400):
  r=.187+.042*cos(a*.93)+.046*cos(a*.16)
  dz=.011*cos(a*25+tau*j/3);r+=.011*sin(a*25+tau*j/3)
  pts.append((.36+r*cos(a),1.96+r*1.31*sin(a),.28+.038*a/tau+dz))
 curve('Hawser',pts,.0125,rope)
lathe(0,2.94,[(.54,.053),(.756,.053),(.77,.068),(.79,.069)],steel)
curve('Cleat',[(-.119,2.94,.731),(.119,2.94,.731)],.019,steel)
light('AREA',(-1.9,.2,1.37),(1,.49,.19),15,.8,(0,1.9,.45))



def spray(name,col,verts,faces,attrs):
 m=mat(name,col);t=m.node_tree
 val=make(t,'Attribute',out='Fac',attribute_name='opacity')
 emission=make(t,'Emission',{0:(*col,1),1:val})
 add=make(t,'AddShader',{0:make(t,'BsdfTransparent'),1:emission})
 put(t,t.nodes['Material Output'],0,add)
 ob=mesh(name,verts,faces,m)
 ob.visible_shadow=ob.visible_glossy=ob.visible_diffuse=False
 ob.data.attributes.new('opacity','FLOAT','POINT').data.foreach_set('value',np.array(attrs,np.float32))
def sheet(name,col,w,h,fn):
 points=[];amp=[]
 for dy in np.linspace(-1,1,h):
  for dx in np.linspace(0,1,w):
   p,v=fn(dx,dy);points.append(p);amp.append(v)
 spray(name,col,points,grid(w,h).tolist(),amp)
sheet('Beacon',(1,.545,.205),120,35,lambda u,v:((x-1.6-123*u,140,31.2-8*u+v*(1.45+7*u)),.32*(1-u)**3*(1-v*v)**1.45))
sheet('Halo',(1,.414,.12),94,94,lambda u,v:((x*135/y+23*(2*u-1),135,30+23*v),max(0,1/(.01+(2*u-1)**2+v**2)-1)*.012))
sheet('Drift',(.38,.57,.73),3,37,lambda u,v:((64*(2*u-1),52,1+22*v),.052*math.exp(-abs(v)*3.2)))
verts=[];faces=[];amp=[]
for i in range(3700):
 k=rand.random();a=rand.uniform(-.91,.91);h=rand.uniform(-.57,.45)
 l=.006+.061*k**4;w=.00012+.00054*k**4
 d=rand.uniform(.5,1.42)
 idx=len(verts)
 for off,dz,br in [(0,0,.03),(-.23*l+w,-l*.62,1),(-.35*l,-l,.12),(-.23*l-w,-l*.62,.8)]:
  verts.append(((a+off)*d,d,1.55+(h+dz)*d));amp.append(br*.105*(1-.53*k))
 faces.append((idx,idx+1,idx+2,idx+3))
spray('Rain',(.51,.71,.93),verts,faces,amp)
light('AREA',(1,-4,15),(.42,.6,.71),1840,26,(0,7,0))
light('AREA',(16,28,13),(.31,.45,.58),620,21,(0,4,0))
b.ops.render.render(write_still=True)
