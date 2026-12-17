"""Art directions and periodic NeXus fields for the extended plasma collection."""
PERIOD = 192
FIRST = 18
NEW = ("cobalt-undertow","viridian-thorn")
TITLES = {"captive-sun":"The Captive Sun", "eclipse-engine":"The Eclipse Engine",
          "shear-star":"The Shear Star", "fractured-helios":"The Fractured Helios",
          "cobalt-undertow":"Cobalt Undertow", "viridian-thorn":"Viridian Thorn"}
IMPACTS = {"captive-sun":"Coronal Rain", "eclipse-engine":"Occultation",
           "shear-star":"The Breaking Wheel", "fractured-helios":"Threefold Rupture",
           "cobalt-undertow":"Tidal Rebound", "viridian-thorn":"Auroral Bloom"}
ASSETS = tuple(k+"-flight" for k in NEW)+tuple(k+"-impact" for k in TITLES)
PALETTES = {
    "captive-sun":((.47,.055,.30),(1,.36,.09),(1,.88,.51)),
    "eclipse-engine":((.23,.07,.39),(.96,.17,.60),(1,.76,.89)),
    "shear-star":((.48,.11,.04),(1,.48,.045),(1,.93,.54)),
    "fractured-helios":((.30,.075,.31),(.98,.24,.30),(1,.82,.58)),
    "cobalt-undertow":((.035,.10,.49),(.055,.52,1.),(.62,.98,1.)),
    "viridian-thorn":((.035,.24,.12),(.26,.84,.075),(.86,1.,.40))}


def population(asset):
    return 4096 if asset.endswith("-flight") else 8192


# All spatial variation is keyed to the native particle identity. The same
# persistent cohort returns to the same orbit after 192 integer simulation ticks.
FLIGHT = {
"cobalt-undertow": """
float track = floor(h*2.0);
float a = tau*(j+phase*(track<0.5 ? 2.0 : -1.0));
float bend = 0.11*sin(3.0*a+tau*phase) + 0.045*sin(7.0*a+4.0*k);
float radius = 1.15+0.12*sin(2.0*a+track)+bend+(m-0.5)*0.13;
float roll = track<0.5 ? 0.61 : -0.76;
p=vec3(radius*cos(a),radius*sin(a)*0.48,radius*sin(a)*0.88);
p.xy=vec2(p.x*cos(roll)-p.y*sin(roll),p.x*sin(roll)+p.y*cos(roll));
float ridge=0.5+0.5*cos(2.0*a-tau*phase+track*2.3);
energy=0.28+0.66*pow(ridge,3.0)+0.09*k;
if(l>0.78){float u=fract(j+phase*2.0);float ar=a+0.75*u;
    p+=vec3(cos(ar),sin(ar),0.21)*(0.12+0.47*u)*sin(pi*u);
    energy=0.26+0.61*sin(pi*u);}
rad=(0.009+0.022*pow(k,4.0))*(0.65+0.45*energy);
""",
"viridian-thorn": """
float sail=floor(h*5.0); float u=fract(j+phase*2.0);
float flag=sin(pi*u); float a=tau*(sail/5.0+phase)+0.68*u+0.17*sin(tau*u+sail);
float r=0.91+(0.50+0.18*sin(sail*1.9+tau*phase))*flag;
float width=(k-0.5)*(0.35*flag+0.025);
a+=width; r+=0.056*(m-0.5);
p=vec3(cos(a)*r,sin(a)*r*0.82,0.32*sin(a+0.9)+0.25*sin(pi*u));
energy=0.24+0.67*pow(1.0-abs(2.0*k-1.0),2.0)+0.12*m;
if(l>0.82){p.xy+=vec2(cos(a+0.95),sin(a+0.95))*0.42*u*u; energy=0.66+0.26*k;}
rad=(0.010+0.021*pow(m,5.0))*(0.50+0.60*flag);
"""}

