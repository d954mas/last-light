import bpy, math, sys, random, os
from mathutils import Vector
from math import pi,sin,cos
from pathlib import Path
random.seed(245)
R=random.uniform
root=Path(__file__).resolve().parent/'luxe'
root.mkdir(exist_ok=True)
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
        mod=ob.modifiers.new('Worn edges','BEVEL');mod.width=bevel;mod.segments=1
        ob.modifiers.new('Face normals','WEIGHTED_NORMAL')
    return ob
def part(name,loc,dims,mat,bevel=.005,angle=0):
    x,y,z=[i/2 for i in dims]
    ob=mesh(name,[(a,b,c) for c in [-z,z] for a,b in [(-x,-y),(x,-y),(x,y),(-x,y)]],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,bevel)
    ob.location=loc;ob.rotation_euler.z=angle
    return ob
def tube(name,points,r,mat,res=2):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.bevel_depth=r;data.bevel_resolution=0;data.use_fill_caps=True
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
        for j in range(81):
            y=-2+6*j/80;x=wide(y);z=top(y)
            for a,b in [(u,low),(v,low),(v,high),(u,high)]:verts.append((sign*(x+a),y,z+b))
            if j:
                for k in range(4):
                    i=(j-1)*4
                    faces.append((i+k,i+(k+1)%4,i+4+(k+1)%4,i+4+k))
        faces += [(3,2,1,0),(320,321,322,323)]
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
    for j in range(0):
        y=R(-1.98,3.98);x=(wide(y)+R(-.049,.048))*sign;z=top(y)+.013
        r=R(.0005,.0029)
        rod((x,y,z),(x,y+.002,z+r*.47),r,drip)
    for j in range(0):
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
    for j in range(0):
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
    path=path if len(path)>300 else path[::6]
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
for i in range(0,3800,12):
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
import struct,json,bmesh
from mathutils.noise import noise
brass=material('Brass',(.48,.23,.062),.8,.21,45)
teak=material('Mahogany',(.164,.032,.009),.09,.146,9,(1.6,14,1.6))
chrome=material('Stainless',(.424,.463,.476),.97,.119)
ebony=material('Padded navy leather',(.009,.021,.031),.04,.42,122)
dial=material('Dial glass',(.005,.009,.011),.19,.19)
bone=material('Scrimshaw',(.75,.669,.457),.15,.41)
boot=material('Rubber',(.017,.021,.024),.01,.56)
salt=material('Salt enamel',(.396,.161,.018),.22,.277,22,(1,1,1),True)
for mat in [chrome,teak,brass,dial]:
    mat.node_tree.nodes.get('Principled BSDF').inputs['Coat Weight'].default_value=.85
def lathe(a,b,profile,mat,n=16):
    p,q=Vector(a),Vector(b)
    vec=(q-p).normalized()
    u=vec.orthogonal().normalized()
    v=vec.cross(u)
    vs=[];fs=[]
    for k,(pos,r) in enumerate(profile):
        center=p.lerp(q,pos)
        for j in range(n):
            vs.append(center+r*(u*cos(j*2*pi/n)+v*sin(j*2*pi/n)))
            if k:
                x=k*n+j;y=k*n+(j+1)%n
                fs.append((x-n,y-n,y,x))
    fs.extend((tuple(range(n-1,-1,-1)),tuple(range(len(vs)-n,len(vs)))))
    return mesh('Turned shaft',vs,fs,mat)
def screw(x,y,z,r=.006,mat=chrome):
    lathe((x,y,z),(x,y,z+.004),[(0,r),(.55,r),(.96,.75*r),(1,.57*r)],mat,8)
    part('Screw slot',(x,y,z+.0041),(r*1.13,r*.22,.0005),boot,0,R(-pi,pi))
def veneer(x,y,z,w,h,mat,n=12):
    vs=[];fs=[]
    for i in range(n+1):
        for j in range(n+1):
            vs.append((x+w*(i/n-.5),y+h*(j/n-.5),z))
            if i*j:
                k=i*(n+1)+j
                fs.append((k-n-2,k-1,k,k-n-1))
    mesh('Weathered panel',vs,fs,mat)
