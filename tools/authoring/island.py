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
    verts0=[V(base)+ring(phase+tau*j/n,r,z) for z,r in levels for j in range(n)]
    fs=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(len(levels)-1) for i in range(n)]
    if not soft:
        if levels[-1][0]-levels[0][0]>.08:fs.append(tuple(reversed(range(n))))
        fs.append(tuple(range(len(verts0)-n,len(verts0))))
    part(verts0,fs,m,soft)
def pole(a,b,r,m,n=6):
    a=V(a);b=V(b);up=(b-a).normalized();u=up.orthogonal().normalized()*r;v=up.cross(u)
    section=[u*cos(tau*i/n)+v*sin(tau*i/n) for i in range(n)]
    pts=[end+q for end in (a,b) for q in section]
    fs=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
    fs+=[tuple(reversed(range(n))),tuple(range(n,n*2))]
    part(pts,fs,m)
quads=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
def box(c,d,m,a=0):
    u=V((cos(a),sin(a),0))*d[0]/2;v=V((-sin(a),cos(a),0))*d[1]/2;h=V((0,0,d[2]/2))
    part([V(c)+p+q for q in (-h,h) for p in (-u-v,u-v,u+v,-u+v)],quads,m)
def slice_(a,b,ri,ro,z0,z1,m):
    part([ring(q,r,z) for z in (z0,z1) for q,r in ((a,ri),(a,ro),(b,ro),(b,ri))],quads,m)
def globe(pos,r):
    x,y,z=pos
    lathe(pos,[(-.38*r,.68*r),(-.16*r,r),(0,.95*r)],iron,12)
    lathe(pos,[(0,.81*r),(1.35*r,.81*r)],light,12)
    lathe(pos,[(1.35*r,1.28*r),(1.69*r,.94*r),(1.98*r,.27*r)],green,12)
    for a in (0,pi/2,pi,pi*1.5):
        p=V(pos)+ring(a,.82*r,0);pole(p,p+V((0,0,1.38*r)),.06*r,iron,5)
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
    part(vs,fs,tint(rock,U(.49,1.16)))
lathe((0,0,0),[(-4,6.65),(4.78,5.5),(5.96,5.23)],rock,48)
lathe((0,0,0),[(5.67,5.28),(6,5.28)],cap,48)
for p in verts:
    if abs(p.x)<1.46 and p.y< -4.01:
        p.z=min(p.z,1+(p.y+18)*5/14-.07)
for side in (-1,1):
    box((side*1.1,-26.5,.72),(.26,17.5,.35),tar)
    for k in range(9):
        x=side*1.72;y=-34.78+2.05*k
        lathe((x,y,0),[(-3,.182),(.14,.18),(.46,.17),(.98,.165),(1.44,.158),(1.47,.139)],tar,10)
        lathe((x,y,1.459),[(0,.16),(.026,.162),(.055,.126)],bead,12)
        for j in (-1,1):
            pole((x-side*.18,y+.081*j,1.316),(x-side*.142,y+.081*j,1.316),.021,bronze,6)
        if k<2:
            lathe((x,y,1.5),[(0,.112),(.037,.111),(.05,.07),(.188,.079),(.203,.108),(.23,.105)],iron,12)
            pole((x,y-.19,1.651),(x,y+.19,1.651),.032,bead,7)
        if k<8:
            pole((x,y,.36),(x,y+2.05,.82),.075,tar,6)
        if k in (2,5,8):
            for h in (1.48,1.53,1.58):
                lathe((x,y,h),[(0,.092),(.026,.108),(.049,.092)],hemp,9)
        for h in (.84,1.27,1.39):lathe((x,y,h),[(0,.179),(.066,.179)],iron,10)
        if k in (1,7):
            pole((x,y,1.39),(x,y,2.34),.052,iron)
            globe((x,y,2.36),.168)
        if k>=2:
            pole((x,y,1.4),(x,y,2.01),.042,iron)
            if k>2:
                for j in range(6):
                    def sag(t):return(x,y-2.05+2.05*t,2-.25*sin(t*pi))
                    pole(sag(j/6),sag((j+1)/6),.029,hemp,7)
            lathe((x,y,1.95),[(0,.076),(.025,.082),(.099,.072),(.13,.031)],bead,8)
