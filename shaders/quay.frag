in vec3 P,N;
in vec4 vc;
in vec2 uv,lm;
out vec4 frag;
uniform int family,reflection;
uniform sampler2D albedo;
// Returns block variation, mortar and a soft highlight on the dressed upper edge.
vec3 course(vec2 q,float offset){
    q.x+=mod(floor(q.y),2.)*offset;
    vec2 fp=max(fwidth(q),vec2(.001));
    vec2 f=fract(q);vec2 d=min(f,1.-f);
    vec2 seam=1.-smoothstep(vec2(.002),vec2(.012,.022)+fp*.46,d);
    float line=max(seam.x,seam.y)*(1.-smoothstep(.08,.53,max(fp.x,fp.y)));
    float rim=(1.-smoothstep(.012,.058+fp.y,f.y))*(1.-smoothstep(.01,.16,fp.y));
    return vec3(rand2(floor(q))-.5,line,rim);
}
void main(){
    vec3 n=normalize(N);
    if(!gl_FrontFacing)n=-n;
    vec3 v=normalize(eye-P);
    float d=length(eye-P);
    vec3 c=vc.rgb;
    vec2 p=abs(n.y)>.73?P.xz:vec2(abs(n.z)>.62?P.x:P.z,P.y);
    vec2 u=(family==6||family==12||family==14||family==11||family==10)?uv:p;
    vec3 spec=vec3(0.);
    vec3 fleck=texture(albedo,u*.282).rgb-.482;
    vec3 grit=texture(albedo,u*.0781).rgb-.482;
    vec3 rain=texture(albedo,u*vec2(.216,.028)).rgb-.482;
    float under=0.;float ao=1.;float wet=0.;
    bool old=family==2||family==4;
    bool vault=family==3||family==4;
    if(family<=5||family==16||family==17||family==18||family==19){
        vec2 courseUV=p/vec2(1.71,.719);
        if(family==17)courseUV=p/vec2(1.28,.48);
        if(old)courseUV=p/vec2(1.24,.592);
        if(family==16)courseUV=p/vec2(1.25,1.51);
        if(vault)courseUV=uv;
        vec3 b=course(courseUV,0.5);
        float grain=.43*fleck.x+.39*fleck.b+.23*grit.y;
        float blot=grit.z*.34+grit.g*.32+rain.g*.24;
        float stains=smoothstep(.041,.53,max(0.,-.81*rain.z-.42*rain.y-grit.g*.4));
        float age=old?1.:.35;
        if(family==19){b*=0.;age=.57;}
        c*=max(.21,1.+b.x*(.101+.176*age)-b.y*(.38+.14*age)+b.z*.18+grain+blot*(.53+age)-age*stains*.65);
        c*=mix(vec3(1.),vec3(1.06,1.,.79),age*sat(.55-2.*grit.b));
        float waterline=1.8+.77*grit.y+.91*rain.z+.3*fleck.g;
        wet=(1.-smoothstep(.54,waterline+.52,P.y))*step(P.y,3.5);
        c=mix(c,c*vec3(.21,.235,.149)*max(.32,.68+1.42*fleck.z),wet);
        c+=vec3(.013,.017,.016)*wet;
        ao*=.94+.06*sat(P.y*.68);
        if(vault){
            under=1.-smoothstep(.24,.53,abs(lm.x-.5));
            ao*=1.-.34*under;
            c*=mix(vec3(1.),vec3(.77,.817,.84),under);
            if(old)c*=.96+.83*grit.g+.77*rain.z+.54*fleck.g;
        }else if(family==1||family==2)ao*=.74+.26*smoothstep(.0,1.07,abs(P.y-(old?10.8:13.95)));
        if(family==17)ao*=.82;
        if(family==18)ao*=.88;
    }else if(family==7){
        vec3 b=course(p*vec2(3.79,11.4),.5);
        c=mix(c,vec3(.34,.31,.269),.44*b.y);
        c=mix(c,vec3(dot(c,vec3(.27,.62,.11))),.29)*.855;
        c*=max(.27,.945+.37*b.x+fleck.x*.5+fleck.y*.49+rain.z*.53+grit.y*.31);
        ao*=.73+.27*smoothstep(4.5,15.5,P.y);
    }else if(family==6||family==12){
        vec3 sap=texture(albedo,u*vec2(.088,.92)).rgb-.482;
        c*=max(.31,.966+sap.y*.63+sap.z*.69+grit.y*.32+fleck.x*.337);
        if(family==12)c*=mix(.33,1.,smoothstep(.03,.296,P.y));
        wet=1.-smoothstep(.29,1.32,P.y);
    }else if(family==8){
        vec3 r=reflect(-v,n);
        float h=smoothstep(-.31,.34,r.y);
        spec=mix(vec3(.012,.013,.018),vec3(.125,.173,.204),h)*(.71+.49*grit.z);
        spec+=.088*pow(1.-max(dot(n,v),0.),3.);
        vec2 fw=min(vec2(.125),fwidth(uv));
        if(abs(n.y)<.02 && max(uv.x,uv.y)<=1.001){
            vec2 w=vec2(3.,4.);vec2 f=abs(fract(uv*w+.5)-.5)/w;

            vec2 thin=1.-smoothstep(vec2(.0035),vec2(.017)+fw*.41,f);
            vec2 border=1.-smoothstep(vec2(.025,.02),vec2(.06,.04)+fw*.42,min(uv,1.-uv));
            float rail=max(max(border.x,border.y),max(thin.x,thin.y)*.78);
            float glass=rand2(floor(uv*w)+floor(P.xz));
            c=mix(c,vec3(.52,.451,.345),rail);
            spec*=(.24+.52*glass)*(1.-rail);
        }
    }else if(family==9){
        vec3 b=course(p*vec2(2.8,5.2),.49);
        c*=max(.48,1.+.3*b.x-.46*b.y+.52*fleck.g+.36*rain.z);
        spec+=vec3(.014,.019,.028)*max(n.y,0.);
    }else if(family==13){
        vec3 lettering=texture(albedo,uv).rgb;
        float dirt=rand2(floor(uv*442.));
        float edge=smoothstep(.0,.021,min(min(uv.x,1.-uv.x),min(uv.y,1.-uv.y)));
        float mottling=rand2(floor(uv*51.))*.074+rand2(floor(uv*171.))*.088;
        c*=lettering*(.61+.32*dirt+mottling)*(.81+.19*edge);
    }else if(family==14){
        c*=.93+.27*grit.g+.26*fleck.g;
        c*=1.-.19*(1.-smoothstep(.001,.024+fwidth(u.x),abs(fract(u.x)-.5)));
    }else c*=1.+fleck.b*.32;
    float lit=shadow(P,n);
    float nd=max(dot(n,sunDir),0.);
    if(family==14)nd=.18+.71*abs(dot(n,sunDir));
    vec3 ambient=mix(vec3(.126,.134,.151),vec3(.351,.391,.444),n.y*.5+.5);
    ambient*=ao;
    if(vault)ambient*=.54;
    if(family==2||family==5||family==17||family==1){
        float contact=1.-smoothstep(.1,2.88,P.y+.52*rain.b+.46*grit.b);
        c*=mix(vec3(1.),vec3(.41,.48,.351),contact);
        if(family==2||family==1){
            float dark=sat(-1.31*rain.b-.79*grit.b);
            c*=(1.-dark*.72)*(.96+.23*fleck.x+.19*grit.g);
        }
    }
    vec3 direct=lightColor*nd*lit;
    if(vault||family==13){
        vec2 q=vec2(P.x+.4*P.y,P.z)*.138;
        float focus=texture(albedo,q+vec2(time*.063,0.)).g+texture(albedo,q.yx*.55-time*.035).g;
        ambient+=vec3(.084,.079,.058)*(.59+1.78*smoothstep(.82,1.43,focus))*(old?1.34:.35);
    }
    if(family==10||family==15||wet>0.){
        float edge=pow(1.-sat(dot(n,v)),4.);
        spec+=(.039*edge+.34*pow(sat(dot(n,normalize(v+sunDir))),58.)*lit)*(.35+wet);
    }
    if(family==13)ambient*=1.17;
    if(family==6)c*=.822;
    if(family==14)c*=.78;
    if(family==8)spec*=.66;
    if(family==11)c*=.86;
    if(family==3)ambient*=vec3(.63,.79,.98);
    vec3 energy=c*(direct+ambient)+spec+vec3(.006,.007,.012);
    if(view==1)energy=c;
    if(view==2)energy=n*.5+.5;
    if(view==3)energy=vec3(lit*.57);
    if(view==4)energy=vec3(ao*.52);
    frag=vec4(view==0?haze(energy,P):energy,1.);
}
