"""Option C. Camera-facing NeXus fields measured in world tiles at 64 px/tile."""
from hit_motion import FAMILIES
from spectral_motion import PALETTES, vec

COUNT = 8192
FRAMES = 24
STEP = 1
PITCH = 5
CELL = 320

# The emitter index selects the family. u follows one strand, h chooses
# the fragment, and the time parameter covers a detached accent's lifetime.
ACCENTS = {
    "captive-sun": """
float lane=floor(h*3.); float tip=.12+.21*lane;
float bead=pow(u,.62); float arc=(1.-bead);
p=vec2(-.13+.18*lane+arc*.20, .27-tip-.42*t*t+.24*arc*arc);
r*=.60+2.7*pow(bead,5.); heat+=.23*bead;
""",
    "eclipse-engine": """
float a=1.12+3.90*u+.27*t; float rim=.30+.09*t;
p=vec2(.10+rim*cos(a),.84*rim*sin(a));
r*=.48+1.22*sin(pi*u); heat+=.16*(1.-u);
""",
    "shear-star": """
float a=-.86+2.65*u+.30*t;
p=vec2(-.35+.57*u+.13*cos(a),-.14+.35*sin(a)-.18*u*u);
r*=.38+1.65*pow(1.-u,.75); heat+=.18*(1.-u);
""",
    "fractured-helios": """
float lane=floor(h*3.)-1.; float spread=.10+.33*smoothstep(.12,.80,t);
p=vec2(.13*lane+u*.21-.12-.16*t, lane*spread+u*lane*.07);
r*=.72+1.67*(1.-u); heat+=.15*(1.-u);
""",
    "cobalt-undertow": """
float lane=h<.53 ? 1. : -1.;
float span=.09+.14*sin(pi*t); float curl=sin(pi*(u*.91+t*.33));
p=vec2(-.42+.84*u,.06*sin(6.*u+2.*t)+lane*(span+.12*curl));
r*=.48+(lane>0. ? 1.30 : .91)*sin(pi*u); heat+=.16*curl;
""",
    "viridian-thorn": """
float child=h<.34 ? -1. : 1.; float fork=max(0.,u-.40);
p=vec2(.33-u*(child<0. ? .55 : .77),.20*u+child*fork*(.40+.39*t));
r*=.40+1.30*(1.-u); heat+=.15*(1.-u);
""",
}


def field(indices):
    code = """
float tick=floor(doc.time*60.+.5)-2.;
float tau=6.2831853,pi=3.14159265;
float phase=tau*mod(tick,24.)/24.;
float t=clamp(tick/23.,0.,1.);
uint seed=uint(particle.id);uint word=0u;
"""
    for key in ("u","h","j","k","q","m"):
        code+=("seed=seed*747796405u+2891336453u;word=((seed>>((seed>>28u)+4u))^seed)*277803737u;"
               f"float {key}=float(((word>>22u)^word)>>8u)/16777216.;\n")
    code+="""
bool accent=q>.49;
vec2 p=vec2(0.);
vec3 low=vec3(0.),mid=vec3(.5),hot=vec3(1.);
float r=.012+.015*pow(k,4.);float heat=.50+.28*m;
"""
    for name,idx in zip(FAMILIES,indices,strict=True):
        lo,mid,hi=map(vec,PALETTES[name])
        code+=f"if(particle.emitter=={idx}){{low={lo};mid={mid};hot={hi};if(accent){{\n{ACCENTS[name]}\n}}}}\n"
    return code+"""
if(accent){
    p+=vec2(j-.5,k-.5)*(.030+.028*t);
    p.y+=.08*t*t*(h-.5);
    float remain=1.-smoothstep(.12+.12*k,1.,t);
    r*=remain;
    heat=clamp(heat-.47*t*t,.05,.96);
}else{
    // The tail's forward end sits just inside the rear silhouette. Its
    // phase repeats while detached particles have a one-shot envelope.
    p.x=2.04-4.18*u;
    float taper=pow(1.-u,.85);
    p.y=(.022+.060*u)*sin(12.*u-phase)+.017*sin(22.*u+phase);
    float fluff=h>.91 ? .16*u : .018;
    p.y+=(j-.5)*(fluff+.026*taper);
    r*=taper*(.65+.75*k);
    heat=.29+.45*taper+.06*sin(12.*u-phase);
}
particle.velocity=(vec3(p,accent ? .10 : .02)-particle.position)*60.;
particle.radius=r;
particle.color=mix(mix(low,mid,smoothstep(.03,.63,heat)),hot,smoothstep(.62,.99,heat));
"""