lamp=material('Dial light',(1,.39,.05),.04,.32)
lamp.node_tree.nodes.get('Principled BSDF').inputs['Emission Color'].default_value=(1,.31,.048,1)
lamp.node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=2
def axis(x,y,z,r,l,m,n=24):
    verts=[(x+r*cos(i*2*pi/n),y+a*l/2,z+r*sin(i*2*pi/n)) for a in [-1,1] for i in range(n)]
    faces=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]+[tuple(range(n)),tuple(range(n,2*n))]
    return mesh('Turned metal',verts,faces,m)
def hoop(x,y,z,r,t,m,n=56,s=8):
    vs=[];fs=[]
    for i in range(n):
        a=2*pi*i/n
        for j in range(s):
            b=2*pi*j/s;rr=r+t*cos(b)
            vs.append((x+rr*cos(a),y+t*sin(b),z+rr*sin(a)))
            k=i*s+j;h=i*s+(j+1)%s
            fs.append((k,h,(h+s)%(s*n),(k+s)%(s*n)))
    mesh('Ring',vs,fs,m)
part('Base',(0,.715,.412),(.57,.472,.069),iron,.015)
part('Pod',(0,.737,.942),(.438,.314,1.06),paint,.032)
part('Access panel',(0,.573,.842),(.352,.031,.641),motor,.018)
for i in range(5):part('Louvre',(0,.548,.638+i*.028),(.219,.026,.013),iron,.004)
for x in [-.16,.16]:
    for z in [.55,1.12]:axis(x,.551,z,.011,.02,alloy,8)
part('Binnacle',(0,.708,1.386),(.72,.364,.342),salt,.031).modifiers[0].segments=4
part('Instrument inset',(0,.523,1.398),(.677,.022,.249),ebony,.01).modifiers[0].segments=3
part('Sun visor',(0,.675,1.545),(.751,.411,.045),teak,.017).modifiers[0].segments=4
veneer(0,.675,1.5682,.707,.369,salt,38)
part('Brass trim',(0,.477,1.541),(.72,.023,.012),brass,.004)
for x in [-.357,.357]:
    part('Edge cap',(x,.675,1.568),(.022,.382,.012),brass,.004)
    for y in [.51,.677,.84]:screw(x,y,1.574,.004)
    for y in [.53,.79]:
        lathe((x,y,1.572),(x,y,1.603),[(0,.012),(.25,.011),(.32,.007),(1,.006)],chrome,12)
    lathe((x,.524,1.603),(x,.796,1.603),[(0,.003),(.01,.008),(.99,.008),(1,.003)],chrome,12)
for x in [-.327,-.146,.146,.327]:
    for y in [.503,.848]:screw(x,y,1.568)
    for z in [1.298,1.496]:axis(x,.51,z,.006,.009,brass,8)
for x in [-.239,.239]:
    part('Hinge leaf',(x,.839,1.571),(.091,.041,.005),brass,.001)
    for i in range(5):
        k=x-.045+i*.018
        lathe((k,.858,1.578),(k+.0174,.858,1.578),[(0,.005),(1,.005)],chrome if i%2 else brass,8)
    for a in [-1,1]:screw(x+a*.032,.832,1.574,.004)
part('Grille inset',(0,.69,1.573),(.236,.239,.012),boot,.004)
for j in range(9):
    part('Varnished slat',(0,.592+j*.024,1.581),(.222,.018,.012),teak,.003).modifiers[0].segments=2
    for side in [-1,1]:
        screw(side*.1,.592+j*.024,1.587,.003,brass)
for x in [-.121,.121]:
    part('Slat keeper',(x,.691,1.58),(.011,.243,.007),chrome,.002)
for y in [.517,.54]:
    part('Catch plate',(0,y,1.571),(.085,.022,.007),brass,.002)
    for x in [-.032,.032]:screw(x,y,1.575,.003)
