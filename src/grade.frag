#version 330
// Calibrated for decoded, display-referred SDR. All windows run in frame space.
in vec2 uv;
out vec4 frag;
uniform sampler2D source, curves, mask;
uniform float frame;
uniform int shot;
uniform int finish;
uniform float strength;
const vec3 Y=vec3(.2126,.7152,.0722);
const vec2 sz=vec2(2200.,942.);
float luma(vec3 rgb){return dot(rgb,Y);}
float sat(float f){return clamp(f,0.,1.);}
float square(float f){return f*f;}
float win(vec2 c,vec2 r){vec2 d=(uv-c)/r;return exp(-dot(d,d)*1.42);}
float hue(float h,float c,float r){float a=abs(h-c); return 1.-smoothstep(0.,r,min(a,1.-a));}
float phase(vec3 c){
    vec3 v=vec3(c.r-c.g,c.g-c.b,c.b-c.r);
    return fract(atan(1.7320508*v.y,v.x-v.z+.000001)/6.2831853+1.);
}
vec3 band(float lod){
    vec2 d=exp2(lod)*.61/sz;
    return .25*(textureLod(source,uv+d,lod).rgb+textureLod(source,uv-d,lod).rgb+
        textureLod(source,uv+vec2(d.x,-d.y),lod).rgb+textureLod(source,uv+vec2(-d.x,d.y),lod).rgb);
}
float curve(float y){return texture(curves,vec2((sat(y)*2047.+.5)/2048.,(float(shot)-.5)/5.)).r;}
vec3 chroma(vec3 v){return v-luma(v);}
float rnd(vec2 p){
    vec3 h=fract(vec3(p.x,p.y,frame+11.)*vec3(.1031,.1030,.0973));
    h+=dot(h,h.yzx+33.33);
    return fract((h.x+h.y)*h.z)-.5;
}
vec3 compress(vec3 c){
    // Soft gamut shoulder and toe. Keep channel variation near the boundary.
    vec3 h=max(c-.86,vec3(0.));
    vec3 l=max(.045-c,vec3(0.));
    return clamp(c,.045,.86)+.14*(1.-exp(-h/.14))-.041*(1.-exp(-l/.041));
}
void main(){
    vec3 pl=textureLod(source,uv,0.).rgb;
    float y=luma(pl),h=phase(pl);
    float satc=max(max(pl.r,pl.g),pl.b)-min(min(pl.r,pl.g),pl.b);
    float key=smoothstep(.018,.13,satc);
    float density=smoothstep(.005,.13,y)*(1.-smoothstep(.76,1.,y));
    float t=clamp((frame+1.)/157.,0.,1.);
    vec3 small=band(2.15),mid=band(4.35),large=band(6.);
    float detail=y-luma(small);
    float textureContrast=luma(small-mid);
    float separation=luma(mid-large);
    float edge=dot(uv-.5,uv-.5);
    float light=0.;
    float v=curve(y);
    vec3 color=pl-y;
    vec3 tint=vec3(0.);
    float halation=.22;
    float grain=.013;
    if(shot==1){
        // Orbital dawn. Cool the reflected sky, lift the low side of the face
        // and roll the warm solar exposure into a rose-gold highlight.
        float dawn=smoothstep(.145,.696,t);
        vec2 eyeL=mix(vec2(.392,.449),vec2(.345,.396),t);
        vec2 eyeR=mix(vec2(.611,.449),vec2(.663,.399),t);
        float iris=win(eyeL,vec2(.061,.114))+win(eyeR,vec2(.061,.114));
        float face=win(vec2(.495,.50),mix(vec2(.282,.79),vec2(.395,1.04),t));
        float skin=smoothstep(-.005,.14,pl.r-pl.b)*smoothstep(.028,.22,y);
        float cyan=smoothstep(.006,.10,pl.b-pl.r);
        light=(.088-.072*dawn)*face+.121*iris+.038*cyan;
        v+=light*smoothstep(.006,.16,y)*(1.-smoothstep(.54,.87,y));
        v+=.19*detail+.125*textureContrast+.085*separation;
        v*=1.-.43*edge;
        color=chroma(vec3(pl.r,pl.g*.98,pl.b));
        color*=mix(1.07,.85,skin);
        tint+=mix(vec3(-.013,.008,.067),vec3(.022,-.009,.011),smoothstep(.085,.41,y));
        tint+=vec3(.009,.007,.009)*skin;
        tint+=vec3(-.015,.034,.052)*cyan;
        tint+=vec3(.012,-.007,.006)*smoothstep(.38,.85,y);
        // Protect neutral specular highlights.
        tint*=smoothstep(.004,.09,y)*(1.-smoothstep(.82,.998,y));
        tint+=vec3(.003,.009,.025)*exp(-y*13.);
        halation=.25;
        grain=.012;
    }else if(shot==2){
        // The western. Keep the dark horse nearly neutral, split sandstone
        // and backlit dust, graduate the sky toward a pale honey color.
        float earth=smoothstep(.012,.17,pl.r-pl.b);
        float sky=smoothstep(.52,.92,y);
        float sun=win(vec2(.49+.016*sin(15.*t),.106),vec2(.32,.33));
        float dunes=smoothstep(.36,.82,uv.y);
        float saddle=win(vec2(.51,.439),vec2(.19,.46));
        v+=.22*detail+.18*textureContrast+.17*separation;
        v+=(.052*sun+.035*dunes+.036*saddle)*density;
        v*=1.-edge*.44*(1.-sky);
        color=chroma(pl)*mix(.79,1.25,earth);
        color+=vec3(.057,.003,-.023)*earth*density;
        tint=mix(vec3(-.005,.006,.012),vec3(.037,.001,-.044),smoothstep(.041,.244,y));
        tint+=vec3(.057,.021,-.024)*sun*density;
        tint+=vec3(.071,.010,-.091)*sky;
        tint+=vec3(.014,.012,.015)*exp(-24.*y);
        halation=.41;grain=.018;
    }else if(shot==3){
        // Fluorescent carriage. The moving red reflection crosses the face.
        // Luma and chroma qualification keep the reflection out of the lift.
        float u=smoothstep(.05,.97,t);
        vec2 ctr=mix(vec2(.36,.431),vec2(.326,.364),u);
        float head=win(ctr,mix(vec2(.142,.457),vec2(.202,.62),u));
        vec3 keyRGB=.78*small+.22*pl;
        float red=smoothstep(.075,.30,keyRGB.r-keyRGB.g);
        float fixture=smoothstep(.018,.20,keyRGB.r-keyRGB.g);
        float portrait=texture(mask,uv).r;
        float face=portrait*(1.-smoothstep(.27,.535,pl.g))*(1.-red);
        float green=smoothstep(.004,.093,keyRGB.g-keyRGB.r);
        float ice=1.-fixture;
        float eye=win(vec2(.41-.027*u,.327),vec2(.084,.131));
        float low=smoothstep(.019,.190,y)*(1.-smoothstep(.34,.84,y));
        v+=low*(.071*head+.094*face+.066*eye);
        v+=.14*detail+.117*textureContrast+.087*separation;
        v*=1.-.74*edge;
        color=chroma(pl)*mix(.35,1.,fixture);
        color=mix(color,chroma(pl)*1.26,red);
        tint=vec3(-.037,.023,.060)*ice+vec3(-.060,.021,.028)*green*(1.-red);
        tint+=vec3(.083,.018,-.020)*fixture;
        tint+=vec3(.027,-.020,.074)*red;
        vec3 skin=chroma(pl)*.63+vec3(.109,.010,-.024);
        tint*=smoothstep(.014,.135,y)*(1.-smoothstep(.60,.925,y));
        tint+=vec3(-.002,.011,.021)*exp(-13.*y);
        color=mix(color+tint,skin*smoothstep(.003,.191,y)+vec3(.003,.002,.008),face);
        tint=vec3(0.);
        halation=.33;grain=.018;
    }else if(shot==4){
        // Storm. Compress green hues into silver and navy around an insulated
        // yellow raincoat. Shape the cloud bank and the breaking white foam.
        float jacket=(1.-smoothstep(.353,.44,uv.x))*(1.-smoothstep(.37,.62,y))*
            smoothstep(-.008,.091,mix(small.r-small.b,pl.r-pl.b,.50));
        float sea=smoothstep(.48,.75,uv.y);
        float foam=win(vec2(.674,.569),vec2(.205,.35));
        float sky=(1.-smoothstep(.20,.664,uv.y));
        float sun=win(vec2(.346,.229),vec2(.455,.534));
        v+=.31*detail+.36*textureContrast+.34*separation;
        v-=sky*.076*(1.-sun);
        v+=(.129*foam+.044*sun)*smoothstep(.23,.66,y);
        v*=1.-edge*.47;

        float water=smoothstep(.003,.064,pl.g-pl.r)*sea;
        color=chroma(pl)*mix(.21,.63,water);
        tint=mix(vec3(-.031,.019,.080),vec3(-.068,.004,.044),smoothstep(.23,.68,y));
        tint+=vec3(-.052,.033,.017)*water;
        tint*=smoothstep(.012,.19,y)*(1.-smoothstep(.54,.96,v));
        tint+=vec3(.002,.009,.024)*exp(-y*11.);
        float coatY=max(0.,y-.028+.069*detail+.039*textureContrast);
        vec3 oilskin=pow(vec3(coatY),vec3(.94,1.045,1.29))*vec3(2.53,1.98,.48)+vec3(.022,.018,.021);
        color=mix(v+color+tint,oilskin,jacket);
        v=0.;tint=vec3(0.);
        grain=.016;halation=.13;
    }else{
        // Opera. Give the crimson dye density through the folds while
        // reserving a separate hue range for the dancer's skin and the lamps.
        float silk=hue(h,.006,.094)*smoothstep(.045,.23,pl.r-pl.b);
        float lamps=smoothstep(.03,.21,pl.g-pl.b)*(1.-silk);
        float stage=win(vec2(.50,.53),vec2(.345,.837));
        float face=win(vec2(.50,.364-.15*t),vec2(.057,.163));
        float beam=exp(-square((uv.x-.255-.456*uv.y)/.146))*(1.-smoothstep(.22,.793,uv.y));
        v+=.188*detail+.184*textureContrast+.155*separation;
        v+=(stage*.041+beam*.082+.115*face)*smoothstep(.041,.25,y)*(1.-smoothstep(.47,.89,y));
        v+=.026*silk;
        v*=1.-.742*edge;
        color=chroma(pl)*mix(.71,1.06,lamps);
        color=mix(color,chroma(pl)*1.26+vec3(.021,-.031,.012),silk);
        tint=mix(vec3(.014,-.014,.012),vec3(.066,.021,-.021),smoothstep(.084,.48,y));
        tint+=vec3(.043,.009,-.015)*beam;
        tint*=smoothstep(.025,.13,y)*(1.-smoothstep(.63,.93,y));
        tint+=vec3(.012,.004,.018)*exp(-14.*y);
        halation=.396;grain=.015;
    }
    float bloom=max(0.,luma(mid)*.44+luma(small)*.56-y);
    float soft=max(luma(large)-y,0.);
    vec3 lightLeak=halation*(vec3(1.,.48,.264)*bloom*smoothstep(.23,.83,luma(small))+
                   vec3(.54,.32,.225)*soft*smoothstep(.26,.86,luma(large)));
    vec3 outc=compress(v+color+tint+lightLeak*(finish==0?1.:.53));
    float film=rnd(gl_FragCoord.xy)+.65*rnd(floor(gl_FragCoord.xy*.64)+367.);
    if(finish==0)outc+=grain*film*(.25+.75*sqrt(sat(4.*v*(1.-v))));
    frag=vec4(mix(pl,outc,strength),1.);
}
