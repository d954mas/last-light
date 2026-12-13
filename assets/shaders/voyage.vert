precision highp float;
layout(std140) uniform Globals { vec4 view; vec4 eye; vec4 lamp; vec4 hull; vec4 storm; vec4 animal; vec4 boat; vec4 weather; vec4 ending; };
layout(location=0) in vec3 point;
layout(location=1) in vec3 normal;
layout(location=2) in vec3 pigment;
layout(location=3) in vec2 surface;
layout(std140) uniform Draw { vec4 object; vec4 bones[147]; };
out vec3 N;
out vec3 P;
out vec3 K;
out vec2 mat;
out vec3 local;
vec3 rot(vec3 v,vec3 axis,float a){
    return v*cos(a)+cross(axis,v)*sin(a)+axis*dot(v,axis)*(1.-cos(a));
}
// Sleeve sections follow the wrist and elbow, with the hand rigid on the rim.
void poseArm(inout vec3 v,inout vec3 n,vec3 pivot,float angle){
    float signX=sign(v.x);
    vec3 wrist=vec3(.363*signX,1.235,-.23);
    vec3 target=pivot+rot(wrist-pivot,vec3(0,0,1),angle);
    float lean=1.-smoothstep(1.04,1.26,target.y);
    vec3 shoulder=vec3(.23*signX,1.515-.054*lean,.325-.075*lean);
    vec3 reach=target-shoulder;
    float lengthToGrip=length(reach);
    vec3 dir=reach/lengthToGrip;
    vec3 pole=vec3(.54*signX,-1.,.14);
    pole=normalize(pole-dir*dot(dir,pole));
    float section=clamp(.5*(lengthToGrip+(.333*.333-.315*.315)/lengthToGrip),.0,.333);
    vec3 elbow=shoulder+dir*section+pole*sqrt(max(.0,.333*.333-section*section));
    float t=(v.z+.23)/.665;
    float f=-t*.665/.56;
    float back=max(0.,-f-.76);
    vec3 origin=vec3(signX*(.363-.042*f-.053*f*f-.069*back*back),1.235+.202*f+.123*f*f+.3*back*back,v.z);
    if(t>1.) {
        float u=(v.z-.435)/.56;
        origin.xy=vec2(signX*(.326-.116*u),1.222+.223*u-.06*u*u);
    }
    vec3 fore=elbow-target;
    vec3 upper=shoulder-elbow;
    float joint=smoothstep(.85,1.15,t);
    vec3 tangent=normalize(mix(fore,upper,joint));
    vec3 side=normalize(cross(vec3(0,1,0),tangent));
    vec3 up=cross(tangent,side);
    mat3 frame=mat3(side,up,tangent);
    vec3 axis=mix(target+fore*t,elbow+upper*((t-1.)*1.12),joint);
    float bend=smoothstep(-.224,-.151,v.z);
    v=mix(pivot+rot(v-pivot,vec3(0,0,1),angle),axis+frame*(v-origin),bend);
    // Remove the rest-pose slope before orienting the sleeve along the arm.
    vec2 slope=vec2(signX*(.042+.106*f-.138*back),-.202-.246*f+.6*back)/.56;
    if(t>1.) slope=vec2(-signX*.116,.223-.12*(t-1.)*.665/.56)/.56;
    vec3 clothNormal=vec3(n.xy,(n.z+dot(n.xy,slope))*.665/max(length(fore),.25));
    n=normalize(mix(rot(n,vec3(0,0,1),angle),frame*clothNormal,bend));
}
void main(){
    int id=int(object.x);
    vec3 v=point;
    vec3 n=normal;
    K=pigment; mat=surface; local=v;
    float yaw=eye.z;
    float tilt=view.z;
    float roll=view.w;
    if(id==4 && weather.z>0.) {
        float side=sign(v.x);
        float phase=sin(object.z)*side*object.w;
        if(object.y==10.) {
            float leg=smoothstep(.99,1.54,-v.y);
            v.z+=leg*(.31*phase-.06*object.w);
            v.y+=leg*.146*max(0.,cos(object.z)*side)*object.w;
        }else{
            vec3 shoulder=vec3(.218*side,-.22,.07);
            vec3 elbow=vec3(.296*side,-.515,.045);
            vec3 axis=vec3(1,0,0);
            // Preserve glove scale and reduce the reach of the sleeve toward the camera.
            float sleeve=smoothstep(.23,.75,-v.y);
            v.y+=.059*sleeve;
            v.z+=.061*sleeve;
            elbow+=vec3(0.,.031,.033);
            float swing=-.37*phase+.015*sin(view.x*1.6);
            float flex=smoothstep(.42,.55,-v.y)*object.w*(.14-.17*side*sin(object.z-.36));
            v=elbow+rot(v-elbow,axis,flex);
            v=shoulder+rot(v-shoulder,axis,swing);
            n=rot(n,axis,flex+swing);
        }
        yaw=0.;
    }else if(id<5){
        vec3 pivot=vec3(0.,1.30,-.40);
        vec3 axis=vec3(0,0,1);
        float angle=0.;
        if(id==1)angle=-boat.w*.56;
        if(id==4)poseArm(v,n,pivot,-boat.w*.56);
        if(id==2){pivot=vec3(.445,1.30,-.59);axis=vec3(1,0,0);angle=object.y;}
        if(id==3){pivot=vec3(.24,1.62,-.51);axis=vec3(0,.6,.8);angle=-4.24*min(1.,abs(boat.y)/9.6);}
        v=pivot+rot(v-pivot,axis,angle);
        n=rot(n,axis,angle);
        if(weather.z>0.){
            float bob=.072*sin(view.x*2.3);
            v=rot(v,axis,bob*.52)+vec3(0.,bob-.075-ending.y,-365.75);
            n=rot(n,axis,bob*.52);
            v-=vec3(eye.x,eye.w,-eye.y);
        }else{
            v-=vec3(0.,1.865,.50);
            yaw=hull.x;
            tilt=hull.y+hull.z*cos(yaw);
            roll=hull.w*cos(yaw)+hull.z*sin(yaw);
        }
    }else{
        if(id==5){
            vec3 up=vec3(0,1,0);
            if(ending.x>0.){
                float link=clamp(v.y*(48./56.),0.,48.);
                int index=min(47,int(link))*3;
                float mixWeight=link-float(index/3);
                vec4 a=mix(bones[index],bones[index+3],mixWeight);
                vec4 b=mix(bones[index+1],bones[index+4],mixWeight);
                vec4 c=mix(bones[index+2],bones[index+5],mixWeight);
                mat3 basis=transpose(mat3(a.xyz,b.xyz,c.xyz));
                v=vec3(a.w,b.w-ending.y,c.w-405.)+basis*vec3(v.x,0,v.z);
                n=normalize(basis*n);
            }else{
                if(object.y==9.) {
                    float bank=.52+.24*sin(view.x*2.);
                    v.y+=sin(view.x*3.1-abs(v.z)*.34)*abs(v.z)*.31;
                    v=rot(v,vec3(1,0,0),bank);
                    n=rot(n,vec3(1,0,0),bank);
                    v.x*=object.w;n.x*=object.w;
                }else if(object.y==8.) {
                    v.x+=sin(view.x*2.+v.y*.52)*max(v.y,0.)*.087;
                }else v.z+=sin(view.x*1.6+v.x*.32)*.49;
                v=rot(v,up,-animal.w)+vec3(animal.x,animal.y,-animal.z);
                n=rot(n,up,-animal.w);
            }
        }else {
            v.z-=405.;
            v.y-=ending.y;
        }
        v-=vec3(eye.x,eye.w,-eye.y);
    }
    N=n;P=v;
    float right=v.x*cos(yaw)+v.z*sin(yaw);
    float depth=v.x*sin(yaw)-v.z*cos(yaw);
    vec2 q=vec2(right,v.y*cos(tilt)-depth*sin(tilt));
    depth=depth*cos(tilt)+v.y*sin(tilt);
    q=mat2(cos(roll),sin(roll),-sin(roll),cos(roll))*q;
    bool nearModel=id==4 || (id<4 && weather.z==0.);
    // Reserve the front depth interval for the first-person rig so its pixels reject ocean fragments.
    float z=nearModel?-.4*depth-.0195:depth-.2925;
    gl_Position=vec4(q*vec2(1.,view.y)/((nearModel?1.055:.8391)*min(1.,view.y/1.55)),z,depth);
}
