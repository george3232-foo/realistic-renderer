// Roof light transfer for the riad, in world metres. The bake supplies the direct
// sky integral and RGB irradiance from three diffuse reflections, divided by pi.
void illuminateRiad(vec3 color,vec3 n,vec3 normal,vec3 v,vec3 f0,vec3 kd,vec3 specWeight,float r,float occ,
                    out vec3 direct,out vec3 indirect) {
    vec4 radiance=lm.x>=0.?4.*texture(lightmap,lm):vec4(access,localLight);
    float skyForm=radiance.x;
    vec3 toRoof=vec3(.43,7.68,-.12)-P;
    vec3 l=normalize(toRoof);
    float height=smoothstep(2.3,7.4,P.y);
    float relief=clamp(dot(n-normal,l),-.61,.61);
    vec3 diffuse=color*kd*occ;
    // Diffuse energy retained after the finite bounce solve. Saturate the gain for surfaces
    // near the opening, where most secondary rays escape rather than reaching another wall.
    float signal=dot(radiance.yzw,vec3(.2126,.7152,.0722));
    vec3 ambient=radiance.yzw*vec3(3.12,3.21,3.4);
    float ao=clamp(signal*11.5,0.,1.);
    float recess=smoothstep(.03,1.35,max(abs(P.x)-2.01,abs(P.z)-2.19));
    float bouncedFill=mix(.067,.13,height)+.081*smoothstep(.3,3.9,P.y);
    ambient+=vec3(1.,.944,.921)*bouncedFill*(1.-recess*.72)*mix(.3,1.,ao);
    float sunExposure=mix(3.21,1.041,smoothstep(.7,6.23,P.y));
    vec3 daylight=vec3(1.,.991,1.045)*skyForm*sunExposure;
    float warm=height*max(0.,-normal.x);
    daylight*=mix(vec3(1.),vec3(.89,.843,.794),warm);
    float lift=smoothstep(4.01,5.39,P.y);
    ambient+=lift*vec3(.089,.087,.083)*(1.-recess*.73);
    // Soft interreflection from the facing white walls. Raise the light in the ornamental
    // recesses while preserving contrast close to the darker tiled plinths.
    float high=smoothstep(4.12,5.44,P.y);
    float plaster=smoothstep(.24,.68,color.r)*smoothstep(.24,.58,color.g);
    float upperWall=smoothstep(3.78,4.32,P.y)*(1.-smoothstep(5.23,5.90,P.y));
    float forward=smoothstep(-1.4,1.86,P.z);
    float side=smoothstep(.32,1.94,-P.x);
    float mass=1.-smoothstep(.80,1.95,P.x);
    vec3 limeBounce=vec3(1.,.974,.971)*(.709+.277*forward+.135*mass)+vec3(.219,.293,.344)*side;
    float overcast=plaster*high*(1.-.93*smoothstep(.79,.985,normal.y));
    ambient=mix(ambient,limeBounce,overcast*.599);
    daylight*=1.-overcast*.557;
    ambient+=plaster*upperWall*vec3(.025,.045,.047)*max(0.,1.-3.*signal);
    float portico=smoothstep(1.98,2.69,P.y)*(1.-smoothstep(3.19,3.67,P.y));
    ambient=mix(ambient,vec3(.318,.306,.301),portico*.367);
    daylight*=1.-portico*.71;
    float upperLanding=(1.-smoothstep(.005,.04,abs(P.y-3.447)))*max(normal.y,0.);
    ambient+=vec3(.024,.028,.037)*upperLanding;
    // Above the rear gallery, light reaching the underside is warmed by cedar.
    float curve=smoothstep(.85,1.6,-P.z)*smoothstep(4.97,5.74,P.y)*(1.-smoothstep(6.07,6.6,P.y));
    vec3 oak=mix(vec3(1.),vec3(.88,.846,.811),curve);
    ambient*=oak;daylight*=oak;
    ambient*=mix(vec3(1.),vec3(.968,.974,.935),smoothstep(2.01,2.37,-P.z)*high);
    // Under the rim the excess sky fill is absorbed by the vault.
    ambient*=1.-high*.108*max(0.,-normal.y);
    // Use the sky integral to modulate the diffuse fill in the upper wall recesses.
    float rear=smoothstep(2.20,2.42,-P.z);
    float eave=rear*smoothstep(5.03,5.94,P.y)*(1.-smoothstep(.016,.145,skyForm));
    ambient*=mix(vec3(1.),vec3(.66,.595,.536),eave);
    float overhead=high*(1.-rear)*smoothstep(.35,.8,normal.z);
    ambient+=overhead*vec3(.088,.08,.068);
    float intrados=(1.-smoothstep(-.55,-.03,normal.y))*high;
    ambient*=1.-intrados*.19;
    float incidence=clamp(1.+relief*1.7,.21,1.81);
    direct=diffuse*daylight*incidence;
    // Approximate the glossy reflection of the sky-lit opening in the local glaze.
    vec3 reflectedRay=reflect(-v,n);
    vec2 footprint=P.xz+reflectedRay.xz*(7.68-P.y)/max(.001,reflectedRay.y)+vec2(0.,.06);
    float edge=max(abs(footprint.x)-2.04,abs(footprint.y)-2.14);
    float spread=.08+length(toRoof)*r*r*.78;
    float aperture=(1.-smoothstep(-spread,spread,edge))*smoothstep(.01,.36,reflectedRay.y);
    vec3 reflectedLight=ambient*.79+daylight*.31+vec3(.781,.913,1.23)*aperture*
                          mix(2.04,.12,r)*clamp(10.*skyForm,0.,1.);
    // Local HDR probe, projected onto the box of walls around the viewer. The roof
    // opening remains a separate broad specular source from the sky integral.
    if(!probeCapture){
        vec3 safeRay=mix(vec3(-1.),vec3(1.),step(vec3(0.),reflectedRay))*max(abs(reflectedRay),vec3(.0001));
        vec3 limits=mix(vec3(-2.37,-.04,-2.55),vec3(2.37,7.66,2.55),step(vec3(0.),safeRay));
        vec3 distanceToBox=(limits-P)/safeRay;
        float hit=max(0.,min(min(distanceToBox.x,distanceToBox.y),distanceToBox.z));
        vec3 insideDir=hit>0.?P+safeRay*hit-vec3(0.,1.36,0.):reflectedRay;
        vec3 env=textureLod(environment,insideDir,clamp(r*r*7.+.35,0.,7.)).rgb;
        float gloss=1.-smoothstep(.25,.78,r);
        reflectedLight=mix(reflectedLight,env*vec3(1.12,1.12,1.18),.77*gloss);
    }
    indirect=ambient*diffuse*(1.+relief*.862)+reflectedLight*specWeight*occ;
    // At grazing angles a clear coat also reflects light from the pale open gallery.
    float ground=(1.-smoothstep(.01,.15,P.y))*max(0.,normal.y);
    float wing=smoothstep(1.3,1.86,max(abs(P.x),abs(P.z)*.715));
    ground*=1.-smoothstep(2.04,2.60,max(abs(P.z),abs(P.x)));
    indirect+=ground*wing*(diffuse*vec3(.365,.311,.283)+vec3(.003,.003,.004));
    // The underside of the open arcade admits little direct zenith light.
    float reveal=smoothstep(2.09,2.717,-P.z)*smoothstep(.71,1.16,abs(P.x));
    indirect*=1.-reveal*(1.-smoothstep(.4,1.91,P.y))*.81;
    // Low-frequency sky reflected in polished tiles and gilded inlay along the lower arcade.
    float polish=pow(1.-r,4.);
    float varnish=smoothstep(.2,1.,normal.y)*(1.-smoothstep(.56,.95,P.y));
    indirect+=vec3(.102,.138,.222)*polish*varnish*max(0.,reflectedRay.y)*aperture*min(1.,skyForm*9.);
    // Diffuse reflection off the unglazed plaster of the loggia.
    float wall=smoothstep(.58,.89,abs(normal.x))*smoothstep(.71,1.56,P.y)*(1.-smoothstep(3.42,3.95,P.y));
    indirect+=wall*diffuse*vec3(.078,.074,.071);
    // Two gallery lanterns, the bright sconce in the right reveal and warm light
    // from the room beyond the far portal. Smooth finite source radii avoid singularities.
    const vec3 lamps[4]=vec3[4](vec3(-1.756,5.269,-1.893),vec3(1.495,5.45,-1.988),
                                vec3(1.688,1.881,-2.097),vec3(-.29,.71,-2.877));
    const float powers[4]=float[4](.021,.024,.495,.234);
    for(int i=0;i<4;i++) {
        vec3 d=lamps[i]-P;
        float d2=max(.00001,dot(d,d));
        if(d2>2.56)continue;
        vec3 wi=d*inversesqrt(d2);
        float falloff=max(0.,1.-d2/2.56);
        vec3 energy=vec3(1.,.53,.199)*powers[i]*falloff*falloff/(.007+d2);
        float ndl=max(0.,dot(wi,n));
        float spec=pow(max(0.,dot(n,normalize(wi+v))),mix(124.,9.,r));
        direct+=energy*(diffuse*(ndl+.095)+f0*spec*2.)*mix(.55,1.,smoothstep(0.,.12,ambient.g));
    }
}
