in vec3 P;in vec2 uv;out vec4 frag;
uniform samplerCube environment;
uniform sampler2D mirrorTex,bedMap,waves;
uniform vec3 eye;uniform mat4 reflectionVP;uniform bool planar;uniform float time;
void main(){
    vec2 q=P.xz;
    vec2 ripple=texture(waves,q*.213+vec2(.019,.012)*time).xy+texture(waves,q.yx*.36+vec2(.003,-.024)*time).yx-1.;
    vec3 n=normalize(vec3(ripple.x*.098,1.,ripple.y*.098));vec3 v=normalize(eye-P),r=reflect(-v,n);
    vec3 spec;
    if(planar){vec4 p=reflectionVP*vec4(P,1.);spec=texture(mirrorTex,clamp(p.xy/p.w*.5+.5+ripple*.022,.001,.999)).rgb;}
    else{vec3 t=(mix(vec3(-11.,-.5,-7.7),vec3(11.,5.,7.9),step(vec3(0.),r))-P)/r;spec=textureLod(environment,P+r*min(t.x,min(t.y,t.z))-vec3(0.,.36,0.),.45).rgb;}
    float fresnel=.02037+.97963*pow(1.-max(dot(v,n),0.),5.);
    vec3 ray=refract(-v,n,1./1.333);vec2 floorXZ=q+ray.xz*.48/max(-ray.y,.12);
    vec3 bed=texture(bedMap,floorXZ/1.8).rgb*vec3(.038,.29,.285);
    float edge=3.-max(abs(q.x),abs(q.y));float shadow=smoothstep(.01,.41,min(3.-q.x,3.-q.y));
    float caustic=pow(max(0.,1.-abs(sin(14.*floorXZ.x+4.*ripple.y)+sin(16.*floorXZ.y+3.*ripple.x))),6.);
    vec3 transmitted=bed*(.39+.75*shadow+caustic*.34)*mix(.56,1.,smoothstep(0.,.16,edge));
    float sparkle=pow(max(dot(r,vec3(.48,.8,.36)),0.),620.);
    frag=vec4(mix(transmitted,spec,fresnel)+vec3(4.,3.7,3.3)*sparkle,1.);
}