precision highp float;
layout(std140) uniform Globals { vec4 view; vec4 eye; vec4 lamp; vec4 hull; vec4 storm; vec4 animal; vec4 boat; vec4 weather; vec4 ending; };
in vec3 pos;
in vec2 plume;
in float peak;
uniform sampler2D u_sea;
out vec4 color;
void main(){
    vec2 p=plume-vec2(.5,.20);
    float mask=max(0.,1.-dot(p*p,vec2(4.,1.56)));
    vec2 drift=plume*vec2(.28,.115)+pos.xz*.13-vec2(.32,.14)*view.x;
    vec4 n=texture(u_sea,drift);
    float dust=smoothstep(.18,.76,n.b*.6+n.a*.4)*mask*mask;
    float alpha=.46*dust*smoothstep(.21,.59,peak)*smoothstep(1.5,5.,length(pos));
    color=vec4(vec3(.66,.79,.85)*alpha,alpha);
}
