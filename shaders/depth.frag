#ifdef MASKED
in vec2 uv;
uniform sampler2D albedo;
uniform vec4 base;
uniform float cutoff;
#endif
void main(){
#ifdef MASKED
    if(texture(albedo,uv).a*base.a<cutoff)discard;
#endif
}