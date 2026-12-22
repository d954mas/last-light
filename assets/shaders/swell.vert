precision highp float;
layout(std140) uniform Globals { vec4 view; vec4 eye; vec4 lamp; vec4 hull; vec4 storm; vec4 animal; vec4 boat; vec4 weather; vec4 ending; };
layout(std140) uniform Draw { vec4 mode; };
out vec2 plume;
out vec3 pos;
out vec3 normal;
out float peak;
void wave(vec2 k,float h,float phase,vec2 p){
    float f=dot(k,p)+phase;
    float s=sin(f),c=cos(f);
    pos.y+=h*s;
    normal.xz-=h*k*c;
    peak+=h*length(k)*s;
}
highp vec4 swell_position(){
    float x=float(gl_VertexID%257)/128.-1.;
    float z=0.30*exp(float(gl_VertexID/257)*0.039);
    z*=1.+3.5*smoothstep(180.,192.,float(gl_VertexID/257));
    float sn=sin(eye.z),cs=cos(eye.z);
    vec2 p=mat2(cs,-sn,sn,cs)*vec2(x*z*(1.18+3.*smoothstep(.35,1.15,abs(view.z))),z);
    float side=x*z*(1.18+3.*smoothstep(.35,1.15,abs(view.z)));
    plume=vec2(0.);
    if(mode.x>0.){
        int index=gl_VertexID/6;
        vec2 cell=vec2(index%96,index/96)-48.+floor(eye.xy);
        vec2 jitter=fract(sin(mat2(13.8,44.4,19.12,8.67)*cell)*431.7);
        p=cell+jitter-eye.xy;
        side=dot(p,vec2(cs,-sn));
        z=dot(p,vec2(sn,cs));
        if(z<1.5 || abs(side)>z+2.) { return vec4(2.,2.,2.,1.); }
        int i=gl_VertexID%6;
        plume=vec2(i==1||i==3||i==4?1.:0.,i==2||i==4||i==5?1.:0.);
    }
    pos=vec3(p.x,-eye.w,p.y);
    normal=vec3(0,1,0);
    peak=0.;
    vec2 site=p+eye.xy;
    vec2 bend=sin(mat2(.041,-.027,.022,.048)*site+view.x*vec2(.16,-.18))*5.1
             +sin(mat2(.082,.103,-.096,.071)*site-view.x*.31)*1.8;
    vec2 warped=p+bend*smoothstep(12.,65.,length(p));
    wave(vec2(.131,.236),1.04,storm.y,warped);
    wave(vec2(-.356,.224),.54,storm.z,warped);
    wave(vec2(.59,.36),.26,storm.w,warped);
    p+=eye.xy;
    wave(vec2(-.23,1.25),.133,3.54*view.x,p);
    wave(vec2(.84,1.73),.076,4.34*view.x+1.3,p);
    wave(vec2(-2.4,1.45),.046,5.25*view.x,p);
    wave(vec2(1.92,3.14),.032,6.01*view.x,p);
    float chop=sin(4.72*p.x+3.13*p.y+7.45*view.x)+.58*sin(-6.82*p.x+6.1*p.y+9.48*view.x);
    pos.y+=chop*(.018+.052*smoothstep(.1,.65,peak))*(1.-smoothstep(14.,62.,z));
    peak+=.046*chop;
    float grouping=sin(site.x*.048+site.y*.061+bend.y*.27)+.72*sin(dot(site,vec2(-.073,.057))+view.x*.23);
    peak*=mix(1.,.72+.29*grouping,smoothstep(28.,91.,length(p)));
    float bow=0.;
    if(boat.z!=0.){
        vec2 delta=p-animal.xz;
        vec2 axis=vec2(cos(animal.w),-sin(animal.w));
        vec2 body=vec2(dot(delta,axis),dot(delta,vec2(-axis.y,axis.x)));
        float reach=length(body/vec2(14.,3.8));
        bow=boat.z*exp(-abs(reach-1.)*3.);
    }
    float range=length(p-vec2(0,405));
    float scale=mix(.055,1.,smoothstep(36.,78.,range+ending.y*1.8));
    float wall=0.;
    if(ending.x>3. && ending.x<15.){
        wall=exp(-abs(range-19.-ending.y*.96+bend.x*.46+1.3*sin(.48*site.y+view.x))*.2)*smoothstep(3.,6.,ending.x)*(1.-smoothstep(12.,15.,ending.x));
        wall*=smoothstep(-1.12,.63,grouping+.45*sin(site.x*.24-site.y*.18));
    }
    pos.y=(pos.y+eye.w)*scale-eye.w+bow*.67+wall*2.4;
    peak=peak*scale+bow*.6+wall*1.25;
    normal.xz*=scale;
    if(mode.x>0.) {
        if(peak<.21) { return vec4(2.,2.,2.,1.); }
        side+=(plume.x-.5)*2.3+plume.y*.62*cs;
        pos.y+=plume.y*(.32+peak*.56)-.08;
    }
    vec2 q=vec2(side,pos.y*cos(view.z)-z*sin(view.z));
    z=z*cos(view.z)+pos.y*sin(view.z);
    q=mat2(cos(view.w),sin(view.w),-sin(view.w),cos(view.w))*q;
    return vec4(q*vec2(1.,view.y)/(.8391*min(1.,view.y/1.55)),z-.2925,z);
}
void main(){
    gl_Position=swell_position();
}
