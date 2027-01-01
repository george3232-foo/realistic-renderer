in vec3 P,N;in vec4 T,vc;in vec2 uv,lm;in float access;in vec3 localLight;
out vec4 frag;
uniform sampler2D albedo,metalRough,detail,occlusion,emissive,lightmap,brdf;
uniform samplerCube environment;
uniform sampler2D fixedDepth,movingDepth,farDepth;
uniform mat4 lightNear,lightFar;
uniform vec3 eye,emission;
uniform vec4 base,properties;
uniform float cutoff;
uniform bool beacon,noShadow,probeCapture,vertexOnly,hasBake,isCourt;
uniform int view;
const float pi=3.14159265;
const vec3 sun=vec3(.48,.8,.36),sunlight=vec3(4.,3.7,3.3),sky=vec3(.16,.21,.30);
float shadow(vec3 p,vec3 n){
    if(noShadow)return 1.;
    float slope=1.-max(0.,dot(n,sun));
    vec3 v=(lightNear*vec4(p+n*(.011+.024*slope)+sun*.009,1.)).xyz*.5+.5;
    float rim=max(abs(v.x-.5),abs(v.y-.5));float farLight=1.;
    if(rim>.469){vec3 w=(lightFar*vec4(p+n*.092+sun*.045,1.)).xyz*.5+.5;
        farLight=step(w.z,texture(farDepth,w.xy).r);if(rim>.496)return farLight;}
    vec2 cell=v.xy*1024.-.5,frac=fract(cell);ivec2 q=ivec2(floor(cell));
    vec4 depths;
    for(int i=0;i<4;i++){
        ivec2 c=q+ivec2(i&1,i>>1);
        depths[i]=min(texelFetch(fixedDepth,c,0).r,texelFetch(movingDepth,c,0).r);
    }
    vec4 samples=step(vec4(v.z),depths);
    float nearLight=mix(mix(samples.x,samples.y,frac.x),mix(samples.z,samples.w,frac.x),frac.y);
    return mix(nearLight,farLight,smoothstep(.469,.496,rim));
}
vec3 reflected(vec3 ray,float rough){
    if(probeCapture)return sky;
    if(!isCourt){float horizon=smoothstep(-.04,.04,ray.y);return mix(vec3(.055),sky*2.6,horizon)+vec3(1.4)*smoothstep(.96,1.,dot(ray,normalize(vec3(-1.,1.,.4))));}
    vec3 dist=(mix(vec3(-11.7,-.5,-7.67),vec3(11.7,5.6,7.9),step(vec3(0.),ray))-P)/ray;
    float t=max(0.,min(min(dist.x,dist.y),dist.z));
    return textureLod(environment,P+ray*t-vec3(0.,.36,0.),rough*7.).rgb;
}
#ifdef RIAD
void illuminateRiad(vec3 albedoValue,vec3 n,vec3 normal,vec3 v,vec3 f0,vec3 kd,vec3 specWeight,float r,float occ,
                    out vec3 direct,out vec3 indirect);
