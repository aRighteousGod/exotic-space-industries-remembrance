"""Target-scale motion fields for six one-shot NeXus plasma contacts."""
from spectral_motion import IMPACTS, PALETTES, vec

FAMILIES = tuple(IMPACTS)
FRAMES = 48
STEP = 2
COUNT = 16384
CELL = 160
PITCH = CELL / 64

# Surface coordinates in camera-facing tiles. s is distance along a filament.
# The leading knot advances along the same path as the cooling trail.
PATHS = {
    "captive-sun": """
float lane=floor(h*3.); float dx=(lane-1.)*.295;
float drop=.80+.14*sin(2.9*lane);
p=vec2(dx-.16+.27*s+.055*sin(pi*s+lane),.47+.08*sin(lane)-drop*s*s);
side=normalize(vec2(2.*drop*s,.27));
knot=clamp(age*(1.75-.15*lane)-lane*.052,0.,1.);
width=.027+.021*pow(s,4.);
""",
    "eclipse-engine": """
float lane=floor(h*2.); float a=-1.15+4.19*s+lane*.20+.23*age;
float r=.49+lane*.088+.027*sin(3.*a);
p=vec2(r*cos(a),.89*r*sin(a));side=normalize(vec2(cos(a),sin(a)));
knot=clamp(1.62*age-.10*lane,0.,1.);
width=.019+.035*pow(sin(pi*s),1.4);
""",
    "shear-star": """
float arm=floor(h*3.);float a=arm*tau/3.+.31+1.42*s+.23*age;
float r=.13+.54*s;
p=vec2(r*cos(a),.82*r*sin(a));side=normalize(vec2(-sin(a),cos(a)));
knot=clamp((1.85-.13*arm)*age-.043*arm,0.,1.);
width=.016+.032*sin(pi*s);
""",
    "fractured-helios": """
float arm=floor(h*3.);float signFork=m<.53 ? -1. : 1.;
float a=tau*arm/3.+.61+.12*sin(arm*3.7);
vec2 dir=vec2(cos(a),sin(a)),ortho=vec2(-dir.y,dir.x);
float fracture=.62*max(s-.48,0.)*signFork+.043*sin(14.*s+arm)*s;
p=dir*(.07+.62*s)+ortho*fracture; p.y*=.88;side=ortho;
knot=clamp(age*(1.94-.18*arm)-.052*arm,0.,1.);
width=.023*(1.3-.67*s);
""",
    "cobalt-undertow": """
float lane=floor(h*2.);float a=-.60+4.48*s+lane*.24;
float rebound=smoothstep(.34,.83,age);
float r=.26+.36*sin(min(age*2.7,1.)*pi*.5)-.34*rebound+lane*.054;
p=vec2(r*cos(a)-.09*sin(pi*age),.68*r*sin(a)+.12*sin(2.*a+age*3.));
side=normalize(vec2(cos(a),sin(a)));
knot=clamp(age<.47 ? age*2.02 : .95-(age-.47)*1.42,0.,1.);
width=.028+.018*pow(.5+.5*cos(3.*a),2.);
""",
    "viridian-thorn": """
float ray=floor(h*5.);float a=.34+(ray-2.)*.32+.35*s+.10*sin(7.*s+ray);
float lengthRay=.75-.10*abs(ray-2.)+.06*sin(ray*4.);
p=vec2(-.18,-.36)+vec2(sin(a),cos(a))*(s*lengthRay);
side=vec2(cos(a),-sin(a));knot=clamp((1.61+.13*sin(ray))*age-.046*abs(ray-2.),0.,1.);
width=.018+.027*sin(pi*s);
""",
}


def field(indices):
    code = """
float tick=floor(doc.time*60.+.5)-2.;
float t=clamp(tick/94.,0.,1.);
float pi=3.14159265,tau=6.28318531;
uint seed=uint(particle.id);uint word=0u;
"""
    for name in ("h","j","k","m","l","n"):
        code += ("seed=seed*747796405u+2891336453u;"
                 "word=((seed>>((seed>>28u)+4u))^seed)*277803737u;"
                 f"float {name}=float(((word>>22u)^word)>>8u)/16777216.;\n")
    code += """
float age=clamp(t+.018-.045*n,0.,1.);float s=j;
vec2 p=vec2(0.),side=vec2(0.,1.);float knot=0.,width=.02;
vec3 low=vec3(0.),mid=vec3(.5),hot=vec3(1.);
"""
    for family, index in zip(FAMILIES, indices, strict=True):
        low, mid, hot = map(vec, PALETTES[family])
        code += (f"if(particle.emitter=={index}){{\n"+PATHS[family]+
                 f"low={low};mid={mid};hot={hot};\n}}\n")
    return code + """
float delta=s-knot;float head=exp(-pow(delta/.086,2.));
float trail=exp(-abs(delta)/.36);
float extent=1.-smoothstep(.018,.12,delta);
float fiber=sin(s*28.+floor(h*15.)*.71)*.005;
float spine=1.-abs(2.*k-1.);
p+=side*((k-.5)*width*(1.3+1.4*sin(pi*s))+fiber);
float heat=clamp(.23+.31*trail+.45*head+.15*spine+.09*n-.17*age,0.,1.);
float env=(.21+.79*trail)*extent*(1.-smoothstep(.61+.12*m,.99,t));
float radius=(.012+.015*pow(n,4.)+.008*head)*env;
if(l>.82){
 // A second population separates from the hot filament into world space.
 float departure=.055+.34*j;float freeAge=max(0.,t-departure);
 float angle=tau*h;vec2 dir=vec2(cos(angle),sin(angle));
 p=p*.66+dir*(.11+(.43+.36*m)*freeAge)+vec2(.04,-.48)*freeAge*freeAge;
 float life=.19+.31*k;
 env=smoothstep(0.,.04,t-departure)*(1.-smoothstep(.02,life,freeAge));
 heat=.46+.48*n-.30*freeAge;
 radius=(.009+.026*pow(m,6.))*env;
}
if(t>=.999){radius=0.;}
particle.velocity=(vec3(p,(l>.82 ? .08 : .02)+.035*n)-particle.position)*60.;
particle.radius=radius;
particle.color=mix(mix(low,mid,smoothstep(.06,.64,heat)),hot,smoothstep(.60,.98,heat));
"""
