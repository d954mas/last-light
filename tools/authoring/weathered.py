import bpy, math, sys, random, os
from mathutils import Vector
from math import pi,sin,cos
from pathlib import Path
random.seed(245)
R=random.uniform
root=Path(__file__).resolve().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
preview='--preview' in sys.argv
sc.cycles.samples=8 if preview else 44
sc.cycles.max_bounces=4
sc.cycles.use_denoising=True
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.get_devices()
for dev in prefs.devices:
    dev.use=dev.type=='OPTIX'
sc.cycles.device='GPU' if any(d.use for d in prefs.devices) else 'CPU'
sc.render.resolution_x=2048
sc.render.resolution_y=1344
sc.render.resolution_percentage=60 if preview else 100
sc.render.film_transparent=True
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGBA'
sc.render.filepath=str(root/('weather-draft.png' if preview else 'weathered.png'))
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=bpy.data.worlds.new('North Atlantic')
sc.world.color=(.09,.15,.24)
def material(name,color,metal,rough,scale=0,stretch=(1,1,1),aged=False):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    graph=m.node_tree
    def new(kind): return graph.nodes.new('ShaderNode'+kind)
    link=graph.links.new
    b=graph.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*color,1)
    b.inputs['Roughness'].default_value=rough
    b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=.12 if name=='Hemp' else .72
    b.inputs['Coat Roughness'].default_value=.15
    if not scale:return m
    coord=new('TexCoord')
    mapping=new('VectorMath');mapping.operation='MULTIPLY'
    mapping.inputs[1].default_value=stretch
    link(coord.outputs['Object'],mapping.inputs[0])
    def noise(freq):
        n=new('TexNoise')
        n.inputs['Scale'].default_value=freq
        n.inputs['Detail'].default_value=6
        n.inputs['Roughness'].default_value=.68
        link(mapping.outputs[0],n.inputs[0])
        return n.outputs[0]
    weather=noise(scale)
    rc=new('ValToRGB')
    link(weather,rc.inputs[0])
    a,z=rc.color_ramp.elements
    a.position=.30;a.color=(*[v*.16 for v in color],1)
    z.position=.70;z.color=(*color,1)
    if aged:
        for p,c in [(.42,(.025,.033,.04)),(.427,(.077,.024,.006)),(.437,tuple(v*.50 for v in color)),(.52,color),(.61,tuple(v*.64 for v in color))]:
            rc.color_ramp.elements.new(p).color=(*c,1)
    link(rc.outputs[0],b.inputs['Base Color'])
    fine=noise(scale*8)
    bump=new('Bump')
    bump.inputs['Strength'].default_value=.31
    bump.inputs['Distance'].default_value=.0018
    link(fine,bump.inputs['Height'])
    link(bump.outputs[0],b.inputs['Normal'])
    return m
paint=material('Ochre marine enamel',(.45,.20,.025),.12,.32,8,(1,1,.64),True)
iron=material('Iron oxide',(.074,.087,.097),.8,.32,14)
alloy=material('Galvanized steel',(.38,.421,.46),.86,.25,37)
wood=material('Saturated oak',(.127,.081,.047),.04,.26,7,(11,.53,3))
line=material('Hemp',(.247,.18,.112),.01,.56,145)
drip=material('Rainwater',(.08,.124,.18),.49,.095)
def mesh(name,vs,fs,mat,bevel=0):
    data=bpy.data.meshes.new(name);data.from_pydata(vs,[],fs);data.update()
    ob=bpy.data.objects.new(name,data);sc.collection.objects.link(ob);data.materials.append(mat)
    if bevel:
        mod=ob.modifiers.new('Worn edges','BEVEL');mod.width=bevel;mod.segments=3
        ob.modifiers.new('Face normals','WEIGHTED_NORMAL')
    return ob
def part(name,loc,dims,mat,bevel=.005,angle=0):
    x,y,z=[i/2 for i in dims]
    ob=mesh(name,[(a,b,c) for c in [-z,z] for a,b in [(-x,-y),(x,-y),(x,y),(-x,y)]],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,bevel)
    ob.location=loc;ob.rotation_euler.z=angle
    return ob
def tube(name,points,r,mat,res=2):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_depth=r;data.bevel_resolution=res;data.use_fill_caps=True
    p=data.splines.new('POLY');p.points.add(len(points)-1)
    p.points.foreach_set('co',[a for v in points for a in (*v,1)])
    obj=bpy.data.objects.new(name,data);sc.collection.objects.link(obj);data.materials.append(mat)
