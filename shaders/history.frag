in vec2 st;out vec4 frag;uniform sampler2D sampleTex,previous;uniform float weight;
void main(){ivec2 p=ivec2(gl_FragCoord.xy);vec3 c=texelFetch(sampleTex,p,0).rgb;
    if(weight<1.){vec3 a=texelFetch(previous,p,0).rgb;c=a+(c-a)*weight;}frag=vec4(c,1.);}