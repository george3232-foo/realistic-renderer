// Diffuse overcast street profile. The vertex stream contains cosine-weighted
// local exposure to the sky. Scale the wider canyon fill by receiver altitude.
in vec3 P,N;
in vec2 uv,lm;
in vec4 vc;
in float access;
uniform sampler2D lightmap;
uniform bool hasBake;
out vec4 frag;
uniform sampler2D albedo;
uniform vec3 eye;
uniform vec4 base,properties;
uniform float cutoff;
uniform int family,view;
float unitHash(vec2 p){
    vec3 a=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));
    a+=dot(a,a.yzx+31.32);
    return fract((a.x+a.y)*a.z);
}
float joint(float x,float width){
    float aa=clamp(fwidth(x)*.68,.0001,.35);
    return (1.-smoothstep(width-aa,width+aa,abs(fract(x+.5)-.5)))*min(1.,width*2./aa);
}
vec3 glazing(vec3 v,vec3 n){
    // Analytic reflection of the opposing window rhythm; a shallow curtain
    // behind the glass keeps the bays from reading as uniform black holes.
    vec3 r=reflect(-v,n);
    vec3 h=P+r*(15./max(.28,abs(dot(r,n))));
    vec2 grid=vec2(dot(h.xz,vec2(n.z,-n.x))*.327,h.y*.276);
    float open=smoothstep(19.,25.,h.y);
    vec2 span=abs(fract(grid)-.5);
    float window=(1.-smoothstep(.19,.28,span.x))*(1.-smoothstep(.27,.38,span.y));
    vec3 other=mix(vec3(.25,.195,.169)*(1.-.8*window),vec3(1.15,1.14,1.28),open);
    float reflectance=.055+.62*pow(1.-abs(dot(v,n)),4.);
    float wave=.795+.205*sin(uv.x*72.+sin(uv.x*27.));
    return .019+vc.rgb*vec3(.91,.81,.79)*wave+other*reflectance*(.15+.98*vc.g);
}
void main(){
    vec4 tex=texture(albedo,uv,-.65);
#ifdef MASKED
    if(tex.a*base.a*vc.a<cutoff)discard;
#endif
    vec3 v=normalize(eye-P),n=normalize(N)*(gl_FrontFacing?1.:-1.);
    vec3 pigment=base.rgb*vc.rgb*tex.rgb;
    float rough=properties.x;
    // The long facades bound a narrower strip of sky at street level. The
    // east elevation sits behind deep projecting cornices. Resolve this broad
    // obstruction separately from the six metre contact bake.
    float height=smoothstep(.5,18.,P.y);
    float street=1.-smoothstep(132.,146.,-P.z);
    float east=street*smoothstep(-1.,2.,P.x+.126*P.z);
    float sky=.8+.58*n.y+.22*n.x+.18*n.z+.21*height;
    float visible=hasBake && lm.x>=0.?texture(lightmap,lm).r:access;
    float local=.019+1.34*pow(visible,1.36);
    float occlusion=.15+.85*visible;
    float skylight=mix(1.,.43+.57*smoothstep(.075,.69,height),street);
    vec3 ambient=vec3(.119,.081,.061)*(.755+.24*max(-n.y,0.))*occlusion;
    vec3 irradiance=(max(sky,.08)*local*vec3(1.03,.958,.916)+ambient)*skylight;
    irradiance*=mix(1.,.267+1.46*max(-n.x,0.),east);
    float rim=pow(1.-clamp(dot(n,v),0.,1.),4.);
    vec3 specular=vec3(.01,.009,.011)*(.17+rim)*occlusion;
    if(family==1 || family==2){
        vec2 a=vec2(P.x+P.z*.947,P.y);
        float dust=texture(albedo,a*vec2(.188,.082),-.4).r;
        float strata=texture(albedo,a*vec2(.613,.082)).r;
        float wash=smoothstep(.37,.81,dust)*smoothstep(.21,.83,strata);
        pigment*=mix(vec3(.61,.454,.37),vec3(1.098,1.05,1.045),wash);
        pigment*=mix(vec3(.72,.61,.53),vec3(1.,1.,1.),smoothstep(.13,.65,visible));
        if(family==2 && abs(n.y)<.3){
            float row=P.y/.503;
            float u=(P.x*n.z-P.z*n.x)/1.4+.46*floor(row);
            float seam=max(joint(row,.021),.6*joint(u,.006));
            pigment*=1.-.79*seam+.17*joint(row-.034,.024);
            pigment*=.928+.115*unitHash(floor(vec2(u,row)));
        }
    } else if(family==4){
        vec2 q=uv*vec2(3.5,6.);q.x+=.5*mod(floor(q.y),2.);
        pigment*=(.67+.6*unitHash(floor(q)))*(1.-.4*joint(q.x,.018)-.58*joint(q.y,.042)+.24*joint(q.y-.1,.04));
        specular+=.022*max(0.,n.y);
    } else if(family==5){
        pigment*=1.-.5*joint(uv.x*1.88,.025)+.33*joint(uv.x*1.88-.04,.02);
    } else if(family==6){
        // Sparse warm paint and cool structural shadow on the crossed members.
        // Evaluate in object space (all tower instances are stationary).
        vec2 steel=vec2(P.x*.432+P.z*.631,P.y*.59);
        float wear=unitHash(floor(steel));
        float core=1.-smoothstep(2.5,8.,length(P.xz-vec2(14.85,-780.)));
        float patina=smoothstep(.1,.98,wear);
        pigment*=mix(vec3(.41,.45,.59),vec3(1.53,1.37,1.01),patina)*(1.-.39*core);
        irradiance=vec3(max(.065,.55+.46*n.y+.46*n.x+.68*max(n.z,0.)))*vec3(1.11,1.05,1.46);
        specular+=vec3(.055,.044,.036)*rim;
    } else if(family==7 || family==13){
        irradiance=.53+.32*irradiance;
        specular=vec3(.011,.013,.012)*(.53+rim+max(n.y,0.));
    } else if(family==8){
        float freq=uv.y*22.;
        pigment*=.85+.31*sin(freq*6.283)*max(0.,1.-fwidth(freq));
        pigment*=vec3(1.06,1.06,1.15);
    } else if(family==9){
        irradiance=vec3(.33+.36*height+.51*abs(n.y));
    }
    // Dense mouldings pick up warm bounce from adjacent limestone. The bevel
    // edge and oxidised line of the zinc sheet respond differently from slate.
    if(family==1 || family==2){
        float film=texture(albedo,vec2(P.z*.77+P.x*.47,P.y*.149)).r;
        float wet=smoothstep(.57,.83,film);
        pigment*=.76+.29*wet;
        if(family==1)irradiance+=vec3(.062,.049,.035)*(1.-east);
    }
    vec3 c=pigment*irradiance+specular+vec3(.027,.022,.023);
    if(family==3)c=glazing(v,n)*skylight;
    if(family==3 && vc.r>.8)c+=vc.rgb*vec3(.52,.344,.16);
    if(family==12)c=tex.rgb*vec3(1.07,.96,.82);
    if(family==1 || family==2 || family==8){
        c*=1.+.57*smoothstep(117.,134.,-P.z)-.59*smoothstep(146.,169.,-P.z);
    }
    if(family==4 || family==5){
        // Only exposed roofing reflects the sky. Below a cornice, the backing
        // and the underside of the drip edge see warm reflected masonry.
        float open=smoothstep(-.11,.61,n.y)*visible;
        c+=mix(vec3(.026,.02,.016),vec3(.062,.078,.114),open)*(.3+visible);
    }
    // Pale ashlar corners and enamelled pipes catch the unobstructed
    // part of the dome. Specular is broad except on the rainwater pipe.
    if(family==14){
        float fresnel=pow(1.-clamp(dot(n,v),0.,1.),3.);
        vec3 r=reflect(-v,n);
        float sheen=smoothstep(-.58,.15,-r.x);
        float enamel=smoothstep(.13,.64,abs(n.z))*(1.-abs(n.y));
        vec3 finish=mix(pigment,base.rgb*vc.rgb,enamel*.78);
        c=finish*(.26+visible*.91+sheen*.29+enamel*.365)+vec3(.029,.022,.017)+.083*fresnel;
    }
    if (family==11){
        vec2 xz=P.xz;
        float grit=texture(albedo,xz*.134).r-.667;
        vec2 streetCoord=vec2(P.x+.129*P.z,P.z);
        float gutter=min(1.72-streetCoord.x,16.15+streetCoord.x);
        float lane=smoothstep(2.,3.86,gutter);
        c*=vec3(.95,.988,1.06)*(.57+.32*lane+.66*grit);
    }
    float d=distance(P,eye);
    // A cold veil at the tower, far less forward scatter between the blocks.
    float haze=.000033*min(210.,d)+.000059*max(0.,d-210.);
    c=mix(c,vec3(1.07,.912,1.154),1.-exp(-haze));
    if(view==1)c=pigment;else if(view==2)c=.5+.5*n;else if(view==3)c=.5+.5*n;
    else if(view==4)c=vec3(rough);else if(view==5)c=vec3(properties.y);
    else if(view==6)c=vec3(sky*local);else if(view==7)c=ambient;
    else if(view==8)c=vec3(visible);else if(view==9)c=vec3(any(greaterThan(c,vec3(1.))));
    frag=vec4(c,1.);
}