box((0,-26.5,.83),(3.28,17.06,.079),tar)
for j in range(78):
    y=-35+(j+.5)*17/78
    center=U(-.039,.039);length=3.55+U(-.05,.05)
    wet=U(.19,.38);level=1+U(-.007,.006)
    width=17/78-U(.005,.011)
    base=tint(oak,U(.62,1.08))
    box((center,y,level-.082),(length,width,.116),tar)
    # Narrow bevels catch the sky at grazing angles. The cross-grain fibers share a continuous surface.
    strips=[(-width/2,-.024),(-width/2+.012,-.003),(-.052,0),(.003,.002),(.067,0),(width/2-.014,-.002),(width/2,-.024)]
    counts=9
    grid=[]
    for i in range(counts+1):
        x=center+length*(i/counts-.5)
        warp=U(-.003,.003)
        for k,(dy,dz) in enumerate(strips):
            grid.append((x,y+dy,level+dz+warp))
    for i in range(counts):
        for k in range(len(strips)-1):
            a=i*len(strips)+k;b=a+len(strips)
            mat=(*base[:3],wet,0.)
            part([grid[a],grid[b],grid[b+1],grid[a+1]],[(0,1,2,3)],mat)
    for side in (-1,1):
        x=center+side*length*.5
        vs=[(x,y+dy,level+dz) for dy,dz in strips]
        part(vs,[tuple(range(len(vs))) if side<0 else tuple(reversed(range(len(vs))))],base)
    for x in (-1.09,1.09):
        lathe((x,y,level+.003),[(0,.022),(.004,.022),(.009,.015)],bead,6)
    for k in range(6):
        length=U(.14,1.1);x=U(-1.69,1.68-length)
        dy=U(-.081,.081)
        hh=level+.005
        part([(x,y+dy,hh),(x+length*.48,y+dy-U(.001,.006),hh),(x+length,y+dy+U(-.005,.005),hh),(x+length*.26,y+dy+.002,hh)],[(0,1,2,3)],tint(base,U(.37,1.31)))
# Harbor fittings are mounted outside the protected walk lane.
for side,y in ((-1,-33.8),(1,-30.9),(-1,-24.3),(1,-20.2)):
    x=1.395*side
    box((x,y,1.018),(.274,.481,.032),oxide)
    for i in (-1,1):
        for k in (-1,1):
            lathe((x+.105*i,y+.19*k,1.035),[(0,.018),(.015,.018)],bead,6)
        pole((x,y+i*.083,1.033),(x,y+i*.126,1.176),.048,iron,8)
        pole((x,y,1.162),(x,y+.265*i,1.188),.042,bead,8)
for direction,y0 in ((1,-33.11),(-1,-27.94),(1,-22.03)):
    def ropepoint(a):
        r=.126+.0048*a
        return (direction*1.285+r*cos(a),y0+1.52*r*sin(a),1.031+.009*sin(a*2)+.011*cos(a*.47))
    path=[ropepoint(j*tau/23) for j in range(23*6+1)]

    start=path[-1]
    for j in range(11):
        end=(start[0]-.012*direction+.024*sin(j*.46),start[1]-.086,1.038+.02*sin(j*.9))
        path.append(end);start=end
    vs=[];fs=[]
    for j,c in enumerate(path):
        v=(V(path[min(j+1,len(path)-1)])-V(path[max(j-1,0)])).normalized()
        u=v.cross(V((0,0,1))).normalized();w=v.cross(u)
        for k in range(7):
            a=tau*k/7+j*.38
            vs.append(V(c)+.023*(u*cos(a)+w*sin(a)))
            if j:
                i=(j-1)*7+k;l=(j-1)*7+(k+1)%7
                fs.append((i,l,l+7,i+7))
    part(vs,fs,hemp)
