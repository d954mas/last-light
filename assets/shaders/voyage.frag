precision highp float;
layout(std140) uniform Globals { vec4 view; vec4 eye; vec4 lamp; vec4 hull; vec4 storm; vec4 animal; vec4 boat; vec4 weather; vec4 ending; };
layout(std140) uniform Draw { vec4 object; vec4 bones[147]; };
in vec3 N;
in vec3 P;
in vec3 K;
in vec3 local;
in vec2 mat;
uniform sampler2D u_noise;
uniform sampler2D u_sky;
uniform sampler2D u_maps;
uniform sampler2D u_bump;
out vec4 color;
vec3 lantern(vec3 delta,vec3 n,vec3 V,vec3 albedo,float gloss){
    float d2=max(.015,dot(delta,delta));
    vec3 dir=delta*inversesqrt(d2);
    vec3 halfDir=normalize(dir+V);
    float lobe=pow(max(0.,dot(n,halfDir)),mix(34.,112.,gloss));
    float wrap=max(0.,.12+.88*dot(n,dir));
    return vec3(1.,.46,.126)*(albedo*wrap*1.55+lobe*(.31+gloss*1.45))/(1.+d2*.81);
}
void main(){
    vec3 V=normalize(-P);
    vec3 n=normalize(N);
    if(dot(n,V)<0.)n=-n;
    vec2 st=local.xz+local.y*vec2(.61,.83);
    vec4 tex=texture(u_noise,st*.47);
    vec4 detail=texture(u_noise,st*2.9);
    n=normalize(n+(detail.rgb-.5)*.12+(tex.rgb-.5)*.08);
    vec3 L=normalize(vec3(-.38,.84,.48));
    vec3 weights=abs(n);
    bool horizontal=weights.y>max(weights.x,weights.z);
    bool side=weights.x>weights.z;
    vec2 coords=horizontal?local.xz:(side?local.zy:local.xy);
    bool land=object.x==6.;
    bool glove=object.x==4.;
    float leather=object.y==10.?0.:(object.y==11.?smoothstep(.71,.77,-local.y):1.-smoothstep(-.251,-.204,local.z));
    bool timber=(object.x==1.&&K.r>2.3*K.b)||(land&&K.r>K.b*1.5&&mat.x>.31)
        ||(object.x==0.&&local.y<.415&&K.r>K.b*1.35);
    bool stone=land && (abs(mat.x-.59)<.008 || (local.y<6.4 && abs(mat.x-.38)<.004));
    if(stone) timber=false;
    float slot=stone?2.:(timber?0.:1.);
    float density=stone?.24:(land?.61:1.4);
    if(object.x==1. && timber){
        vec2 v=local.xy-vec2(0,1.30);
        coords=vec2(length(v)*1.75+local.z*.55,atan(v.x,v.y)*.34);
    }
    vec2 base=coords*density;
    vec2 atlas=vec2(fract(base.x),(slot+.002+.996*fract(base.y))/3.);
    vec2 grad=base/vec2(1.,3.);
    vec4 diffuse=textureGrad(u_maps,atlas,dFdx(grad),dFdy(grad));
    vec3 bump=textureGrad(u_bump,atlas,dFdx(grad),dFdy(grad)).xyz*2.-1.;
    vec3 across=horizontal?vec3(bump.x,0,bump.y):(side?vec3(0,bump.y,bump.x):vec3(bump.xy,0));
    float metal=1.-smoothstep(.13,.27,mat.x);
    float grain=clamp(dot(diffuse.rgb,vec3(.28,.58,.14)),.1,.95);
    float relief=stone?.88:(timber?.42:(glove?.055:.18));
    if(object.x==5.) relief=.09;
    n=normalize(n+across*relief*(1.-.87*metal));
    vec3 R=reflect(-V,n);
    float sky=texture(u_sky,vec2(.705+atan(R.x,R.z)*.15915+view.x*.0013,clamp(1.-abs(R.y)*.6366,.012,.993))).r;
    float rough=clamp(mat.x,.09,1.);
    float rim=pow(1.-max(0.,dot(n,V)),4.);
    float gloss=pow(max(0.,dot(normalize(L+V),n)),mix(130.,7.,rough));
    vec3 c=K*(.73+.35*tex.b+.24*detail.a);
    float modulation=clamp(.24+1.82*grain,.32,1.95);
    c*=mix(1.,modulation,stone?.86:(timber?.87:(glove?.09:.38)));
    if(stone) c*=.58;
    if(object.x==1.) c*=mix(.32,1.,smoothstep(.038,.122,length(vec3(abs(local.x)-.294,local.y-1.30,local.z+.4))));
    float ambient=land?1.:.76;
    vec3 light=ambient*vec3(.48,.65,.84)*(.28+.48*max(n.y,0.)+.48*max(dot(n,L),0.)+1.4*storm.x);
    vec3 refl=vec3(.55,.74,.89)*(.3+storm.x+.65*tex.b);
    vec3 rgb=c*light+refl*(.12*rim+gloss*.47)*(1.-rough);
    float glossWeight=clamp(1.03-rough*diffuse.a,0.,1.);
    float reflection=sky*.67+.28*exp(-22.*abs(R.y-.08))+.22*max(0.,R.y);
    vec3 env=vec3(.39,.57,.83)*reflection;
    env+=vec3(1.,.61,.25)*pow(max(dot(R,normalize(vec3(-.57,.46,.6))),0.),14.)*.56;
    float chrome=metal*(1.-float(timber))*(1.-float(glove))*smoothstep(.034,.31,K.b);
    rgb=mix(rgb,rgb*.19+env*.48,chrome*.78);
    rgb+=env*glossWeight*(.17*rim+.012)*(.52+tex.g);
    float film=clamp(.48+.73*tex.g-.39*diffuse.a,0.,1.);
    if(land){
        vec3 p=local;
        float sheen=film*(.38+.62*abs(n.y));
        if(p.y<7. && p.z>5.){
            bool pier=p.z>19.;
            float k=clamp(floor((p.z-7.5)/7.),0.,1.);
            float z=pier?(p.z>26.57?32.73:20.43):11.+k*7.;
            float y=pier?2.49:4.73-2.5*k;
            vec3 delta=vec3(pier?1.72:1.39,y,z)-p;
            rgb+=lantern(delta,n,V,c,sheen);
            delta.x-=pier?3.44:2.78;
            rgb+=lantern(delta,n,V,c,sheen);
        }else if(p.y>=6. && p.y<31.){
            float k=clamp(floor((p.y-6.1)*.5),1.,11.);
            vec3 bulb=vec3(sin(k*1.5708)*4.89,7.1+k*2.,cos(k*1.5708)*4.89);
            rgb+=lantern(bulb-p,n,V,c,sheen);
        }
        rgb+=env*sheen*(.045+.26*rim)*smoothstep(.07,.83,n.y);
    }
    if(glove) {
        rgb+=vec3(.23,.46,.67)*pow(1.-max(dot(n,V),0.),2.5)*(.17+.36*max(0.,n.y));
        rgb+=vec3(1.,.51,.13)*.044*max(0.,dot(n,normalize(vec3(0.,1.5,-.55)-local)));
        vec3 canvas=c*(light+vec3(.13,.081,.035))+refl*(.025*rim+.055*gloss);
        canvas+=env*.018*rim;
        rgb=mix(canvas*.76,rgb*1.24,leather);
    }
    if(object.x<4.5 && weather.z==0.){
        vec3 at=P+vec3(0.,1.865,.50);
        vec3 panel=at-vec3(.0,1.44,-.43);
        vec3 bulb=vec3(-.212,1.302,-.467)-at;
        float occlusion=1.-.58*exp(-5.*length(panel))*smoothstep(.0,.09,-panel.y);
        rgb*=occlusion;
        rgb+=lantern(bulb*7.,n,V,c,film)*.56;
        rgb+=lantern((vec3(.236,1.613,-.47)-at)*7.,n,V,c,film)*.41;
        vec2 fromTower=vec2(eye.x,eye.y-405.)/lamp.z;
        float sweep=smoothstep(.984,.9998,dot(fromTower,vec2(weather.w,-lamp.w)))*smoothstep(74.,194.,lamp.z);
        vec3 gold=vec3(1.,.58,.23);
        rgb+=gold*(c*.58+vec3(.18,.11,.065)*rim+gloss*.47)*sweep;
        rgb+=env*film*(.028+rim*.098);
    }
    if(object.x==5.){
        rgb+=vec3(.0,.49,.66)*mat.y;
        rgb+=refl*pow(1.-max(dot(n,V),0.),2.)*.16;
        vec3 toward=vec3(-eye.x,33.-ending.y-eye.w,eye.y-405.)-P;
        float wet=pow(max(dot(R,normalize(toward)),0.),26.);
        vec2 beam=vec2(weather.w,lamp.w);
        float sweep=smoothstep(.92,.998,dot(-normalize(toward.xz),beam));
        rgb+=vec3(1.,.51,.18)*(.05*rim+wet)*(.27+1.35*sweep);
        rgb+=env*film*.093;
    }else rgb+=vec3(1.,.44,.099)*mat.y*1.48;
    rgb=pow(max(rgb,vec3(0)),vec3(.51));
    if(object.x>=5.){
        float r=length(P);
        rgb=mix(rgb,vec3(.21,.285,.34)+storm.x*.3,1.-exp(-r*.00155));
        if(object.x==6.){
            float d=length(local-vec3(0.,33.,0.));
            rgb+=vec3(1.,.55,.19)*exp(-d*.4)*(1.+5.*ending.z);
            rgb*=mix(.65,1.,smoothstep(.12,1.5,local.y));
            rgb+=vec3(.6,.36,.1)*exp(-length(local-vec3(0.,7.4,3.4))*.85);
        }
    }
    color=vec4(rgb,1);
}
