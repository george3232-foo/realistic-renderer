// World-space stratus. The upper sky grades into a narrow warm cloud bank.
in vec2 st;
out vec4 frag;
uniform mat4 unproject;
uniform vec3 eye;
float hash(vec2 p){
    vec3 a=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));
    a+=dot(a,a.yzx+31.32);
    return fract((a.x+a.y)*a.z);
}
float cloud(vec2 p){
    vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
void main(){
    vec4 p=unproject*vec4(st*2.-1.,1.,1.);
    vec3 v=normalize(p.xyz/p.w-eye);
    vec2 q=vec2(v.x+.24*v.z,v.y)*vec2(5.,10.);
    float cover=.57*cloud(q)+.29*cloud(2.13*q)+.11*cloud(4.35*q)+.03*cloud(10.7*q);
    float bank=smoothstep(.35,.465,v.y)+.38*exp(-pow(abs(v.y-.24)*20.,2.));
    float l=1.124+1.468*bank+.856*(cover-.44);
    vec3 c=mix(vec3(.998,.943,1.),vec3(.958,.95,1.),smoothstep(.37,.49,v.y));
    frag=vec4(l*c,1.);
}
