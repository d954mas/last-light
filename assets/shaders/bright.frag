precision highp float;
in vec2 uv;
uniform sampler2D u_frame;
out vec4 color;
vec3 bright(vec2 p) {
    vec3 c=texture(u_frame,p).rgb;
    float hi=max(max(c.r,c.g),c.b);
    return c*smoothstep(.57,.98,hi)*hi;
}
void main(){
    vec2 stepUV=1./vec2(textureSize(u_frame,0));
    vec3 sum=bright(uv+stepUV)+bright(uv-stepUV)+bright(uv+vec2(stepUV.x,-stepUV.y))+bright(uv+vec2(-stepUV.x,stepUV.y));
    color=vec4(sum*.25,1.);
}
