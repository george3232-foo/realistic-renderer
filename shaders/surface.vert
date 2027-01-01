layout(location=0) in vec3 position;
layout(location=1) in vec3 normal;
layout(location=2) in vec4 tangent;
layout(location=3) in vec2 texcoord;
layout(location=4) in vec2 uvLight;
layout(location=5) in vec4 vertexColor;
#ifdef RIAD
layout(location=6) in vec4 skyTransfer;
#else
layout(location=6) in float skyAccess;
#endif
uniform mat4 model[48], vp;
uniform float clipHeight;
uniform sampler3D grid;
out vec2 uv;
#ifndef DEPTH
out vec3 P,N;out vec4 T,vc;out vec2 lm;out float access;
out vec3 localLight;
#endif
void main(){
    mat4 m=model[gl_InstanceID];vec4 world=m*vec4(position,1.);
    gl_Position=vp*world;gl_ClipDistance[0]=world.y-clipHeight;
    uv=texcoord;
#ifndef DEPTH
    P=world.xyz; mat3 b=mat3(m);N=normalize(transpose(inverse(b))*normal);
    T=vec4(normalize(b*tangent.xyz),tangent.w*sign(determinant(b)));
    vc=vertexColor;lm=uvLight;
#ifdef RIAD
    access=4.*skyTransfer.x;localLight=4.*skyTransfer.yzw;
#else
    access=skyAccess;
    vec3 coord=(P+vec3(12.5,.31,12.5)+N*.34)/vec3(25.,6.,21.);
    localLight=4.*textureLod(grid,coord,0.).rgb;
#endif
#endif
}