def rod(a,b,r,mat):tube('Fixture',[a,b],r,mat,4)
def wide(y):return .058+.631*(4-y)-.057*(4-y)**2
def top(y):return .692-.070*(4-y)+.009*(4-y)**2
for sign in [-1,1]:
    for name,u,v,low,high,mat,bev in [('Strake',-.015,.04,-.50,0,paint,.004),('Gunwale',-.063,.055,-.038,.013,paint,.008),('Rubbing strip',.054,.071,-.041,.009,iron,.005),('Inner lip',-.066,-.055,-.04,-.026,iron,.003)]:
        verts=[];faces=[]
        for j in range(65):
            y=1.2+2.8*j/64;x=wide(y);z=top(y)
            for a,b in [(u,low),(v,low),(v,high),(u,high)]:verts.append((sign*(x+a),y,z+b))
            if j:
                for k in range(4):
                    i=(j-1)*4
                    faces.append((i+k,i+(k+1)%4,i+4+(k+1)%4,i+4+k))
        faces += [(3,2,1,0),(256,257,258,259)]
        mesh(name,verts,faces,mat,bev)
    for j in range(27):
        y=3.88-j*.082;x=wide(y)*sign;z=top(y)
        rod((x,y,z+.012),(x,y,z+.017),.009,alloy)
        if j%5==0:
            part('Rib',(x-sign*.043,y,z-.211),(.062,.06,.331),iron,.005,sign*.50)
            part('Splice',(x,y,z+.014),(.117,.076,.006),iron,.002,sign*.5)
            for k in [-1,1]:
                xx=x+k*.031
                rod((xx,y+k*sign*.017,z+.016),(xx,y+k*sign*.017,z+.021),.008,alloy)
    for j in range(660):
        y=R(1.8,3.98);x=(wide(y)+R(-.049,.048))*sign;z=top(y)+.013
        r=R(.0005,.0029)
        rod((x,y,z),(x,y+.002,z+r*.47),r,drip)
    for j in range(46):
        y=R(1.85,3.96);x=(wide(y)-.065)*sign;z=top(y)
        length=R(.009,.042)
        tube('Runoff',[(x,y,z+.003),(x-.003*sign,y,z-.016),(x-.004*sign,y-.002,z-.016-length)],R(.001,.0028),drip)
for j in range(-10,11):
    x=j*.111
    end=3.99
    while wide(end)<abs(x)+.014:end-=.005
    part('Planking',(x,(end+1)/2,.353+R(-.001,.001)),(.108,end-1,.052),wood,.0025)
    for y in [1.85,2.2,2.53,2.98,3.4,3.81]:
        if y<end-.03:rod((x,y,.378),(x,y,.381),.0055,alloy)
    for j in range(70):
        xx=x+R(-.048,.048)
        y=R(1.9,end);r=R(.001,.0041)
        rod((xx,y,.379),(xx,y+R(.001,.006),.379+r*.33),r,drip)
part('Stem post',(0,3.91,.54),(.134,.114,.344),iron,.009)
part('Backing plate',(0,3.79,.389),(.243,.273,.022),iron)
for y in [3.72,3.84]:
    rod((0,y,.39),(0,y,.73),.034,iron)
    rod((0,y,.72),(0,y,.74),.039,alloy)
part('Bitts',(0,3.78,.751),(.211,.108,.045),iron,.015)
rod((-.115,3.78,.723),(.115,3.78,.723),.016,alloy)
for x in [-.072,.072]:
    rod((x,3.72,.745),(x,3.708,.745),.012,alloy)
def hawser(path):
    tube('Hawser core',path,.014,line)
    for k in range(3):
        pts=[];phase=k*2*pi/3
        for i,p in enumerate(path):
            if i:phase+=(p-path[i-1]).length*2*pi/.115
            tangent=(path[min(len(path)-1,i+1)]-path[max(0,i-1)]).normalized()
            side=tangent.cross(Vector((0,0,1))).normalized()
            up=tangent.cross(side)
            pts.append(p+.009*(side*cos(phase)+up*sin(phase)))
        tube('Twisted strand',pts,.0112,line)
path=[]
for i in range(3800):
    turn=i/400;t=turn*2*pi
    r=.224+.052*cos(turn*2.48)+.016*sin(3*t+.7*turn)
    path.append(Vector((.311+r*cos(t)+.036*sin(turn*3),2.79+.84*r*sin(t),.405+.0165*turn+.012*sin(t*2+turn))))
hawser(path)
hawser([Vector((.51-.76*t,2.76-.53*t+.052*sin(t*7),.400+.14*(1-t)**5)) for t in [i/220 for i in range(221)]] + [Vector((-.25-.46*t,2.23+.052*sin(7)-.484*t-.042*sin(t*7),.4+.029*min(1,t*4,(1-t)*4))) for t in [i/180 for i in range(1,181)]])
part('Hatch coaming',(-.514,2.113,.384),(.28,.45,.04),wood,.006,-.05)
for yy in [1.965,2.245]:
    part('Strap',(-.50,yy,.408),(.29,.039,.009),iron,.004,-.05)
    for xx in [-.61,-.40]:
        rod((xx,yy,.411),(xx,yy,.417),.008,alloy)
def area(loc,aim,energy,color,width,height):
    l=bpy.data.lights.new('Softbox','AREA');l.color=color;l.energy=energy;l.shape='RECTANGLE';l.size=width;l.size_y=height
    o=bpy.data.objects.new('Softbox',l);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((-2,5,3),(0,3,.5),100,(.49,.73,1),4,.47)
area((-.57,5.6,1.8),(0,3,.5),10,(.51,.74,1),1.8,.11)
area((3,7,2.3),(0,3,.5),126,(1,.58,.22),1,.29)
area((1,1,3),(0,3,.3),32,(.45,.67,1),4,3)
area((0,.25,1.6),(0,3,.52),39,(.68,.82,1),2,1)
cam=bpy.data.cameras.new('Helm');cam.lens=21.45
cam.shift_y=-96/2048
sc.camera=bpy.data.objects.new('Helm',cam);sc.collection.objects.link(sc.camera)
sc.camera.location=(0,0,1.55);sc.camera.rotation_euler=(pi/2,0,0)
bpy.ops.render.render(write_still=True)
