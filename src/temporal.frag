#version 330
// Motion-aligned luma/chroma filtering. Discard mismatches at disocclusions.
in vec2 uv;
out vec4 frag;
uniform sampler2D here,prev,nextFrame;
uniform isampler2D displacements;
uniform int shot;
const vec3 Y=vec3(.2126,.7152,.0722);
const vec2 pix=1./vec2(2200.,942.);
vec4 flow(vec2 st){
    vec2 p=st*vec2(1100.,471.)-.5, f=fract(p);
    ivec2 base=ivec2(floor(p));
    ivec2 limit=ivec2(1099,470);
    vec4 a=vec4(texelFetch(displacements,clamp(base,ivec2(0),limit),0));
    vec4 b=vec4(texelFetch(displacements,clamp(base+ivec2(1,0),ivec2(0),limit),0));
    vec4 c=vec4(texelFetch(displacements,clamp(base+ivec2(0,1),ivec2(0),limit),0));
    vec4 d=vec4(texelFetch(displacements,clamp(base+ivec2(1),ivec2(0),limit),0));
    return mix(mix(a,b,f.x),mix(c,d,f.x),f.y)/32.;
}
float weight(vec3 dv){
    float l=dot(dv,Y);
    return exp(-l*l*1300.-dot(dv,dv)*108.);
}
void main(){
    vec3 src=texture(here,uv).rgb;
    vec4 f=flow(uv);
    vec3 a=texture(nextFrame,uv+f.xy*pix).rgb;
    vec3 b=texture(prev,uv+f.zw*pix).rgb;
    float w1=weight(a-src),w2=weight(b-src);
    vec3 delta=((a-src)*w1+(b-src)*w2)/(1.+w1+w2);
    float y=dot(src,Y),da=dot(delta,Y);
    float shadow=1.-smoothstep(.04,.48,y);
    vec3 c=src+(.21+.35*shadow)*da+(.73+.25*shadow)*(delta-da);
    // Bounded shutter integration. Give the fastest dust and fabric a short trail.
    vec2 vel=.5*(f.xy-f.zw);
    float aperture=shot==2?.185:(shot==3?.115:.175);
    float reach=min(2.9,length(vel)*aperture*.5);
    float stable=1.-smoothstep(1.,8.,length(f.xy+f.zw));
    if(reach>.23){
        vec2 dt=vel*(reach/length(vel))*pix;
        vec3 taps=vec3(0.);
        for(int k=1;k<=4;k++){
            vec2 v=dt*(float(k)-.5)*.25;
            taps+=texture(here,uv+v).rgb+texture(here,uv-v).rgb;
        }
        c+=stable*.79*(.125*taps-src);
    }
    frag=vec4(clamp(c,0.,1.),1.);
}