# 'age' is each particle's offset from its own local release. Shells, bright
# leaders and minor fragments use the same ballistic clock, with different lanes.
BURSTS = {
"captive-sun":"""
float arch=floor(h*7.0); float heading=tau*arch/7.0+0.19*sin(arch*7.2);
float along=clamp(0.10+age*(0.82+0.48*j+0.22*m)+0.24*j,0.0,1.05);
float foot=0.31+1.36*along;
float lift=(0.65+0.50*m)*sin(pi*along);
float sideways=0.35*sin(pi*along)+0.12*(k-0.5);
p=vec3(cos(heading)*foot-sin(heading)*sideways,
       sin(heading)*foot*0.66+cos(heading)*sideways+lift-0.68*age*age,
       sin(heading)*foot*0.35+lift*0.35);
if(l>0.72){p.xy+=vec2(0.23*sin(heading),-0.85)*age*age;energy*=0.82;}
""",
"eclipse-engine":"""
float shell=floor(h*3.0); float a=mix(-2.19,1.71,j)+0.31*shell+0.72*age;
float r=0.17+1.58*travel+0.13*shell+(k-0.5)*0.13;
if(l>0.74){a+=0.82*age*age; r+=0.32*age*(0.3+m);}
p=vec3(cos(a)*r-0.24*travel,sin(a)*r*0.94,0.27*sin(a));
energy*=0.55+0.45*pow(0.5+0.5*cos(3.0*a+4.1*shell),2.0);
if(l>0.60){rad*=0.85;}
""",
"shear-star":"""
float arm=floor(h*6.0);float d=clamp(age*(0.55+0.78*j),0.0,1.08);
float a=tau*arm/6.0+0.28*sin(5.1*arm)+2.35*d+(k-0.5)*(0.07+0.22*d);
float r=0.08+1.97*pow(d,0.77)+0.11*m*d;
if(l>0.77){float peel=smoothstep(.21+.20*m,.83,d);a+=0.62*peel;r+=0.24*peel;}
p=vec3(cos(a)*r,sin(a)*r*.81,0.5*sin(a)*r);
energy*=0.61+0.39*smoothstep(0.38,0.92,j);
""",
"fractured-helios":"""
float arm=floor(h*3.0);float heading=tau*arm/3.0+0.31+0.18*sin(arm*3.9);
float d=age*(0.46+0.72*j);float s=(k-0.5)*0.10;
float fork=smoothstep(0.19,0.76,d)*(m<0.46 ? -0.56 : 0.42);
float a=heading+s+fork+0.12*sin(d*10.0+arm);
float r=0.07+1.83*pow(clamp(d,0.0,1.13),0.86);
if(l>0.69){a+=0.54*(k-.5)*d;r+=0.17*sin(pi*j)*d;}
p=vec3(r*cos(a),r*sin(a)*.90,0.32*r*sin(2.*a));
""",
"cobalt-undertow":"""
float a=tau*j;float z=2.0*k-1.0;
// Stable apertures gather particles along the shell lip as the sharp crest passes.
float hole=atan(sin(a-1.2),cos(a-1.2));
if(abs(hole)<.27 && z>-.4 && z<.5){a+=sign(hole)*(.27-abs(hole));}
float ring=sqrt(max(0.0,1.0-z*z));
float crest=0.16*pow(0.5+0.5*cos(5.0*a+4.4*z-5.1*age),8.0)+0.051*sin(9.0*z+2.7*a);
float r=0.10+(1.49+0.10*m+crest)*travel;
if(h<0.64){z=mix(z,0.34*sin(2.0*a+3.0*age),0.81);ring=sqrt(max(0.0,1.-z*z));}
if(h>0.77){r+=0.26*age;p.y-=0.65*age*age;}
p+=vec3(r*ring*cos(a),r*(0.75*z+0.65*ring*sin(a)),r*(0.65*z-0.75*ring*sin(a)));
energy*=0.39+0.61*pow(0.5+0.5*cos(3.0*a+3.6*z-4.1*age),1.5);
""",
"viridian-thorn":"""
float petal=floor(h*7.0);float d=age*(0.48+0.75*j);
float a=tau*petal/7.0+0.17*sin(3.7*petal)+0.99*d;
float w=(2.*k-1.)*(0.06+0.32*sin(pi*clamp(d,0.,1.)));
a+=w+0.19*sin(5.5*d+petal);float r=0.08+1.78*pow(clamp(d,0.,1.16),0.77);
if(l>.81){r+=.20*d;a+=.35*d*d;}
p=vec3(r*cos(a),r*sin(a)*.91,0.35*r*sin(a+petal));
energy*=0.48+0.52*pow(1.-abs(2.*k-1.),2.);
"""}


def vec(rgb):
    return "vec3("+",".join(f"{v:.6f}" for v in rgb)+")"


