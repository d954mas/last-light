precision highp float;
layout(std140) uniform Globals { vec4 view; vec4 eye; vec4 lamp; vec4 hull; vec4 storm; vec4 animal; vec4 boat; vec4 weather; vec4 ending; };
in vec2 uv;

uniform sampler2D u_sea;
uniform sampler2D u_frame;
uniform sampler2D u_halo;
out vec4 color;
float rainLayer(vec2 p,float seed){
    float column=floor(p.x);
    float phase=fract(sin(mod(column,431.)*17.37+seed)*413.19);
    p.y+=phase*7.3+view.x*phase*4.5;
    vec2 cell=floor(p);
    vec3 h=fract(vec3(cell.xyx)*vec3(.1031,.103,.0973));
    h+=dot(h,h.yzx+33.33+seed);
    vec2 rnd=fract((h.xx+h.yz)*h.zy);
    vec2 delta=fract(p)-vec2(.2+.6*rnd.x,.27+.46*rnd.x);
    float width=max(fwidth(p.x),.06);
    return (1.-smoothstep(.0,width,abs(delta.x)))*max(0.,1.-abs(delta.y)*(2.55+rnd.x*1.6))*smoothstep(.56,.98,rnd.y);
}
vec3 hash3(vec2 id){
    vec3 p=fract(id.xyx*vec3(.1031,.103,.0973));
    p+=dot(p,p.yzx+33.33);
    return fract((p.xxy+p.yzz)*p.zyx);
}
vec3 bead(vec2 q,float t,float amount,inout vec2 warp){
    vec2 id=floor(q);
    vec3 seed=hash3(id);
    float clock=t*(.39+.43*seed.z)+seed.x;
    vec3 h=hash3(id+floor(clock)*23.7);
    if(h.z>amount) return vec3(0.);
    float age=fract(clock);
    vec2 d=fract(q)-vec2(.19+.62*h.x,.75-.43*h.y);
    d.y+=age*age*(.13+.43*h.y);
    d.x+=.021*sin(20.*d.y+seed.y*12.);
    d.y*=.74+.23*h.x;
    float size=.034+.096*h.z;
    float r=length(d)/size;
    if(r>1.18) return vec3(0.);
    float cover=(1.-smoothstep(.75,1.18,r))*smoothstep(0.,.035,age)*(1.-smoothstep(.43,.95,age));
    warp+=cover*d/size;
    float edge=smoothstep(.49,.97,r);
    float glint=exp(-23.*dot(d/size-vec2(-.31,.41),d/size-vec2(-.31,.41)));
    return cover*vec3(.045+edge*.24+glint*.75,.19+.24*edge+.5*glint,glint);
}
void main(){
    vec2 q=(uv-.5)*vec2(1.,1./view.y)*min(1.,view.y/1.55);
    float t=view.x;
    float rush=min(1.,abs(boat.y)*.105)*(1.-smoothstep(.3,1.5,abs(hull.x)));
    float wind=.19*cos(eye.z)+.075*sin(t*.85)+.09*sin(t*.29)+view.w;
    vec2 rain=vec2((q.x-wind*q.y)/(1.+rush*.44*clamp(q.y,-.8,.8)),q.y);
    float falling=t*1.48+sin(t*.7)*.17;
    float drops=rainLayer(vec2(rain.x*236.,(rain.y+falling*.62)*36.),.15)*.63;
    drops+=rainLayer(vec2((rain.x+.047*q.y)*118.,(rain.y+falling)*15.),.72)*.94;
    drops+=rainLayer(vec2((rain.x-.064*q.y)*53.,(rain.y+falling*1.64)*6.),.46)*.54;
    float grain=texture(u_sea,q*vec2(2.5)+fract(t*vec2(.72,.98))).a;
    float spray=drops*(.21+storm.x*.4+.075*rush)+grain*.021;
    float vignette=smoothstep(.13,.48,dot(q,q))*.48;
    vec2 warp=vec2(0.);
    vec3 lens=bead(q*14.,t,.32+.23*rush,warp);
    lens+=bead(q*32.+13.1,t*1.55,.14+.08*rush,warp)*.65;
    lens*=mix(.51,1.,smoothstep(.03,.27,length(q)));
    vec3 rgb=vec3(.59,.72,.8)*(spray+min(.72,lens.x)*(.69+storm.x));
    float alpha=1.-(1.-spray)*(1.-vignette)*(1.-min(.86,lens.y));
    float fade=smoothstep(13.6,15.,ending.x);
    rgb+=vec3(1.,.71,.4)*ending.z*.81;
    vec2 st=uv-warp*vec2(.009,.009*view.y);
    vec3 film=texture(u_frame,st).rgb;
    vec3 glow=texture(u_halo,st).rgb;
    vec3 flare=texture(u_halo,st+vec2(.023,0)).rgb+texture(u_halo,st-vec2(.023,0)).rgb;
    film=film*(1.-alpha)+rgb+glow*.54+flare*.074;
    film=max(vec3(0.),(film-.24)*1.12+.24);
    film*=mix(vec3(.93,1.01,1.075),vec3(1.085,1.016,.943),smoothstep(.19,.86,film.r));
    film+=vec3(.009,.017,.023)*(1.-smoothstep(0.,.23,film.g));
    film=film/(1.+max(film-.76,vec3(0.))*.73);
    color=vec4(mix(film,vec3(.012,.027,.041),fade),1.);
}
