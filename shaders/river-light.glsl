// Shared camera-space atmosphere and two-scale light-space visibility, in linear RGB.
uniform vec3 eye;
uniform float time;
uniform int era,view;
uniform sampler2D clouds;
uniform mat4 lightNear,lightFar;
uniform sampler2DShadow fixedDepth,farDepth,movingDepth;
uniform bool noShadow;
const vec3 sunDir=vec3(.49066284,.7409994,.4606223);
const vec3 lightColor=vec3(1.24,1.116,.963);
float sat(float v){return clamp(v,0.,1.);}
float rand2(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.11369,.13787));q+=dot(q,q.yzx+19.19);return fract((q.x+q.y)*q.z);}
float pcf(sampler2DShadow map,vec3 p,float texel){
    vec3 eps=vec3(.81*texel,.34*texel,0.);
    return .25*(texture(map,p+eps)+texture(map,p-eps)+texture(map,p+vec3(-eps.y,eps.x,0.))+texture(map,p+vec3(eps.y,-eps.x,0.)));
}
float shadow(vec3 world,vec3 nr){
    if(noShadow)return 1.;
    vec3 near=(lightNear*vec4(world+nr*.039,1.)).xyz*.5+.5;
    vec3 far=(lightFar*vec4(world+nr*.161,1.)).xyz*.5+.5;
    near.z-=.000045;far.z-=.000113;
    float d=2.*max(abs(near.x-.5),abs(near.y-.5));
    float a=1.,b=1.;
    if(d<1.)a=min(pcf(fixedDepth,near,1./3072.),pcf(movingDepth,near-vec3(0,0,.000109),1./1536.));
    if(d>.88 && max(abs(far.x-.5),abs(far.y-.5))<.499)b=pcf(farDepth,far,1./2048.);
    return mix(a,b,smoothstep(.88,1.,d));
}
vec3 skyColour(vec3 d){
    float h=max(d.y,0.);
    float az=atan(d.x,-d.z)*.159154943;
    float v=1.-asin(min(1.,h))*.63661977;
    vec2 uv=vec2(az+.253+time*.00015,clamp(v-.044*(1.-h),.004,.995));
    vec3 sky=textureLod(clouds,uv,0.).rgb;
    float l=dot(sky,vec3(.27,.63,.1));
    vec3 cool=mix(vec3(.122,.196,.292),vec3(.27,.354,.444),smoothstep(.12,.39,l));
    vec3 bank=vec3(.88,.839,.808)*(.384+.91*pow(l,1.35));
    vec3 color=mix(cool,bank,smoothstep(.223,.512,l));
    color+=.049*sky;
    color+=vec3(.34,.27,.18)*pow(max(0.,dot(sunDir,d)),26.);
    return mix(vec3(.79,.793,.8),color,smoothstep(-.016,.172,h));
}
vec3 haze(vec3 c,vec3 p){
    float dist=length(p-eye);
    float ground=exp(-max(p.y,0.)*.053);
    float k=dist*(.000655+.00072*ground)+max(dist-122.,0.)*.00189;
    vec3 air=mix(vec3(.53,.57,.625),vec3(.82,.81,.797),smoothstep(118.,605.,dist));
    return mix(c,air,1.-exp(-k));
}
