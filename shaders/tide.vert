layout(location=0) in vec3 position;
uniform mat4 model[48],vp;
uniform float time;
out vec3 P;
void main(){
    P=(model[gl_InstanceID]*vec4(position,1.)).xyz;
    vec2 q=P.xz;
    P.y=.069*sin(dot(q,vec2(.66,1.53))-3.45*time)+.034*sin(dot(q,vec2(2.16,-1.16))-4.36*time)+.023*sin(dot(q,vec2(-1.49,3.67))-5.3*time);
    // Fade displacement to a common plane at the fine/coarse grid boundary.
    P.y*=smoothstep(0.,8.,min(min(110.-q.x,q.x+66.),min(154.-q.y,q.y+110.)));
    gl_Position=vp*vec4(P,1.);
}
