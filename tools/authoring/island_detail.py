"""Original storm lighthouse matte, rendered with Blender Cycles."""
import bpy as b, random, math, sys
from math import sin,cos,pi,tau,exp
from mathutils import Vector
from pathlib import Path
R=random.Random(2958)
U=R.uniform
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES'
s.cycles.samples=24
s.cycles.use_denoising=True
s.cycles.max_bounces=3
s.render.resolution_x=1536
s.render.resolution_y=768
s.render.resolution_percentage=100
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.filepath=str(Path(__file__).resolve().parent/'island_detail.png')
s.world=b.data.worlds.new('Squall')
s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.115,.195,.31,1)
s.world.node_tree.nodes.get('Background').inputs[1].default_value=.44
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
def mat(name,c,rough=.5,noise=None,emit=0):
    m=b.data.materials.new(name)
    m.use_nodes=True
    t=m.node_tree
    p=t.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*c,1)
    p.inputs['Roughness'].default_value=rough
    if emit:
        p.inputs['Emission Color'].default_value=(*c,1)
        p.inputs['Emission Strength'].default_value=emit
    if noise:
        scale,strength,stretch=noise
        def node(typ): return t.nodes.new('ShaderNode'+typ)
        def link(a,o,z,i): t.links.new(a.outputs[o],z.inputs[i])
        geom=node('NewGeometry')
        vec=node('VectorMath'); vec.operation='MULTIPLY'
        vec.inputs[1].default_value=(1,1,stretch)
        link(geom,'Position',vec,0)
        n=node('TexNoise'); link(vec,0,n,0)
        n.inputs['Scale'].default_value=scale
        n.inputs['Detail'].default_value=7
        n.inputs['Roughness'].default_value=.72
        ramp=node('ValToRGB'); link(n,0,ramp,0)
        for el,v,f in zip(ramp.color_ramp.elements,[.34,.6],[.20 if name=='Chalk and rain' else .08,1.0]):
            el.position=v; el.color=(*[q*f for q in c],1)
        link(ramp,0,p,'Base Color')
        bump=node('Bump'); bump.inputs['Strength'].default_value=strength
        bump.inputs['Distance'].default_value=.095
        link(n,0,bump,'Height'); link(bump,0,p,'Normal')
    return m
rock=[mat('Salt basalt '+str(i),(.045*f,.055*f,.064*f),.36,(2.48,.63,.84)) for i,f in enumerate([.48,.73,1,1.33,1.65])]
white=mat('Chalk and rain',(.79,.77,.701),.51,(1.54,.19,.21))
trim=mat('Waterstained concrete',(.31,.30,.271),.5,(1.3,.33,.53))
steel=mat('Oxidised iron',(.045,.041,.035),.33,(2,.35,.31))
dark=mat('Slate',(.016,.022,.026),.43)
glass=mat('Fresnel drum',(1,.35,.047),.23,emit=5)
bulb=mat('Lantern core',(1,.64,.27),.3,emit=17)
amber=mat('Service lights',(1,.31,.045),.31,emit=1.7)
def mesh(name,v,f,m):
    d=b.data.meshes.new(name); d.from_pydata(v,[],f); d.update()
    o=b.data.objects.new(name,d); s.collection.objects.link(o)
    d.materials.append(m); return o
def lathe(name,profile,m,n=72,x=0,y=0):
    v=[(x+r*cos(i*tau/n),y+r*sin(i*tau/n),z) for z,r in profile for i in range(n)]
    f=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(profile)-1) for i in range(n)]
    f.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
    o=mesh(name,v,f,m)
    for p in o.data.polygons[:-2]:p.use_smooth=True
    return o
