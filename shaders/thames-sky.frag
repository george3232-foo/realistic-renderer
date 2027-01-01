in vec2 st;
out vec4 frag;
uniform mat4 unproject;
void main(){
    vec4 p=unproject*vec4(st*2.-1.,1.,1.);
    vec3 d=normalize(p.xyz/p.w-eye);
    frag=vec4(skyColour(d),1.);
}