for j in range(32):
    y=-18+j*14/32;z=1+(j+1)*5/32
    box((0,y+7/32,z-.22),(2.97,14/32,.36),tint(rock,U(.8,1.11)))
    # The worn nosing and expansion gaps interrupt long, flat reflections.
    for k in range(4):
        x=(k-1.5)*.739
        mat=tint(cap,U(.65,.94))
        box((x,y+7/32,z-.042),(.734,.431,.08),mat)
        box((x,y+.026,z-.0015),(.731,.044,.008),tint(tread,U(.67,1.14)))
        for dx in (-.304,.304):
            lathe((x+dx,y+.028,z+.002),[(0,.013),(.004,.014)],oxide,5)
    for side in (-1,1):
        box((side*1.316,y+.046,z+.003),(.16,.076,.009),bronze)
    for side in (-1,1):
        if j%4==0:
            x=side*1.39
            pole((x,y,z-.31),(x,y,z+.95),.051,green,8)
            lathe((x,y,z),[(-.039,.106),(.064,.104),(.109,.071)],bead,8)
            lathe((x,y,z+.82),[(0,.059),(.08,.061),(.1,.054)],bronze,8)
            for h in (.42,.95):pole((x,y,z+h),(x,y+1.75,z+h+.625),.039,green)
            if j in (0,16):globe((x,y,z+.95),.142)
        box((side*1.38,y+7/32,(z-3)/2),(.28,14/32,z+2.62),rock)
# The first spiral tread meets the top of the straight stair. Interior windows stay inside the tread radius.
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
    trim(0,.09,3.144,.67,.033,.055,iron)
    trim(0,-.797,3.1,.99,.19,.095,cap)
    trim(0,.799,3.094,.96,.16,.086,cap)
    for dx in (-.357,.357):trim(dx,0,3.136,.062,.08,1.45,bead)
    for dz in (-.59,.59):trim(0,dz,3.138,.75,.08,.045,bronze)
for j in range(144):
    a=tau*j/48;b=tau*(j+1)/48;h=6+j/6
    if j==0:
        slice_(a,b,2.97,4.04,5.896,6.001,tread)
        pole(ring(a,3.21,h+.96),ring(b,3.21,h+.96+1/6),.038,green)
        continue
    slice_(a,b,2.97,4.95,h-.105,h,tint(tread,U(.76,1.17)))
    slice_(a,a+.009,3.16,4.86,h,h+.009,tint(brass,U(.52,.94)))
    for radius in (3.294,4.73):
        lathe(ring(a+.027,radius,h),[(0,.028),(.013,.026)],bead,6)
    for radius in (3.64,4.22):
        part([ring(t,r,h+.002) for t,r in ((a+.012,radius),(a+.012,radius+.014),(b-.004,radius+.014),(b-.004,radius))],[(0,1,2,3)],iron)
    for r in (3.19,4.88):
        pole(ring(a,r,h-.193),ring(b,r,h-.026),.067,iron,5)
    if j%2==0 and j>=2:
        pole(ring(a,4.89,h-.17),ring(a,4.89,h+1.03),.041,green)
        pole(ring(a,4.89,h-.225),ring(a,3.07,h-1.03),.051,iron,5)
        if j%12==0:globe(ring(a,4.89,h+1.03),.115)
    for r,dh in ((4.89,.49),(4.89,1.03),(3.21,.96)):
        if r>4 and j<2:continue
        pole(ring(a,r,h+dh),ring(b,r,h+dh+1/6),.038,green)
    if j%3==0:pole(ring(a,2.97,h+.96),ring(a,3.21,h+.96),.028,iron)
# A cutout in the deck leaves headroom for the last flight.
lathe((0,0,0),[(29.3,3.01),(29.84,3.23),(29.965,3.23)],green,64)
for j in range(48):
    a=tau*j/48;b=tau*(j+1)/48
    if j<33:
        slice_(a,b,3.,5.09,29.83,30,cap)
        if j%2==0:pole(ring(a,5,29.84),ring(a,5,31.12),.043,green)
        for z in (30.55,31.12):pole(ring(a,5,z),ring(b,5,z),.038,iron)
        if j%3==0:pole(ring(a,3,28.92),ring(a,4.85,29.83),.072,green)
    else:
        slice_(a,b,2.85,3.22,29.83,30,cap)
for r in (3.17,5):
    pole(ring(tau*33/48,r,30),ring(tau*33/48,r,31.12),.045,iron)
for dz in (.55,1.12):pole(ring(tau*33/48,3.17,30+dz),ring(tau*33/48,5,30+dz),.04,green)
lathe((0,0,0),[(30,2.48),(30.33,2.48),(30.42,2.21),(31.57,2.21),(31.73,2.41),(31.86,2.41)],green,48)
lathe((0,0,0),[(31.86,1.37),(32.08,1.6),(33.91,1.6),(34.14,1.38)],light,48)
for j in range(16):
    a=tau*j/16
    pole(ring(a,2.13,31.83),ring(a,2.13,34.3),.074,iron,6)
