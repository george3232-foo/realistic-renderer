in vec2 st;out vec4 frag;
uniform sampler2D hdr;
uniform float exposure;
uniform bool manual,bypass;
vec3 neutral(vec3 v){
    float x=min(v.r,min(v.g,v.b));v-=x<.08?x-6.25*x*x:.04;
    float peak=max(v.r,max(v.g,v.b));
    if(peak>=.76){float q=1.-.0576/(peak-.52);v=mix(v*(q/peak),vec3(q),1.-1./(1.+.15*(peak-q)));}return v;
}
void main(){vec3 c=max(texture(hdr,st).rgb*exposure,vec3(0));if(!bypass)c=neutral(c);
    if(manual)c=mix(1.055*pow(max(c,vec3(0)),vec3(1./2.4))-.055,12.92*c,lessThanEqual(c,vec3(.0031308)));
    // Round explicitly before fixed-point conversion to avoid driver-dependent truncation.
    if(manual)c=floor(c*255.+.5)/255.;
    frag=vec4(c,1.);
}