part('Latch',(0,.528,1.583),(.029,.044,.013),chrome,.004)
lathe((-.237,.626,1.568),(-.237,.626,1.621),[(0,.1),(.16,.1),(.25,.087),(.68,.077),(.82,.088),(1,.089)],brass,48)
compass_begin=set(sc.objects)
axis(0,.005,0,.094,.038,ebony,48)
axis(0,-.016,0,.082,.006,dial,48)
hoop(0,-.017,0,.085,.007,brass,64,8)
hoop(0,-.019,0,.074,.0013,bone,48,4)
for i in range(48):
    a=i*pi/24
    def card(r,y):return (cos(a)*r,y,sin(a)*r)
    rod(card(.059 if i%3==0 else .065,-.021),card(.072,-.021),.0011,bone if i%12 else lamp)
    if i%6==0:
        def tip(k,r):return (r*cos(a+k),-.021,r*sin(a+k))
        mesh('Compass rose',[tip(0,.053 if i%12==0 else .035),tip(.45,.019),tip(0,.003),tip(-.45,.019)],[(0,1,2),(2,3,0)],bone if i!=12 else red)
axis(0,-.024,0,.007,.009,brass,12)
from mathutils import Matrix
for o in set(sc.objects)-compass_begin:
    o.matrix_world=Matrix.Translation((-.237,.626,1.63))@Matrix.Rotation(-.986,4,'X')
for x,r in [(-.245,.068),(0,.076),(.245,.068)]:
    z=1.434
    axis(x,.526,z,r,.042,alloy)
    axis(x,.5,z,r*.92,.012,dial)
    hoop(x,.491,z,r*.94,.004,brass,32,6)
    for j in range(19):
        a=-.55+j*(pi+1.1)/18
        def point(rad):return (x+cos(a)*r*rad,.491,z+sin(a)*r*rad)
        rod(point(.6 if j%3==0 else .73),point(.83),.0014,lamp if j%3==0 else bone)
    a=1.8+x*3
    rod(point(-.2),point(.72),.0024,lamp)
    axis(x,.488,z,.007,.012,brass,10)
for x in [-.263,-.19,.19,.263]:
    axis(x,.511,1.292,.026,.043,brass,12)
    axis(x,.488,1.292,.015,.017,lamp if x<0 else red,12)
axis(0,.499,1.30,.075,.079,iron)
axis(0,.452,1.30,.039,.083,alloy)
from mathutils import Matrix
part('Throttle bracket',(.386,.631,1.29),(.152,.188,.121),motor,.022)
part('Throttle plate',(.435,.61,1.351),(.112,.252,.028),chrome,.008).modifiers[0].segments=3
for x in [.389,.479]:
    for y in [.495,.721]:screw(x,y,1.365,.005,brass)
part('Travel limit',(.412,.61,1.367),(.028,.205,.007),ebony,.003)
for j in range(15):
    part('Throttle calibration',(.412,.518+j*.013,1.371),(.021 if j%2==0 else .011,.002,.002),bone,0)
part('Guide',(.447,.61,1.367),(.032,.214,.009),iron,.004)
for j in range(7):
    part('Detent',(.479,.518+j*.031,1.369),(.017,.004,.004),lamp if j==2 else alloy,.001)
gauge_start=set(sc.objects)
axis(0,.058,0,.119,.102,motor,48)
axis(0,.014,0,.11,.012,brass,48)
axis(0,.009,0,.101,.01,dial,64)
hoop(0,.006,0,.111,.006,chrome,72,8)
hoop(0,.004,0,.102,.004,brass,72,6)
hoop(0,.001,0,.097,.0012,bone,72,4)
hoop(0,.002,0,.061,.0007,brass,48,4)
def gauge_point(a,r,y):return (r*cos(a),y,r*sin(a))
for j in range(41):
    a=pi/2+2.12-4.24*j/40
    rod(gauge_point(a,.066 if j%5==0 else .079,.001),gauge_point(a,.092,.001),.002 if j%5==0 else .0012,(lamp if j%5==0 else bone) if j<36 else red)
    if j%5==0:
        axis(*gauge_point(a,.053,.001),.003,.004,bone,8)
for x in [-.044,.044]:axis(x,.001,-.069,.003,.005,chrome,8)
for j in range(6):
    x=(j-2.5)*.01
    mesh('Counter window',[(x+a,.0005,-.038+b) for a,b in [(-.004,-.007),(.004,-.007),(.004,.007),(-.004,.007)]],[(0,1,2,3)],brass if j<5 else red)
