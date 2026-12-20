#version 330
// Approximate a limited amount of optical diffusion in radiance space.
// Emissive energy alone contributes to the surrounding halo.
in vec2 uv;
out vec4 bright;
uniform sampler2D negative;
const vec3 Y=vec3(.2126,.7152,.0722);
void main(){
    vec3 c=texture(negative,uv).rgb;
    vec3 l=pow(max(c,0.),vec3(2.25));
    float hot=smoothstep(.32,.94,max(max(c.r,c.g),c.b));
    bright=vec4(l*hot*hot,smoothstep(.40,.95,dot(l,Y)));
}