for z in (32.15,32.48,32.83,33.17,33.52,33.85):
    lathe((0,0,0),[(z,1.614),(z+.049,1.614)],brass,32)
lathe((0,0,0),[(34.16,2.52),(34.37,2.51),(35.48,.62),(35.85,.22),(36.08,.217),(36.22,.078),(37.72,.054)],green,32)

# Wave-washed rubble sits below the timber deck and against the piers.
for i in range(154):
    side=rng.choice((-1,1));y=U(-24,-4);x=side*U(2.15,5.65)
    z=max(-.5,(y+21)*.197)+U(-.41,.44)
    r=U(.14,.69)
    pts=[(x+U(-.18,.18)+r*k*sin(a*tau/5),y+U(-.16,.16)+r*k*cos(a*tau/5),z+h+U(-.12,.12)) for h,k in ((-1,1.34),(r*.49,.92),(r*.83,.52)) for a in range(5)]
    fs=[(j*5+a,(j+1)*5+a,(j+1)*5+(a+1)%5,j*5+(a+1)%5) for j in range(2) for a in range(5)]
    part(pts,fs+[(14,13,12,11,10)],tint(rock,U(.64,1.17)))
def bake():
    bvh=BVHTree.FromPolygons(verts,faces,all_triangles=True)
    def walk_points():
        for j in range(340):yield V((0,-35+j*.05,1))
        for j in range(280):yield V((0,-18+j*.05,1+5*j/280))
        for j in range(1440):yield ring(6*pi*j/1440,4,6+j/60)
        for j in range(330):yield ring(tau*j/480,4,30)
    issues=[]
    for i,p in enumerate(walk_points()):
        up=V((0,0,1))
        hit=bvh.ray_cast(p+up*.23,up,1.71)
        below=bvh.ray_cast(p+up*.23,-up,.45)
        if hit[0] is not None or below[0] is None:issues.append((i,tuple(p),hit[0]))
    print('Walking path issues',len(issues),issues[:3],issues[-3:])
    print('Triangles',len(faces))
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
    meta=dict(asset=dict(version='2.0',generator='Last Light | Blender island.py'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],meshes=[dict(primitives=[dict(attributes=attrs,indices=4)])],accessors=access,buffers=[dict(byteLength=len(vv)+len(ii))],bufferViews=[dict(buffer=0,byteLength=len(vv),byteStride=44,target=34962),dict(buffer=0,byteOffset=len(vv),byteLength=len(ii),target=34963)])
    data=json.dumps(meta).encode();data+=b' '*(-len(data)%4)
    glb=struct.pack('<4s4I',b'glTF',2,28+len(data)+len(vv)+len(ii),len(data),0x4e4f534a)+data+struct.pack('<II',len(vv)+len(ii),0x004e4942)+vv+ii
    (root/'island.glb').write_bytes(glb)
    info={'source':'island.py','origin':'Original Blender authoring for The Last Light, no external assets','license':'Project-owned original work','sha256':hashlib.sha256(glb).hexdigest(),'triangles':len(faces),'vertices':len(cache),'bounds':[lo,hi],'attributes':attrs,'texcoord':['roughness','emission'],'export':'Blender 5.2 --background --factory-startup -P island.py'}
    (root/'island-provenance.json').write_text(json.dumps(info,indent=2))
    print(info)
    return cols
cols=bake()
if '--mesh-only' in sys.argv: sys.exit(0)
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
for name,p,target,lens in [('island',(-22,-58,12),(0,0,15),43),('pier',(0,-33,2.56),(0,-8,6.55),23),('planks',(-.37,-34.65,2.62),(.33,-32.33,1.04),26),('stairs',(.24,-16,3.22),(.1,-6,5.18),24),('gallery',(3,-2.65,31.58),(.1,.1,32.35),17)]:
    s.camera.location=p;s.camera.rotation_euler=(V(target)-V(p)).to_track_quat('-Z','Y').to_euler();s.camera.data.lens=lens
    s.render.filepath=str(root/(name+'-preview.png'))
    bpy.ops.render.render(write_still=True)