#endif
void main(){
#ifdef RIAD
    // Finer mip selection for the tesserae and incised plaster. Jittered accumulation
    // supplies several spatial samples across the texel footprint for a still.
    const float lodShift=-1.06;
    vec4 a=texture(albedo,uv,lodShift)*base*vc;
#else
    const float lodShift=0.;
    vec4 a=texture(albedo,uv)*base*vc;
#endif
#ifdef MASKED
    if(a.a<cutoff)discard;
#endif
    vec3 normal=normalize(N);vec3 tanX=normalize(T.xyz-dot(T.xyz,normal)*normal);
    vec3 nts=texture(detail,uv,lodShift).xyz*2.-1.;nts.xy*=properties.z;
    vec3 n=normalize(mat3(tanX,cross(normal,tanX)*T.w,normal)*nts);
    if(!gl_FrontFacing){n=-n;normal=-normal;}
    vec2 mr=texture(metalRough,uv).gb*properties.xy;float r=clamp(mr.x,.05,1.),m=mr.y;
    float occ=mix(1.,texture(occlusion,uv,lodShift).r,properties.w);
    vec3 v=normalize(eye-P),h=normalize(sun+v+vec3(.000001));
    float nl=max(0.,dot(n,sun)),nv=max(.0001,dot(n,v)),nh=max(0.,dot(n,h)),vh=clamp(dot(v,h),0.,1.);
    vec3 f0=mix(vec3(.04),a.rgb,m),f=f0+(1.-f0)*pow(1.-vh,5.);
    float alpha=max(r*r,.0025),a2=alpha*alpha;
    float d=nh*nh*(a2-1.)+1.;float D=a2/max(pi*d*d,1e-10);
    float G=.5/max(nl*sqrt(nv*nv*(1.-a2)+a2)+nv*sqrt(nl*nl*(1.-a2)+a2),.00001);
#ifdef RIAD
    float visibility=(lm.x>=0.?texture(lightmap,lm).r*4.:access);
    vec3 direct,indirect;
#else
    float visibility=shadow(P,normal);
    vec3 direct=((1.-f)*(1.-m)*a.rgb/pi+D*G*f)*sunlight*nl*visibility;
    if(isCourt && P.z < -4.2 && P.z > -8.42 && abs(P.x)<4.2){
        for(int i=0;i<2;i++){
            vec3 toLamp=vec3(i==0?-1.51:1.51,1.94,-7.19)-P;
            float d2=dot(toLamp,toLamp);vec3 dir=toLamp*inversesqrt(max(.001,d2));
            float fade=max(0.,1.-d2/8.41);vec3 flux=vec3(1.47,.745,.28)*fade*fade/(.23+d2);
            float ndl=max(dot(dir,n),0.);
            vec3 halfVec=normalize(v+dir);float spec=pow(max(dot(halfVec,n),0.),mix(82.,7.,r));
            direct+=flux*ndl*((1.-m)*a.rgb/pi+spec*f0*1.5);
        }
    }
    // Under a uniform sky the sole nonzero SH coefficient is the constant term.
    vec3 irr=sky;
    if(isCourt&&hasBake){
        irr=lm.x>=0.?4.*texture(lightmap,lm).rgb:mix(localLight,sky,.32)*(.90+.20*n.y);
        irr+=vec3(.064,.046,.031)*smoothstep(4.1,6.,-P.z)*(1.-smoothstep(7.8,8.6,-P.z));
        if(vertexOnly)irr=sky*access;
    }
#ifdef MASKED
    direct+=a.rgb*.22*max(0.,dot(-n,sun))*visibility;irr=max(irr,sky*.79);
#endif
    vec3 refl=reflected(reflect(-v,n),r);
#endif
    vec2 ab=texture(brdf,vec2(nv,r)).rg;
    // Reserve the view-dependent GGX directional albedo before diffuse reflection.
    vec3 specWeight=f0*ab.x+ab.y;
    vec3 kd=(1.-specWeight)*(1.-m);
    #ifndef RIAD
    vec3 indirect=(a.rgb*kd*irr+refl*specWeight)*occ;
#else
    illuminateRiad(a.rgb,n,normal,v,f0,kd,specWeight,r,occ,direct,indirect);
    if(emission.r>0.)direct+=emission*vec3(14.,8.2,5.71);
#endif
    vec3 result=direct+indirect+emission*texture(emissive,uv).rgb;
    float fog=isCourt?1.-exp(-.0028*length(eye-P)):0.;result=mix(result,vec3(.53,.64,.78),fog);
    if(view==1)result=a.rgb;else if(view==2)result=.5+.5*normal;else if(view==3)result=.5+.5*n;
    else if(view==4)result=vec3(r);else if(view==5)result=vec3(m);else if(view==6)result=direct;
    else if(view==7)result=indirect;else if(view==8)result=vec3(visibility);else if(view==9)result=vec3(any(greaterThan(result,vec3(1.))));
    else if(view==10)result=a.rgb/pi*pi+emission;
    else if(view==11)result=a.rgb*kd+specWeight;
    if(beacon && abs(P.x)<.82 && P.z< -4.15 && P.z> -4.57 && P.y>3.58 && P.y<4.02)result=vec3(26.,.002,.002);
#ifdef TRANSLUCENT
    frag=vec4(result*a.a,a.a);
#else
    frag=vec4(result,1.);
#endif
}