axis(0,-.006,0,.012,.015,brass,16)
gauge_transform=Matrix.Translation((.24,.51,1.62))@Matrix.Rotation(-math.asin(.6),4,'X')
for o in set(sc.objects)-gauge_start:o.matrix_world=gauge_transform
stationary=set(sc.objects)
lever_red=material('Throttle grip',(.462,.019,.008),.14,.16)
lathe((.445,.59,1.30),(.445,.512,1.565),[(0,.016),(.68,.011),(.84,.011),(.95,.017),(1,.017)],chrome,16)
lathe((.377,.512,1.565),(.518,.512,1.565),[(0,.013),(.035,.026),(.1,.038),(.23,.042),(.77,.042),(.9,.038),(.965,.026),(1,.013)],lever_red,24)
for x in [.388,.494]:
    lathe((x,.512,1.565),(x+.013,.512,1.565),[(0,.032),(.25,.038),(.75,.038),(1,.032)],chrome,24)
for j in range(5):
    x=.418+j*.013
    lathe((x,.512,1.565),(x+.003,.512,1.565),[(0,.041),(.5,.043),(1,.041)],boot,20)
lever=set(sc.objects)-stationary
arm=pi/2+2.12
rod(gauge_point(arm,-.022,-.003),gauge_point(arm,.084,-.003),.0033,lamp)
rod(gauge_point(arm,-.024,-.006),gauge_point(arm,.066,-.006),.002,lever_red)
needle=set(sc.objects)-stationary-lever
for o in needle:o.matrix_world=gauge_transform
hoop(0,.4,1.30,.294,.022,teak,120,14)
hoop(0,.3805,1.30,.304,.0015,brass,96,5)
hoop(0,.3805,1.30,.284,.0015,brass,96,5)
lathe((0,.443,1.3),(0,.337,1.3),[(0,.052),(.14,.064),(.63,.069),(.71,.079),(.9,.078),(1,.067)],chrome,48)
hoop(0,.337,1.30,.063,.005,brass,48,6)
lathe((0,.338,1.3),(0,.316,1.3),[(0,.06),(.4,.058),(.74,.052),(1,.039)],ebony,48)
hoop(0,.315,1.30,.029,.002,brass,48,6)
axis(0,.315,1.3,.023,.009,brass,32)
axis(0,.308,1.3,.014,.008,chrome,6)
for i in range(6):
    a=2*pi*i/6+pi/2+.186
    def radial(r,y=.4):return (r*cos(a),y,1.3+r*sin(a))
    lathe(radial(.048),radial(.285),[(0,.019),(.14,.016),(.21,.017),(.27,.012),(.56,.009),(.87,.011),(1,.017)],chrome,14)
    for r in [.084,.244]:
        lathe(radial(r),radial(r+.022),[(0,.015),(.2,.018),(.78,.018),(1,.014)],brass,12)
    axis(*radial(.048,.324),.005,.012,brass,8)
    axis(*radial(.294,.38),.006,.01,chrome,8)
    lathe(radial(.306),radial(.334),[(0,.018),(.48,.021),(.96,.017),(1,.012)],brass,16)
    lathe(radial(.329),radial(.408),[(0,.015),(.09,.018),(.21,.012),(.38,.012),(.65,.018),(.83,.019),(.96,.015),(1,.009)],teak,16)
    lathe(radial(.401),radial(.411),[(0,.016),(.5,.015),(1,.008)],brass,16)
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
from mathutils.bvhtree import BVHTree
def build_occluders():
    coords=[];faces=[]
    for ob in sc.objects:
        if ob.type not in ('MESH','CURVE'):continue
        ev=ob.evaluated_get(deps);me=ev.to_mesh();me.transform(ob.matrix_world)
        offset=len(coords)
        coords.extend(tuple(v.co) for v in me.vertices)
        faces.extend(tuple(i+offset for i in t.vertices) for t in me.loop_triangles)
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(coords,faces,all_triangles=True)
occluders=build_occluders()
hemisphere=[Vector((cos(j*2.4),sin(j*2.4),.13+.113*j)).normalized() for j in range(12)]
def ambient(v):
    n=v.normal.copy()
    if not n.length_squared:return 1
    tangent=n.orthogonal().normalized();across=tangent.cross(n)
    origin=v.co+n*.004
    blocked=0
    for d in hemisphere:
        hit=occluders.ray_cast(origin,tangent*d.x+across*d.y+n*d.z,.42)[3]
        if hit is not None:blocked+=1-hit/.42
    return 1-.78*blocked/len(hemisphere)
