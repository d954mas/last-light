precision highp float;
layout(std140) uniform Globals { vec4 view; vec4 eye; vec4 lamp; vec4 hull; vec4 storm; vec4 animal; vec4 boat; vec4 weather; vec4 ending; };
in vec3 pos;
in vec3 normal;
in float peak;
uniform sampler2D u_sea;
uniform sampler2D u_cloud;
out vec4 color;
void main(){
    vec2 p=pos.xz+eye.xy;
    float t=view.x;
    float r=length(pos);
    vec4 a=texture(u_sea,p*.069+vec2(.016,.072)*t);
    p+=.21*(a.xy-.5);
    vec4 b=texture(u_sea,p.yx*.25+vec2(.14,-.04)*t+a.rg*.022);
    vec4 c=texture(u_sea,p*.72+vec2(-.05,.32)*t);
    vec3 N=normalize(normal+vec3((a.x-.5)*.49+(b.y-.5)*.39+(c.x-.5)*.27,0.,(a.y-.5)*.55+(b.x-.5)*.45+(c.y-.5)*.28));
    vec3 V=normalize(-pos);
    vec3 R=reflect(-V,N);
    float nv=dot(N,V);
    float fres=.022+.978*pow(1.-clamp(sqrt(nv*nv+.006),0.,1.),4.);
    fres*=.61+.43*b.b+.22*(c.a-.5);
    fres*=mix(.66,1.,smoothstep(.02,.19,abs(nv)));
    float env=texture(u_cloud,vec2(.705+atan(R.x,R.z)*.15915+view.x*.0013,clamp(1.-abs(R.y)*.6366,.002,.998))).r;
    vec3 refl=mix(vec3(.12,.19,.25),vec3(.61,.75,.84),env);
    float edge=smoothstep(.08,.77,peak+(a.b-.5)*.64);
    vec3 water=vec3(.008,.052,.076)+vec3(.012,.235,.242)*edge;
    water=mix(water,refl,fres*(.76+.24*R.y));
    vec2 L=mat2(cos(eye.z),-sin(eye.z),sin(eye.z),cos(eye.z))*lamp.xy*lamp.z;
    vec3 H=normalize(normalize(vec3(L.x,33.-ending.y-eye.w,L.y)-pos)+V);
    float glint=pow(max(dot(N,H),0.),106.);
    vec2 lightToSea=pos.xz-L;
    vec2 beam=vec2(weather.w,-lamp.w);
    float along=max(0.,dot(lightToSea,beam));
    float width=2.4+along*.087;
    vec2 offset=vec2(dot(lightToSea,vec2(beam.y,-beam.x)),eye.w+pos.y-33.+ending.y+.119*along);
    float pool=exp(-dot(offset,offset)/(width*width))*smoothstep(4.,28.,along);
    float activeLight=1.-smoothstep(29.,33.,ending.y);
    float shine=glint*(.73+pool*5.2)*smoothstep(0.,.2,H.y);
    water+=vec3(1.,.64,.31)*activeLight*(shine+pool*(.15+.44*edge+.46*fres));
    if(lamp.z<95.){
        vec3 delta=vec3(L.x,2.49-eye.w-ending.y,L.y-32.73)-pos;
        delta.x+=sign(pos.x-L.x)*1.72;
        delta.z+=12.3*step(delta.z,-6.15);
        vec3 direction=normalize(delta);
        float candle=pow(max(0.,dot(N,normalize(V+direction))),47.);
        water+=vec3(1.,.42,.091)*candle*3.8/(1.+.055*dot(delta,delta));
        float range=length(lightToSea);
        water*=1.-.37*(1.-smoothstep(19.,35.,range))*(1.-smoothstep(2.,10.,ending.y));
    }
    vec2 drift=p*vec2(.062,.22)+vec2(.018,.16)*t+a.xy*.076+b.xy*.023;
    vec4 lace=texture(u_sea,drift);
    float threads=1.-smoothstep(.0,.19,abs(lace.z-.49+.28*(b.b-.5)));
    float froth=peak+.31*(a.z-.5)+.29*(b.z-.5)+.27*(lace.a-.5);
    float foam=smoothstep(.42,.76,froth)*(.34+.66*threads)
        +smoothstep(.19,.56,froth)*threads*.33+.14*threads*smoothstep(.53,.82,a.b);
    if(abs(boat.y)>.001){
        vec2 axis=vec2(cos(boat.x),-sin(boat.x));
        vec2 wake=vec2(dot(pos.xz,axis),dot(pos.xz,vec2(-axis.y,axis.x)));
        float aft=-wake.y*sign(boat.y);
        float ridge=abs(abs(wake.x)-(.96+max(aft,0.)*.32));
        float prop=exp(-abs(wake.x)*1.8)*smoothstep(1.3,3.,aft);
        float trail=(exp(-ridge*2.3)+prop)*smoothstep(-2.,.3,aft)*exp(-abs(aft)*.12);
        foam+=trail*min(1.,abs(boat.y)*.36)*(.35+.9*threads)*(.28+b.a);
    }
    if(boat.z>0.){
        vec2 d=p-animal.xz;
        vec2 dir=vec2(cos(animal.w),-sin(animal.w));
        vec2 ell=vec2(dot(d,dir)/14.,dot(d,vec2(-dir.y,dir.x))/4.);
        water*=1.-.77*boat.z*(1.-smoothstep(.52,1.25,length(ell)));
    }
    foam=min(foam,1.)*(1.-.89*smoothstep(62.,225.,r));
    water=mix(water,vec3(.69,.81,.89)*(.65+.50*c.a),foam);
    water+=storm.x*(.06+.5*fres+.32*foam);
    float haze=1.-exp(-r*(.0045+.0017*smoothstep(4.,28.,eye.w)));
    water=mix(water,vec3(.213,.286,.348)+storm.x*.31,haze);
    water+=vec3(1.,.69,.35)*pool*activeLight*(foam+.24)*.49;
    water=mix(water,vec3(.213,.286,.348)+storm.x*.31,smoothstep(430.,900.,r));
    color=vec4(water,1);
}
