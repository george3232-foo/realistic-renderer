in vec2 st;out vec4 frag;uniform mat4 unproject;uniform vec3 eye;
void main(){vec4 p=unproject*vec4(st*2.-1.,1.,1.);vec3 v=normalize(p.xyz/p.w-eye);
    float angle=clamp(dot(v,vec3(.48,.8,.36)),0.,1.);
    vec3 c=mix(vec3(1.12,1.24,1.34),vec3(.158,.382,.772),pow(max(0.,v.y),.39));
    frag=vec4(c+vec3(.63,.55,.42)*pow(angle,12.),1.);
}