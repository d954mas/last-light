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
sc.cycles.samples=6 if preview else 24
sc.cycles.max_bounces=4
sc.cycles.use_denoising=True
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.get_devices()
for dev in prefs.devices:
    dev.use=dev.type=='OPTIX'
sc.cycles.device='GPU' if any(d.use for d in prefs.devices) else 'CPU'
sc.render.resolution_x=6144
sc.render.resolution_y=1536
sc.render.resolution_percentage=33 if preview else 100
sc.render.film_transparent=True
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGBA'
sc.render.filepath=str(root/('pano-draft.png' if preview else 'panorama.png'))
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
def wide(y):return .058+.631*(4-y)-.057*(4-y)**2-.137*max(0,1.5-y)**1.45
def top(y):
    t=min(1,max(0,(1.9-y)/1.9))
    return .692-.070*(4-y)+.009*(4-y)**2+.395*t*t*(3-2*t)-.032*min(y,0)**2
for sign in [-1,1]:
    for name,u,v,low,high,mat,bev in [('Strake',-.015,.04,-.79,0,paint,.004),('Gunwale',-.063,.055,-.038,.013,paint,.008),('Rubbing strip',.054,.071,-.041,.009,iron,.005),('Inner lip',-.066,-.055,-.04,-.026,iron,.003)]:
        verts=[];faces=[]
        for j in range(161):
            y=-2+6*j/160;x=wide(y);z=top(y)
            for a,b in [(u,low),(v,low),(v,high),(u,high)]:verts.append((sign*(x+a),y,z+b))
            if j:
                for k in range(4):
                    i=(j-1)*4
                    faces.append((i+k,i+(k+1)%4,i+4+(k+1)%4,i+4+k))
        faces += [(3,2,1,0),(640,641,642,643)]
        mesh(name,verts,faces,mat,bev)
    for j in range(72):
        y=3.88-j*.082;x=wide(y)*sign;z=top(y)
        rod((x,y,z+.012),(x,y,z+.017),.009,alloy)
        if j%5==0:
            slope=-math.atan((wide(y+.01)-wide(y-.01))/.02)*sign
            part('Rib',(x-sign*.043,y,(z+.32)/2),(.062,.06,z-.349),iron,.005,slope)
            part('Splice',(x,y,z+.014),(.117,.076,.006),iron,.002,slope)
            for k in [-1,1]:
                xx=x+k*.031
                rod((xx,y+k*.031*sin(slope),z+.016),(xx,y+k*.031*sin(slope),z+.021),.008,alloy)
    for j in range(1400):
        y=R(-1.98,3.98);x=(wide(y)+R(-.049,.048))*sign;z=top(y)+.013
        r=R(.0005,.0029)
        rod((x,y,z),(x,y+.002,z+r*.47),r,drip)
    for j in range(110):
        y=R(-1.98,3.96);x=(wide(y)-.065)*sign;z=top(y)
        length=R(.009,.042)
        tube('Runoff',[(x,y,z+.003),(x-.003*sign,y,z-.016),(x-.004*sign,y-.002,z-.016-length)],R(.001,.0028),drip)
bilge=[(sign*wide(-2+j*.05),-2+j*.05,.319) for j in range(121) for sign in [-1,1]]
mesh('Bilge',bilge,[(i,i+1,i+3,i+2) for i in range(0,240,2)],iron)
for j in range(-13,14):
    x=j*.111
    end=3.99
    while wide(end)<abs(x)+.014 and end>-.1:end-=.005
    if end<=-.1:continue
    start=-2
    while wide(start)<abs(x)+.014:start+=.005
    part('Planking',(x,(end+start)/2,.353+R(-.001,.001)),(.108,end-start,.052),wood,.0025)
    for y in [-1.73,-1.32,-.91,-.5,-.09,.31,.71,1.11,1.52,1.85,2.2,2.53,2.98,3.4,3.81]:
        if start+.03<y<end-.03:rod((x,y,.378),(x,y,.381),.0055,alloy)
    for j in range(156):
        xx=x+R(-.048,.048)
        y=R(start,end);r=R(.001,.0041)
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
aft=wide(-2)
zt=top(-2)
part('Transom',(0,-2,.5),(2*aft+.034,.09,2*(zt-.5)),paint,.012)
part('Transom rail',(0,-2,zt),(2*aft+.11,.124,.04),paint,.009)
for i in range(-10,11):
    x=aft*i/11
    rod((x,-2,zt+.015),(x,-2,zt+.024),.008,alloy)
    if i%4==0:part('Steel knee',(x,-1.931,(zt+.34)/2),(.061,.065,zt-.349),iron,.006)