def box(name,x,y,z,w,d,h,m,rot=0):
    v=[(x+a*w*cos(rot)-q*d*sin(rot),y+a*w*sin(rot)+q*d*cos(rot),z+k*h) for k in [-.5,.5] for a,q in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
    return mesh(name,v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
def rails(paths,r,m):
    d=b.data.curves.new('Tubular steel','CURVE'); d.dimensions='3D'; d.bevel_depth=r; d.bevel_resolution=1
    for path in paths:
        sp=d.splines.new('POLY'); sp.points.add(len(path)-1)
        for p,c in zip(sp.points,path): p.co=(*c,1)
    o=b.data.objects.new('Rail',d); s.collection.objects.link(o); d.materials.append(m)
def crag(x,y,h,r,m):
    n=R.randint(5,9); a=U(0,1)
    corners=[(cos(i*tau/n+a)*U(.76,1.18),sin(i*tau/n+a)*U(.73,1.19)) for i in range(n)]
    levels=[(0,1.3),(.3,1.14),(.68,1),(.9,.91),(1,U(.45,.89))]
    v=[]; f=[]
    sl=U(-.21,.04); lean=U(-.16,.17); tilt=U(-.42,.42)
    for j,(z,w) in enumerate(levels):
        for i,(u,q) in enumerate(corners):
            v.append((x+r*(w*u+U(-.12,.12))+sl*h*z,y+r*(q*w+U(-.1,.1))+lean*z*h,max(0,h*z+(u*tilt+U(-.22,.22))*r*z)))
            if j:
                k=(j-1)*n+i; l=(j-1)*n+(i+1)%n
                f.extend([(k,l,l+n),(k,l+n,k+n)])
    f.append(tuple(range(len(v)-n,len(v))))
    o=mesh('Columnar basalt',v,f,m)
    if r>1.1:
        sub=o.modifiers.new('Fracture density','SUBSURF')
        sub.subdivision_type='SIMPLE'
        sub.levels=sub.render_levels=3 if h>6 else 2
        dis=o.modifiers.new('Faults','DISPLACE')
        dis.texture=stone
        dis.texture_coords='GLOBAL'
        dis.direction='RGB_TO_XYZ'
        dis.strength=.19*r
    return o
stone=b.data.textures.new('Fractured edges',type='CLOUDS')
stone.noise_scale=.36
stone.noise_depth=2
stone.noise_type='HARD_NOISE'
stone.cloud_type='COLOR'
for i in range(620):
    x=U(-42,34); y=U(-15,13); radius=((x/42)**2+(y/16)**2)**.5
    if radius>1:continue
    h=15.8*max(0,1-radius**1.45)
    h*=.78+.22*sin(x*.17+.9)
    if abs(x)<13 and abs(y)<7: h=14.25+U(-.7,.75)
    if x>15: h*=.33
    if -18<x<-13: h*=.84
    r=U(.6,3.5)
    crag(x,y,max(.25,h+U(-1.5,1.5)),r,R.choice(rock))
for i in range(220):
    x=U(-47,46); y=U(-16,-12); r=U(.32,2.55)
    h=max(.18,(1-abs(x)/51)*(3.5+2*sin(x*.48))+U(-1,1.2))
    crag(x,y,h,r,R.choice(rock))
for i in range(480):
    x=U(-24,19); y=U(-16,-12)
    h=U(.7,3)+max(0,1-abs(x)/20)*U(1,6)
    crag(x,y,h,U(.17,.85),R.choice(rock))
for i in range(165):
    x=U(-16.5,14.5)
    crag(x,U(-10,-6.2),U(7,15)-max(0,abs(x)-11)*.95,U(.25,1.15),R.choice(rock))
lathe('Stone plinth',[(12,5.4),(15.8,5.4),(16,5.15),(16.3,5.15)],trim)
lathe('Tower',[(16.2,4.59),(17,4.55),(18,4.26),(40.7,2.76),(41.9,2.86)],white)
for z in [18.3+v*1.31 for v in range(17)]:
    r=4.26-(z-18)*.066+.017
    lathe('Mortar line',[(z-.016,r),(z+.016,r)],trim)
for z,r in [(16.4,4.75),(17.4,4.6),(40.55,2.94),(41.05,3.08),(41.52,3.3),(41.9,3.6),(42.3,3.99)]:
    lathe('Cornice',[(z-.145,r-.14),(z,r),(z+.15,r)],trim)
for i,z in enumerate([21,26.5,32,37.5]):
    a=[.56,-.32,.54,-.31][i]
    r=4.26-(z-18)*.066
    def detail(w,h,d,dz,m,offset):
        return box('Recess',(r+offset)*sin(a),-(r+offset)*cos(a),z+dz,w,d,h,m,a)
    detail(.98,2.09,.31,0,trim,0)
    detail(.74,1.79,.14,0,dark,.159)
    detail(1.13,.18,.43,-1.06,steel,.16)
    detail(.67,.045,.17,0,trim,.2)
lathe('Gallery',[(42.4,4.15),(42.72,4.15)],steel)
lathe('Cast iron drum',[(42.72,2.45),(43.9,2.45),(44.05,2.62)],steel)
lathe('Lens',[(44.05,2.31),(46.67,2.31)],glass,16)
lathe('Flame',[(44.9,2.34),(45.81,2.34)],bulb,16)
lathe('Roof',[(46.67,2.65),(46.93,2.65),(47.02,2.46),(47.7,1.72),(48.25,.42),(48.6,.23),(48.7,.05)],steel)
lathe('Air terminal',[(48.25,.082),(50.22,.045)],steel,8)
paths=[]
for r,z,h,n in [(4,42.7,1.25,28),(2.369,44.04,2.7,12),(5.18,16.3,1.09,32)]:
    for i in range(n):
        a=(i+.5)*tau/n
        paths.append([(r*cos(a),r*sin(a),v) for v in [z,z+h]])
    for k in (.52,1):
        paths.append([(r*cos(i*tau/100),r*sin(i*tau/100),z+k*h) for i in range(101)])
rails(paths,.055,steel)
box('Keeper house',-8.5,-.5,15.9,7.4,5,4.2,trim)
mesh('Slate roof',[(x,y,z) for x in [-12.5,-4.5] for y,z in [(-3.48,17.9),(-.5,19.69),(2.48,17.9)]],[(0,3,4,1),(1,4,5,2),(0,1,2),(3,5,4)],dark)
box('Chimney',-10.8,-.5,19.68,.77,.78,2.26,trim)
for x in [-11,-8.8,-6.4]:
    box('Cottage window',x,-3.04,16.65,1.18,.17,1.54,steel)
    for dx in [-.19,.19]:
        box('Window pane',x+dx,-3.14,16.65,.32,.08,1.17,amber if x==-8.8 else dark)
def sun(direction,power,color,angle):
    d=b.data.lights.new('Break in storm','SUN'); d.energy=power; d.color=color; d.angle=angle
    o=b.data.objects.new('Storm light',d); s.collection.objects.link(o); o.rotation_euler=Vector(direction).to_track_quat('-Z','Y').to_euler()
sun((-1,.38,-.55),1.25,(.526,.756,1),.39)
sun((.3,-.9,-.5),2.5,(.52,.77,1),.21)
d=b.data.cameras.new('Long lens'); d.type='ORTHO'; d.ortho_scale=112
o=b.data.objects.new('Waterline',d); s.collection.objects.link(o); o.location=(0,-500,24.08); o.rotation_euler=(pi/2,0,0); s.camera=o
d.clip_end=1000
b.ops.render.render(write_still=True)
