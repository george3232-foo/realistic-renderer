in vec3 P;
out vec4 frag;
uniform sampler2D mirrorTex,waves;
uniform mat4 reflectionVP;
uniform bool planar;
uniform int wakeCount;
uniform vec4 vessels[24];
void main(){
    vec2 q=P.xz;
    vec3 v=normalize(eye-P);
    float d=length(eye-P);
    vec2 swirl=texture(waves,q*.005+time*.003).rg-.5;
    q+=.69*swirl;
    vec2 slope=.069*vec2(.66,1.53)*cos(dot(q,vec2(.66,1.53))-3.45*time)+.034*vec2(2.16,-1.16)*cos(dot(q,vec2(2.16,-1.16))-4.36*time)+.023*vec2(-1.49,3.67)*cos(dot(q,vec2(-1.49,3.67))-5.3*time);
    vec2 rip=texture(waves,q*vec2(.038,.078)+vec2(.008,-.039)*time).rg-.5;
    rip+=.67*(texture(waves,q.yx*vec2(.148,.095)+vec2(.05,-.026)*time).gr-.5);
    rip+=.45*(texture(waves,q*vec2(.263,.511)+vec2(-.038,-.11)*time).rg-.5);
    float foam=0.,hull=0.;
    for(int i=0;i<wakeCount;i++){
        vec4 boat=vessels[i];vec2 offset=q-boat.xy;
        if(dot(offset,offset)>365.)continue;
        vec2 along=normalize(boat.zw);
        float x=dot(along,offset), z=abs(dot(vec2(-along.y,along.x),offset));
        float a=length(vec2(x*.34,z));
        hull=max(hull,1.-smoothstep(.75,2.1,a));
        float edge=abs(z-.83+min(x+1.,0.)*.204);
        float mask=sat((1.4-x)*.33)*sat((x+18.)*.06)*(1.-smoothstep(.05,.97,edge));
        foam+=mask*sat(.34+1.3*rip.x+1.27*rip.y+.31*cos(x*4.81-time*9.1+edge*3.));
        slope+=mask*(rip*.5+.048*sin(12.*edge+x+time));
    }
    slope=(slope*.42+rip*vec2(.365,.471)+swirl*.145)*(.98-.57*smoothstep(28.,163.,d));
    vec3 n=normalize(vec3(-slope.x,1.,-slope.y));
    vec3 r=reflect(-v,n);
    vec4 m=reflectionVP*vec4(P.x,0.,P.z,1.);
    vec2 tc=m.xy/m.w*.5+.5;
    vec4 disp=reflectionVP*vec4((r-reflect(-v,vec3(0,1,0)))*d,0.);
    vec2 warp=((m.xy+disp.xy)/max(.18,m.w+disp.w)-m.xy/m.w)*.5;
    warp*=mix(.302,.123,smoothstep(.12,.95,v.y));
    vec2 st=tc+clamp(warp,vec2(-.12,-.19),vec2(.12,.19));
    vec3 light=skyColour(vec3(r.x,abs(r.y),r.z));
    if(planar){
        vec2 edge=smoothstep(vec2(.0),vec2(.035),min(st,1.-st));
        light=mix(light,texture(mirrorTex,st).rgb,edge.x*edge.y);
    }
    float sh=shadow(P,vec3(0,1,0));
    float f=.032+.968*pow(1.-sat(dot(n,v)),4.84);
    f=mix(.041,.749,f);
    float tide=(.37+.63*sh)*(.98+.4*rip.x+dot(n,sunDir)*.098);
    vec3 body=vec3(.061,.067,.056)*tide;
    float flash=pow(sat(dot(sunDir,r)),440.);
    vec3 c=mix(body,light*(.784+.216*sh),f)*mix(1.,.48,hull)+lightColor*sh*flash*2.9;
    c+=foam*vec3(.255,.264,.237)*(.51+.49*sh);
    if(view==1)c=body;
    if(view==2)c=.5+n*.5;
    if(view==3)c=vec3(sh*.62);
    if(view==4)c=light;
    frag=vec4(view==0?haze(c,P):c,1.);
}
