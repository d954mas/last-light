precision highp float;
layout(std140) uniform Globals { vec4 view; vec4 eye; vec4 lamp; vec4 hull; vec4 storm; vec4 animal; vec4 boat; vec4 weather; vec4 ending; };
in vec2 uv;
uniform sampler2D u_cloud;

out vec4 color;
void main(){
    vec2 q=(uv-.5)*1.6782*min(1.,view.y/1.55)/vec2(1.,view.y);
    q=mat2(cos(view.w),-sin(view.w),sin(view.w),cos(view.w))*q;
    float dz=cos(view.z)-q.y*sin(view.z);
    q.y=q.y*cos(view.z)+sin(view.z);
    q/=max(dz,.001);
    float az=atan(q.x,1.);
    float el=atan(q.y,length(vec2(q.x,1.)));
    float n=texture(u_cloud,vec2(.705+(az+eye.z)*.15915+view.x*.0013,clamp(1.-el*.6366,.002,.998))).r;
    vec3 sky=mix(vec3(.018,.04,.064),vec3(.30,.415,.50),pow(n,1.38));
    sky+=vec3(.41,.53,.68)*storm.x*(.4+n);
    float mist=exp(-max(el,0.)*8.);
    sky=mix(sky,vec3(.253,.335,.39)+storm.x*.28,mist*.8);
    vec2 d=(q*max(lamp.y,.01)-vec2(lamp.x,(33.-ending.y-eye.w)/lamp.z))*lamp.z;
    if(storm.x>.01 && el>0.){
        float offset=sin(eye.z+az-weather.x);
        float seed=weather.x*37.;
        float jag=.034*sin(17.*el+seed)+.014*sin(65.*el-seed)+.008*sin(159.*el)+.004*sin(399.*el+seed)+.002*sin(945.*el);
        float branch=abs(offset-jag*.7-max(0.,.22-el)*.49);
        if(el<.22 && cos(eye.z+az-weather.x)>0.) sky+=vec3(.56,.72,1.)*storm.x*exp(-branch*900.);
        float bolt=abs(offset-jag);
        if(cos(eye.z+az-weather.x)>0.) sky+=vec3(.66,.81,1.)*storm.x*(1.7*exp(-bolt*650.)+.6*exp(-bolt*22.));
    }
    // Closest approach of the view ray and the moving cone axis in world space.
    vec3 source=vec3(-eye.x,33.-ending.y-eye.w,405.-eye.y);
    vec3 ray=normalize(vec3(sin(az+eye.z),tan(el),cos(az+eye.z)));
    vec3 axis=normalize(vec3(weather.w,-.119,-lamp.w));
    float cosine=dot(ray,axis);
    float along=clamp((dot(source,ray)*cosine-dot(source,axis))/max(.0001,1.-cosine*cosine),0.,480.);
    vec3 point=source+axis*along;
    float depth=dot(point,ray);
    vec3 miss=point-ray*depth;
    float width=.7+along*.073;
    float beam=exp(-dot(miss,miss)/(width*width))*smoothstep(0.,5.,depth)*exp(-along*.005);
    float rad=length(d);
    float halo=lamp.y>0.?smoothstep(4.,26.,lamp.z)*(.70*exp(-rad*.16)+1.5*exp(-rad*1.05)):0.;
    sky+=vec3(1.,.66,.34)*(beam*(.54+.48*n)+halo)*(1.-smoothstep(29.,33.,ending.y));
    float farMist=1.-smoothstep(-.014,.055,el);
    sky=mix(sky,vec3(.213,.286,.348)+storm.x*.31,farMist*smoothstep(6.,23.,eye.w));
    color=vec4(sky,1);
}
