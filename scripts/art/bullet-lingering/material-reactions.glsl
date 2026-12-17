// Particle XY is the projected game pose. Z carries continuous optical density.
int rank=int(mod(float(particle.id),6144.));
int family=rank<3072?0:(rank<4096?1:(rank<5120?2:3));
int id=family==0?rank:(rank-3072)%1024;
float n=float(id)+.5, tau=6.2831853;
float u=fract(n*.61803399),v=fract(n*.75487767),w=fract(n*.56984029);
float j=fract(n*.41421356),k=fract(n*.73205081);
float frame=floor(doc.time*60.+.5)-24.;
float period=(family==0 || family==3)?96.:72.;
float age=mod(frame,period),ph=tau*age/period;
vec2 noise=vec2(cos(tau*v),sin(tau*v))*sqrt(w);
vec2 p=vec2(0.);float a=0.;
if(family==0){
    // A wet, downward-running reaction. Small fires occupy its two hot vents.
    vec2 pits[2]=vec2[2](vec2(-.27,.085),vec2(.23,.015));
    if(id<538){
        int site=id%2;float turn=tau*u;
        vec2 center=pits[site]+.030*vec2(cos(ph+float(site)*2.),sin(ph*2.+float(site)));
        float bite=.85+.14*sin(3.*turn+ph)+.10*cos(5.*turn-ph);
        float radius=(.13+.115*v)*bite;
        p=center+radius*vec2(1.17*cos(turn),.70*sin(turn))+noise*.018;
        a=(.53+.42*j)*(.74+.26*sin(turn-ph));
    }else if(id<750){
        int run=id%3;
        float h=u,fall=.50-.50*cos(ph+float(run)*1.92),len=.21+.29*fall;
        p=vec2(-.34+.25*float(run)+.075*sin(4.*h+float(run))-.055*h,
            -.018-len*h)+noise*vec2(.031,.029)*(1.-.55*h);
        if(id%7==0)p.y-=.05*fall*h;
        a=(.48+.46*w)*(1.-.39*h);
    }else if(id<1024){
        int site=id%2;float h=fract(u+age/(site==0?32.:24.));
        float flick=.50+.50*sin(ph*(site==0?3.:4.)+float(site)*2.4);
        float width=.109*(1.-h)+.010;
        p=pits[site]+vec2(.075*cos(ph*2.+h*6.)*h+(v-.5)*2.*width,
                            .021+h*(.23+.27*flick));
        a=smoothstep(0.,.09,h)*(1.-smoothstep(.72,1.,h))*(.44+.53*w);
    }else{
        // Fine fume parts into a crest, two shearing tails and a diffuse veil.
        // Broad gaps between the curls expose terrain at their densest point.
        int lane=(id-1024)%7;
        float track=float(lane),d=clamp((frame-7.)/66.,0.,1.);
        float q=-1.78+3.65*u+d*(.60+.125*track)+.16*sin(track);
        float rad=(.081+.018*track+.024*v)*(.77+.84*d);
        float height=.10+.46*d+.16*(u-.3)+.033*(track-3.);
        float drift=-.10+.67*d+(track-3.)*(.025+.025*d);
        p=vec2(drift+.074*sin(5.*u+3.*d),height)+rad*vec2(cos(q),.77*sin(q))+
            noise*(.013+.057*d+.020*w);
        float gaps=.46+.54*pow(.5+.5*sin(9.*u+track*1.27-1.9*d),1.6);
        a=smoothstep(3.+5.*j,15.+7.*j,frame)*(1.-smoothstep(48.+18.*k,75.,frame))*
            (.074+.21*w)*gaps*(lane==0?1.18:.82);
    }
}else if(family==1){
    // One buckled metal plate, a changing facet and two chips from its lifted edge.
    float buckle=smoothstep(3.,17.,age)*(1.-smoothstep(19.,42.,age));
    float scar=smoothstep(12.,19.,age)*(1.-smoothstep(42.,65.,age));
    if(id<640){
        float side=2.*v-1.,stretch=(.24+.76*sin(3.14159*u))*(.208+.032*sin(19.*u));
        float notch=smoothstep(.47,.73,u)*(1.-smoothstep(.78,.96,u))*scar;
        vec2 plate=vec2(-.58+1.15*u,.055*sin(u*5.)+side*stretch);
        if(side>.12)plate.y-=.14*notch*side;
        plate.y+=buckle*.16*u*u;
        p=vec2(.94*plate.x-.34*plate.y,.34*plate.x+.94*plate.y)+noise*.014;
        a=.66+.31*w;
    }else{
        int chip=(id-640)%2;
        float d=clamp((frame-18.)/40.,0.,1.);
        vec2 root=chip==0?vec2(.245,.245):vec2(.385,.23);
        float angle=(chip==0?.49:-.34)+d*(chip==0?3.45:-4.80);
        vec2 along=vec2(cos(angle),sin(angle)),across=vec2(-along.y,along.x);
        vec2 center=root+vec2((chip==0?.41:.65)*d,(chip==0?.73:.41)*d-.36*d*d);
        float halfWidth=(chip==0?.090:.060)*(1.-u)*(.5+.5*sin(2.7*u+.25));
        p=center+along*((u-.46)*(chip==0?.34:.25))+across*((2.*v-1.)*halfWidth);
        a=smoothstep(8.,17.,frame)*(1.-smoothstep(42.+9.*w,58.,frame))*(.73+.27*j);
    }
}else if(family==2){
    // A recoil seed darkens as two thin, unequal condensation tracks become visible.
    vec2 root=vec2(-.29,-.19);
    if(id<640){
        float pulse=1.-smoothstep(1.,6.,abs(age-5.));
        p=root+noise*(.022+.045*pulse)+vec2(u*.105*pulse,0.);
        a=(.07+.73*pulse)*(.18+.77*w);
    }else{
        int branch=(id-640)%5<3?0:1;
        float d=frame-12.,phase=clamp(d/44.,0.,1.);
        float b=float(branch);
        vec2 start=root+vec2(.01+b*.16,.01+b*.068);
        vec2 end=branch==0?vec2(.94,.37):vec2(.44,.48);
        vec2 across=normalize(vec2(-end.y,end.x));
        float curve=(branch==0?.052:-.067)*sin(3.14159*u);
        p=start+end*u+across*(curve+.017*sin(8.*u+b)+.032*phase*u*u)+noise*(.015+.031*phase);
        float writing=smoothstep(-2.,3.,d-(b*3.+u*(branch==0?9.:7.)));
        float erase=1.-smoothstep(22.+(1.-u)*14.+1.8*w,30.+(1.-u)*14.,d);
        a=writing*erase*(.42+.51*w)*(.73+.27*sin(19.*u+1.23*b));
    }
}else{
    // Three unequal attachment knots. A cable terminates in a mobile free lip.
    // Each release retracts into the central knot before reaching out again.
    vec2 left=vec2(-.48+.070*sin(ph),-.08+.065*sin(2.*ph));
    vec2 mid=vec2(-.075+.075*cos(ph+.7),.24+.048*sin(ph));
    vec2 right=vec2(.44+.084*cos(ph),-.12+.095*sin(ph-1.));
    float draw=smoothstep(29.,49.,age)*(1.-smoothstep(57.,88.,age));
    vec2 loose=mix(right,mid+.09*vec2(cos(ph),sin(ph)),draw);
    if(id<240){
        int node=id%3;vec2 root=node==0?left:(node==1?mid:loose);
        float r=node==0?.115:(node==1?.145:.081);
        p=root+noise*vec2(1.,.73)*r*(1.+.12*sin(ph*2.+float(node)));
        a=(.60+.36*w)*(node==2?1.-.45*draw:1.);
    }else{
        bool stable=(id%7)<3;vec2 first=stable?left:mid,last=stable?mid:loose;
        vec2 along=last-first,across=vec2(-along.y,along.x);
        float ribbon=sin(3.14159*u);
        float bend=stable?-.16-.11*cos(ph):.16+.23*sin(ph)+.46*draw;
        float fibre=(float((id/7)%4)-1.5)*.044;
        p=mix(first,last,u)+across*ribbon*(bend+fibre+.040*sin(10.*u+ph))+noise*.017;
        if(!stable)p+=vec2(.043*sin(9.*u+ph),.057*cos(10.*u+ph))*draw*ribbon;
        a=(.37+.52*j)*(1.-.22*draw);
    }
}
particle.velocity=(vec3(p,clamp(a,0.,1.))-particle.position)*min(60.,1./max(doc.delta,.00001));