for s in [-1,1]:
    x=.77*s
    part('Stern cleat',(x,-1.99,zt+.031),(.158,.085,.025),iron)
    for a in [-1,1]:rod((x+a*.036,-1.99,zt+.025),(x+a*.036,-1.99,zt+.086),.016,alloy)
    part('Horn',(x,-1.99,zt+.082),(.212,.032,.027),iron,.012)
    for yy in [-.86,.83]:
        x=(wide(yy)-.10)*s
        part('Oarlock',(x,yy,top(yy)-.071),(.154,.105,.126),iron,.017)
        rod((x,yy,top(yy)-.02),(x,yy,top(yy)+.056),.034,alloy)
        tube('Yoke',[(x,yy+.066*cos(a*pi/32),top(yy)+.105-.066*sin(a*pi/32)) for a in range(33)],.012,iron)
    for yy in [-1.53,-1.34]:
        part('Thwart',(0,yy,.615),(2*wide(yy)-.06,.18,.065),wood,.009)
        part('Mount',(s*.74,yy,.485),(.092,.171,.215),iron)
        rod((s*.74,yy,.644),(s*.74,yy,.651),.01,alloy)
motor=material('Marine engine lacquer',(.034,.058,.073),.55,.23,13)
red=material('Distressed vermilion',(.35,.035,.014),.2,.4,12,(1,1,1),True)
part('Bracket',(0,-1.93,.624),(.49,.21,.43),iron,.026)
part('Swivel',(0,-2.174,.672),(.355,.416,.774),iron,.053)
part('Outboard motor',(0,-2.126,1.008),(.572,.674,.407),motor,.106)
part('Stripe',(0,-2.126,.946),(.577,.68,.043),red,.021)
part('Cowl seal',(0,-2.126,.891),(.574,.677,.019),iron,.009)
for i in range(7):
    part('Air intake',(0,-2.15+.037*i,1.208),(.327,.024,.016),iron,.007)
part('Pull start',(0,-1.785,1.037),(.139,.047,.05),iron,.012)
for x in [-.173,.173]:
    rod((x,-1.814,.674),(x,-1.748,.674),.041,alloy)
    rod((x-.064,-1.745,.674),(x+.064,-1.745,.674),.014,iron)
rod((-.245,-1.844,.865),(-.472,-1.233,.782),.035,alloy)
rod((-.385,-1.46,.809),(-.498,-1.17,.773),.046,iron)
for i in range(15):
    k=i/14
    x=-.385-.113*k;y=-1.46+.29*k;z=.809-.036*k
    rod((x,y,z),(x-.004,y+.01,z-.0013),.048,motor)
tube('Feed line',[(.12+.54*t,-1.834+.63*t,.767-.336*sin(min(.5,t)*pi)) for t in [j/128 for j in range(129)]],.016,iron)
part('Fuel can',(.788,-.986,.526),(.444,.388,.271),red,.036,.09)
rod((.909,-1.028,.653),(.909,-1.028,.704),.061,iron)
tube('Handle',[(.665,-1.1,.64),(.665,-1.1,.705),(.665,-.892,.705),(.665,-.892,.645)],.023,red)
def area(loc,aim,energy,color,width,height):
    l=bpy.data.lights.new('Softbox','AREA');l.color=color;l.energy=energy;l.shape='RECTANGLE';l.size=width;l.size_y=height
    o=bpy.data.objects.new('Softbox',l);sc.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(aim)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((-2,5,3),(0,3,.5),100,(.49,.73,1),4,.47)
area((-.57,5.6,1.8),(0,3,.5),10,(.51,.74,1),1.8,.11)
area((3,7,2.3),(0,3,.5),126,(1,.58,.22),1,.29)
area((1,1,3),(0,3,.3),32,(.45,.67,1),4,3)
area((0,.25,1.6),(0,3,.52),39,(.68,.82,1),2,1)
cam=bpy.data.cameras.new('Helm');cam.lens=21.45
area((-1,-4,3),(0,-1.5,.71),64,(.45,.69,1),3.5,.36)
cam.type='PANO'
cam.panorama_type='EQUIRECTANGULAR'
cam.latitude_min=-pi/2
cam.latitude_max=0
sc.camera=bpy.data.objects.new('Helm',cam);sc.collection.objects.link(sc.camera)
sc.camera.location=(0,0,1.55);sc.camera.rotation_euler=(pi/2,0,0)
bpy.ops.render.render(write_still=True)