def export(name,select):
    vv=bytearray();ii=bytearray();cache={};lo=[999]*3;hi=[-999]*3
    for ob in sc.objects:
        if ob.type not in ('MESH','CURVE') or not select(ob):continue
        ev=ob.evaluated_get(deps);me=ev.to_mesh();me.transform(ob.matrix_world)
        if ob.name.startswith(('Strake','Gunwale','Rubbing strip','Inner lip','Turned metal','Ring')):
            bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
        me.calc_loop_triangles()
        mat=me.materials[0];bs=mat.node_tree.nodes.get('Principled BSDF')
        base=bs.inputs['Base Color'].default_value[:3];rough=bs.inputs['Roughness'].default_value
        colors=[]
        for v in me.vertices:
            x,y,z=v.co
            f=noise(Vector((x*12,y*10,z*11)))
            if mat==wood:f=noise(Vector((x*23,y*1.8,z*8)))
            col=base
            if mat==paint and f<-.34:col=(.085,.044,.023)
            if mat.name=='Salt enamel':
                f=noise(Vector((x*33,y*33,z*5)))+.29*noise(Vector((x*174,y*174,z*41)))
                if f<-.44:col=(.045,.025,.018)
                elif f<-.34:col=(.175,.096,.054)
            if mat.name=='Mahogany':f=noise(Vector((x*12,y*195,z*12)))
            ao=ambient(v) if mat.name!='Dial light' else 1
            k=max(.23,.88+.48*f)*ao
            colors.append((*[min(1,c*k) for c in col],max(.1,rough+.09*f),.49 if mat.name=='Dial light' else 0.))
        smooth=ob.type=='CURVE' or ob.name.startswith(('Ring','Turned shaft'))
        for tri in me.loop_triangles:
            if tri.area<1e-12:continue
            for vi in tri.vertices:
                v=me.vertices[vi];x,y,z=v.co
                a,b,c=v.normal if smooth and v.normal.length_squared>.9 else tri.normal
                key=struct.pack('<11f',x,z,-y,a,c,-b,*colors[vi])
                if key not in cache:
                    cache[key]=len(cache);vv.extend(key)
                    for i,val in enumerate((x,z,-y)):
                        lo[i]=min(lo[i],val);hi[i]=max(hi[i],val)
                ii.extend(struct.pack('<I',cache[key]))
        ev.to_mesh_clear()
    attrs={'POSITION':0,'NORMAL':1,'COLOR_0':2,'TEXCOORD_0':3}
    access=[dict(bufferView=0,byteOffset=o,componentType=5126,count=len(cache),type=t) for o,t in [(0,'VEC3'),(12,'VEC3'),(24,'VEC3'),(36,'VEC2')]]
    access[0].update(min=lo,max=hi)
    access.append(dict(bufferView=1,componentType=5125,count=len(ii)//4,type='SCALAR'))
    meta=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],meshes=[dict(primitives=[dict(attributes=attrs,indices=4)])],accessors=access,buffers=[dict(byteLength=len(vv)+len(ii))],bufferViews=[dict(buffer=0,byteLength=len(vv),byteStride=44,target=34962),dict(buffer=0,byteOffset=len(vv),byteLength=len(ii),target=34963)])
    data=json.dumps(meta).encode();data+=b' '*(-len(data)%4)
    (root/(name+'.glb')).write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(data)+len(vv)+len(ii),len(data),0x4e4f534a)+data+struct.pack('<II',len(vv)+len(ii),0x004e4942)+vv+ii)
    print(name,len(cache),len(ii)//12,lo,hi)
export('hull',lambda o:o in stationary)
export('wheel',lambda o:o not in stationary|lever|needle)
export('lever',lambda o:o in lever)
export('needle',lambda o:o in needle)
cam.type='PERSP';cam.lens=26
sc.camera.location=(0,-.88,1.98)
sc.camera.rotation_euler=(math.radians(68),0,0)
sc.render.resolution_x=1640;sc.render.resolution_y=922;sc.render.resolution_percentage=100
sc.cycles.samples=12
sc.render.filepath=str(root/'walk-preview.png')
bpy.ops.render.render(write_still=True)
