#version 330
in vec2 uv;
out uvec4 film;
uniform sampler2D negative,light;
uniform int shot;
uniform float frame, optics;
const vec2 sourceSize=vec2(2200.,942.);
const vec2 px=1./sourceSize;
const vec3 Y=vec3(.2126,.7152,.0722);
float sq(float a){return a*a;}
float random(vec2 x){
    vec3 p=fract(vec3(x.xyx)*vec3(.1031,.1030,.0973)+frame*vec3(.0771,.0397,.0673));
    p+=dot(p,p.yzx+33.33);
    return fract((p.x+p.y)*p.z)-.5;
}
float organic(vec2 p){
    vec2 t=floor(p),a=fract(p);a=a*a*(3.-2.*a);
    return mix(mix(random(t),random(t+vec2(1,0)),a.x),
               mix(random(t+vec2(0,1)),random(t+1.),a.x),a.y);
}
// Cubic reconstruction with a clamped negative lobe.
vec3 sampleNegative(vec2 st){
    vec2 grid=st*sourceSize-.5;
    vec2 i=floor(grid),t=fract(grid);
    vec2 a=-.5*t*(1.-t)*(1.-t),d=-.5*t*t*(1.-t);
    vec2 b=1.+t*t*(1.5*t-2.5),c=t*(.5+t*(2.-1.5*t)),m=b+c;
    vec2 l=(i-.5)*px,r=l+3.*px,k=(i+.5+c/m)*px;
    vec3 z=texture(negative,l).rgb*a.x*a.y + texture(negative,vec2(k.x,l.y)).rgb*m.x*a.y+
           texture(negative,vec2(r.x,l.y)).rgb*d.x*a.y+texture(negative,vec2(l.x,k.y)).rgb*a.x*m.y+
           texture(negative,k).rgb*m.x*m.y+texture(negative,vec2(r.x,k.y)).rgb*d.x*m.y+
           texture(negative,vec2(l.x,r.y)).rgb*a.x*d.y+texture(negative,vec2(k.x,r.y)).rgb*m.x*d.y+
           texture(negative,r).rgb*d.x*d.y;
    vec3 ref=texture(negative,st).rgb;
    return clamp(z,ref-.041,ref+.045);
}
vec4 scatter(vec2 st,float mip){
    vec2 q=px*exp2(mip)*vec2(.74,.57);
    return .36*textureLod(light,st,mip)+.16*(textureLod(light,st+q,mip)+textureLod(light,st-q,mip)+
        textureLod(light,st+vec2(q.x,-q.y),mip)+textureLod(light,st+vec2(-q.x,q.y),mip));
}
void main(){
    vec2 p=uv;
    vec3 base=sampleNegative(p);
    float y=dot(base,Y);
    vec3 low=textureLod(negative,p,1.7).rgb;
    float micro=dot(base-low,Y);
    float strength=shot==1?.098:shot==4?.16:.135;
    vec3 c=base+strength*clamp(micro,-.105,.105);
    vec4 a=scatter(p,2.6),b=scatter(p,4.47),d=scatter(p,6.15);
    vec3 glow=.27*a.rgb+.44*b.rgb+.29*d.rgb;
    float factor=shot==1?.22:shot==2?.19:shot==3?.31:shot==4?.054:.31;
    vec3 rad=pow(max(c,vec3(.0)),vec3(2.25));
    float filmSpeed=smoothstep(.018,.63,y);
    vec3 tint=shot==4?vec3(.75,.91,1.):vec3(1.,.81,.69);
    vec3 spread=max(glow-.61*rad,0.)*factor;
    // Amber backscatter off the emulsion remains concentrated around bright edges.
    float bleed=max(0.,a.a*.65+b.a*.35-smoothstep(.34,.79,y));
    rad+=tint*spread*(.32+.64*filmSpeed)+vec3(.051,.008,.002)*bleed;
    vec3 exposed=pow(rad,vec3(1./2.25));
    // More energy along the horizontal axis of bright anamorphic sources.
    if(shot==1||shot==2||shot==5){
        vec2 lamp=vec2(.313-.10*smoothstep(35.,147.,frame),.48-.105*smoothstep(35.,144.,frame));
        float weight=shot==1?exp(-sq((p.x-lamp.x)*4.5)-sq((p.y-lamp.y)*7.)):shot==2?
            exp(-sq((p.y-.10)*6.)-sq((p.x-.49)*3.8)):1.;
        vec3 sum=vec3(0.);
        for(int n=1;n<=8;n++){
            float j=float(n);vec2 dx=vec2(1.9*j*j*px.x,0.);
            float l=2.3+j*.22;
            sum+=(textureLod(light,uv-dx,l).rgb+textureLod(light,uv+dx,l).rgb)*(.107-.0098*j);
        }
        vec3 k=shot==1?vec3(.40,.61,.96):vec3(.92,.72,.42);
        exposed+=max(sum-.37*rad,0.)*k*weight*(shot==1?.144:shot==2?.091:.060);
    }
    vec2 xy=gl_FragCoord.xy;
    float grain=.74*random(xy)+.74*organic(xy*.724)+.56*organic(xy*.454+5.);
    float power=(shot==1?.013:shot==2?.018:shot==3?.019:shot==4?.016:.015);
    float density=.30+.70*sqrt(clamp(4.*y*(1.-y),0.,1.));
    exposed+=power*density*(grain+.141*vec3(random(xy+917.),random(xy+38.),random(xy+7.)));
    c=clamp(mix(base,exposed,optics),0.,1.);
    // Pack full-range 10-bit RGB, little-endian x2rgb10le.
    uvec3 rgb=uvec3(c*1023.+.5);
    uint bits=(rgb.r<<20u)|(rgb.g<<10u)|rgb.b;
    film=uvec4(bits&255u,(bits>>8u)&255u,(bits>>16u)&255u,bits>>24u);
}
