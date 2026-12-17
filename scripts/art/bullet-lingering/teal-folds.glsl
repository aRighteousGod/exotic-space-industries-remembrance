// Each bank performs one 84-tick passage. All three enter the same resting
// surface. Z is optical coverage. XY is shared by the decal and world packet.
int rank=int(mod(float(particle.id),6144.));
int bank=rank/2048,id=rank%2048;
float n=float(id)+.5,tau=6.2831853;
float s=fract(n*.618034),u=fract(n*.7548777),v=fract(n*.5698403),w=fract(n*.4142136);
float side=id%2==0?-1.:1.;
vec2 cloud=sqrt(v)*vec2(cos(tau*u),sin(tau*u));
// Evaluate the authored motion continuously on every native game tick.
float frame=(floor(doc.time*60.+.5)-24.)*(96./84.);
float phase=tau*mod(frame,96.)/96.;
float open=smoothstep(0.,16.,frame)*(1.-smoothstep(68.,96.,frame));
float lift=smoothstep(7.,29.,frame)*(1.-smoothstep(43.,81.,frame));
vec2 p;float a;
if(id<768){
    // Dark grains at the low contact remain visible while the seafoam lip
    // climbs. The same resting trough bridges all three loop transitions.
    float ss=2.*s-1.,arch=sin(3.141593*s);
    vec2 rest=vec2(.61*ss,-.14+.12*arch+.055*sin(7.*s));
    rest+=cloud*vec2(.065,.073);
    if(id%4==0){
        p=rest+vec2(.032*cos(phase+4.*s),-.08+.035*sin(phase+6.*s));
        a=.36+.37*w;
    }else{
        vec2 form;
        if(bank==0){
            float ang=-1.36+3.60*s+.56*lift;
            form=vec2(-.14+.13*lift,.015)+vec2(.38*cos(ang),.27*sin(ang));
            form+=vec2(-.25,.03)*(1.-s)*(1.-s);
        }else if(bank==1){
            float ang=-1.48+2.93*s+.37*sin(phase);
            form=vec2(side*(.12+.14*lift+.22*cos(ang)),.02+.23*sin(ang)+.09*side);
        }else{
            form=vec2(.70*ss,-.11+.33*arch+.11*sin(6.2*s+phase));
            form.y+=.13*(u-.5)*(1.-.5*abs(ss));
            form.x+=.14*lift*arch;
        }
        p=mix(rest,form+cloud*vec2(.058,.043),open);
        a=(.31+.56*w)*(.79+.21*sin(phase-9.*s));
    }
}else{
    float starts[3]=float[3](24.,32.,18.);
    float lives[3]=float[3](52.,57.,63.);
    float h=starts[bank],life=lives[bank],age=frame-h;
    // Only the outside of the rolling front stays coherent. Looser parcels
    // gather on the inner side and lag as the crest stretches away from them.
    bool vapor=(id/2)%8<5;
    float progress=clamp(age/(life-1.),0.,1.);
    float d=vapor?progress*(.42+.42*u):progress;
    float warm=smoothstep(h-18.,h+2.,frame);
    float expand=.75+.25*warm+.55*d;
    float ripple=.018*sin(12.*s+3.*d)+.014*cos(21.*s-2.*d);
    if(bank==0){
        float theta=-1.38+3.62*s+.54*warm+1.25*d;
        float r=(.16+.092*u+ripple)*expand*(vapor?.42+.55*v:1.);
        p=vec2(-.19+.13*warm+.61*d,.045+.39*d)+r*vec2(cos(theta),.90*sin(theta));
        p+=cloud*(.021+.044*d);
    }else if(bank==1){
        float theta=-1.25+3.52*s+.42*warm+1.38*d;
        float r=(.084+.067*u+.65*ripple)*expand*(side>0.?1.:.77)*(vapor?.40+.58*v:1.);
        p=vec2(side*(.15+.065*warm+.30*d),.04+.33*d+side*(.092+.14*d));
        p+=r*vec2(side*cos(theta),sin(theta))+cloud*(.016+.043*d);
    }else{
        float lane=float((id/2)%3)-1.,ss=2.*s-1.,edge=sin(3.141593*s);
        float width=.35+.17*warm+.27*d;
        p=vec2(ss*width-.38*d,.01+.56*d+(.16+.13*d)*edge);
        p.y+=.085*sin(6.*s+2.*d)+lane*(.032+.102*d)*edge+.09*d*ss;
        p+=cloud*(.018+.046*d);
    }
    if(vapor){
        float eddy=tau*(1.15*s+.43*u)+3.7*progress;
        float drift=(.038+.084*w)*(.78+.85*progress);
        p+=drift*vec2(cos(eddy),.79*sin(eddy))+cloud*(.024+.057*progress);
        p.y-=.05+.045*progress;
    }
    float birth=smoothstep(h-18.+4.*w,h-3.,frame);
    float die=1.-smoothstep(.53*life+.22*life*s,life-1.,age);
    float gaps=.55+.45*pow(.5+.5*sin(s*(bank==2?16.:10.)+bank+1.2*d),1.4);
    float patches=.33+.67*smoothstep(.13,.82,.5+.5*sin(16.*s-2.8*d+1.4*v));
    a=birth*die*gaps*(vapor?.19+.39*w:.25+.48*w)*patches;
}
particle.velocity=(vec3(p,clamp(a,0.,1.))-particle.position)*min(60.,1./max(doc.delta,.00001));