def shader(indices, assets=ASSETS, *, full_blast=False):
    pieces = []
    for asset, idx in zip(assets,indices,strict=True):
        family, kind = asset.rsplit("-",1)
        dark,mid,hot = map(vec,PALETTES[family])
        if kind=="flight":
            art = FLIGHT[family]
        else:
            art = """
float lag=(l>0.72 ? 0.10 : 0.0)+0.060*j;
float age=clamp((phase-lag)/max(0.01,1.0-lag),0.0,1.0);
float travel=1.0-pow(1.0-age,3.2);
float env=smoothstep(0.0,0.040,age)*(1.0-smoothstep(0.34+0.23*m,0.98+0.018*k,age));
energy=0.37+0.61*pow(k,2.2);
""" + BURSTS[family] + """
// Dense short-range incandescent kernel; the eclipse keeps its center open.
if(l<CORE_SHARE){
 float a=tau*j;float s=sqrt(k)*(0.06+0.59*travel)*(0.68+0.32*sin(a*5.0+age*7.0));
 p=vec3(cos(a)*s,sin(a)*s*.85,0.22*m);energy=0.60+0.4*m;
 env*=1.0-smoothstep(.07,.43,age);
}
rad=(0.010+0.031*pow(m,4.0))*env;
energy*=0.55+0.45*(1.0-age);
""".replace("CORE_SHARE","0.025" if family=="eclipse-engine" else "0.15")
        if full_blast:
            assert kind=="impact"
            # The front's azimuth is j. Using j for ignition delay creates an
            # eleven-tick discontinuity where 2π meets zero during expansion.
            art=art.replace("float age=clamp", "if(l>.80){lag=.068+.092*h;}\nfloat age=clamp")
            # Work in world tiles. Keep the established body and a thinner,
            # turbulent outer front which travels the full 13.5-tile radius.
            if family in ("shear-star","fractured-helios","viridian-thorn"):
                art="phase+=.49*sin(pi*phase)*pow(1.-phase,1.5);\n"+art
            lobes={"captive-sun":7,"eclipse-engine":3,"shear-star":6,
                   "fractured-helios":3,"cobalt-undertow":5,"viridian-thorn":7}[family]
            art += """
float scatter=fract(j*351.25+m*31.15);
p.xy*=5.65;
p.z*=1.7;
if(l>.80){
 float heading=tau*j+.10*sin(tau*j*LOBES+2.*age)+.15*(m-.5)*age;
 float wave=1.-pow(1.-age,3.6+1.6*k);
 float plume=.5+.5*cos(LOBES*heading-1.4*age+1.1*sin(3.*heading)+2.4*m);
 float rim=m>.69 ? .92+.08*k : .22+.74*sqrt(k);
 float reach=13.46*wave*rim;
 p=vec3(cos(heading)*reach,sin(heading)*reach,.08+.30*m);
 rad=(.008+.033*pow(scatter,3.5))*env*(.35+1.02*plume);
 energy=.25+.44*plume+.27*pow(scatter,3.);
}else{
 if(l<CORE_SHARE){
  float a=tau*j;
  float r=sqrt(k)*(.18+3.15*travel)*(.72+.20*sin(3.*a+3.*age)+.08*cos(7.*a-5.*age));
  p.xy=vec2(cos(a),sin(a)*.89)*r;
 }
 float extent=length(p.xy);
 vec2 orient=p.xy/max(.03,extent);
 vec2 side=vec2(-orient.y,orient.x);
 float filament=sin(2.6*p.x+1.4*sin(1.3*p.y)-4.*age);
 float grain=.12+.62*smoothstep(.1,.65,age);
 p.xy+=side*grain*(.6*filament+.7*(k-.5))+orient*grain*(m-.5);
 if(l>.52){p.xy+=orient*(.25+2.25*k)*sin(pi*age)+side*(scatter-.5)*(1.6*age);rad*=.72;}
 energy*=.79+.20*filament+.17*scatter;
 float dist=length(p.xy);
 if(dist>10.7){p.xy*= (10.7+2.68*(1.-exp(-(dist-10.7)/2.68)))/dist;}
 p.xy+=vec2(cos(j*tau),sin(j*tau))*(scatter-.5)*(.12+.58*age);
 rad*=1.04;
}
""".replace("LOBES",f"{lobes}.0").replace("CORE_SHARE",".025" if family=="eclipse-engine" else ".15")
        pieces.append(f"if (particle.emitter=={idx}) {{\n{art}\n"
                      f"tint=mix({dark},{mid},smoothstep(0.0,0.65,energy));\n"
                      f"tint=mix(tint,{hot},smoothstep(0.55,1.0,energy));\n}}")
    seed_code="""
uint seed=uint(particle.id)*1664525u+1013904223u;
float h=float(seed & 65535u)/65536.0;
seed=seed*1664525u+1013904223u;float j=float(seed>>8u)/16777216.0;
seed=seed*1664525u+1013904223u;float k=float(seed>>8u)/16777216.0;
seed=seed*1664525u+1013904223u;float m=float(seed>>8u)/16777216.0;
seed=seed*1664525u+1013904223u;float l=float(seed>>8u)/16777216.0;
"""
    if full_blast:
        # Avalanche each channel before using it as a geometric coordinate.
        # Consecutive LCG outputs form visible lattices at this density.
        seed_code="uint seed=uint(particle.id); uint word=0u;\n"
        for key in ("h","j","k","m","l"):
            seed_code+=("seed=seed*747796405u+2891336453u; "
                        "word=((seed>>((seed>>28u)+4u))^seed)*277803737u; "
                        f"float {key}=float(((word>>22u)^word)>>8u)/16777216.0;\n")
    return """
float pi=3.14159265;float tau=6.28318531;
float tick=floor(doc.time*60.0+0.5);
""" + ("float phase=clamp((tick-2.0)/191.0,0.0,1.0);" if full_blast else
       "float phase=mod(tick-17.0+384.0,192.0)/192.0;") + "\n" + seed_code + """
vec3 p=vec3(0.0);vec3 tint=vec3(1.0);float energy=0.5;float rad=0.01;
""" + "\n".join(pieces) + """
particle.velocity=(p-particle.position)*60.0;
particle.radius=rad;
particle.color=tint;
"""
