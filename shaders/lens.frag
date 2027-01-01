// Linear, pre-display lens response. The same sensor data goes to PNG and EXR.
in vec2 st;
out vec4 frag;
uniform sampler2D opticalInput;
uniform vec2 reciprocal;
uniform int widePass;
vec3 tent(vec2 p, vec2 r) {
    return .25*(texture(opticalInput,p+vec2(r.x,r.y)).rgb+
                texture(opticalInput,p+vec2(-r.x,r.y)).rgb+
                texture(opticalInput,p+vec2(r.x,-r.y)).rgb+
                texture(opticalInput,p-vec2(r.x,r.y)).rgb);
}
#ifdef HALATION
void main() {
    // Quarter-sized separable PSF, preserving a little broad scatter even below the knee.
    vec2 delta=widePass==1 ? vec2(reciprocal.x,0.) : vec2(0.,reciprocal.y);
    vec3 sum=vec3(0.);
    float total=0.;
    for(int i=-6;i<=6;++i) {
        float w=exp(-.068*float(i*i));
        vec2 q=st+delta*float(i);
        vec3 src=widePass==1?tent(q,reciprocal*.25):texture(opticalInput,q).rgb;
        sum+=w*src;
        total+=w;
    }
    frag=vec4(sum/total,1.);
}
#else
uniform sampler2D haze;
void main() {
    vec2 radius=reciprocal*max(.59,1./(reciprocal.y*1140.));
    vec3 c=texture(opticalInput,st).rgb;
    // Central disk, shoulders and a weak wide lobe from lens and cover glass.
    vec3 inner=tent(st,radius*.79), outer=tent(st,radius*1.76);
    vec3 glow=texture(haze,st).rgb;
#ifdef THAMES
    vec3 response=.775*c+.149*inner+.042*outer+.034*glow;
#elif defined(PARIS)
    vec3 response=.865*c+.104*inner+.022*outer+.009*glow;
#else
    vec3 response=.492*c+.327*inner+.128*outer+.053*glow;
#endif
    // Small deterministic shot/read noise in linear light. Differencing two
    // independent uniform variates keeps the expectation at zero. Use a static
    // pattern so repeated captures of the same pose reproduce byte for byte.
    uvec2 pixel=uvec2(gl_FragCoord.xy);
    uint state=pixel.x*1597334677u ^ pixel.y*3812015801u;
    state^=state>>16u;state*=2246822519u;state^=state>>13u;state*=3266489917u;state^=state>>16u;
    float delta=(float(state & 65535u)-float(state>>16u))/65535.;
    float light=max(.0,dot(response,vec3(.213,.715,.072)));
#ifdef THAMES
    response=max(vec3(0.),response+delta*sqrt(.000004+.0002*light));
#elif defined(PARIS)
    response=max(vec3(0.),response+delta*sqrt(.000017+.00172*min(light,.61)));
#else
    response=max(vec3(0.),response+delta*sqrt(.000016+.000624*light));
#endif
    frag=vec4(response,1.);
}
#endif
