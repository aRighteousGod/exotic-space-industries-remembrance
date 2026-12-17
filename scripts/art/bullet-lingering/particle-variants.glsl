// Each emitter has 640 surface and 384 secondary particles. XY is its projected
// position, Z is optical coverage. Each mark in the atlas samples one native ID.
int family=kind/2;
bool alt=(kind%2)==1;
int slot=int(mod(float(particle.id),1024.0));
bool freeGroup=slot>=640;
float n=float(slot);
float s=fract(sin((n+9.0)*17.371)*30549.21);
float u=fract(sin((n+1.0)*71.173)*28491.71);
float v=fract(sin((n+21.0)*39.391)*31817.27);
float w=fract(sin((n+7.0)*11.391)*17411.63);
const float tau=6.2831853;
float frame=floor(doc.time*60.0+.5)-24.0;
float t=mod(frame,period)/period;
float ph=tau*t;
float age=fract(u+t*(2.0+floor(w*3.0)));
float life=smoothstep(0.0,.13,age)*(1.0-smoothstep(.59,1.0,age));
float side=slot%2==0 ? -1.0 : 1.0;
vec2 cloud=vec2(cos(tau*u),sin(tau*u))*sqrt(v);
vec2 p=vec2(0);
float a=life;
if(family==0){
    // Deliquescent grains around an open vent. Each gas parcel rolls through
    // its own arc; its eddy opens out and separates from the moving host.
    float span=.20+.44*s;
    p=vec2(side*span,side*.16*(1.0-s)-.14*s)+cloud*vec2(.135,.117);
    p+=vec2(.04*sin(ph+u*3.0),.040*cos(ph+4.0*s));
    a=(.23+.72*life)*(.45+.55*w);
    if(!freeGroup && slot%3!=0){
        float distance=age;
        float spiral=tau*(1.13*distance+.58*s+.14*sin(ph));
        float duct=slot%2==0 ? 1.0:-1.0;
        vec2 root=vec2(duct*.20,-.09+.035*sin(ph+duct));
        float drift=alt?.63:.47;
        p=root+vec2(drift*(distance-.22),.33*distance)+
          vec2(.23*cos(spiral),.20*sin(spiral))*(.40+.9*distance)+cloud*vec2(.075,.062);
        a=life*(.31+.60*v);
    }
    if(freeGroup){
        float d=clamp((frame-5.0-8.0*w)/60.0,0.0,1.35);
        float stream=float(slot%3)-1.0;
        float spin=tau*(.61+s*.73+d*(.80+.21*v)+.095*stream);
        float radius=(.070+.24*u)*(.76+1.00*d);
        p=vec2(-.21+.76*d+.13*stream,.04+.44*d-.11*d*d+.038*stream)+
          vec2(radius*cos(spin),radius*sin(spin)*.92)+cloud*(.027+.09*d*d);
        a=smoothstep(0.0,10.0,frame-3.0-8.0*w)*
          (1.0-smoothstep(47.0+10.0*s,75.0,frame))*(.26+.64*v);
    }
}else if(family==1){
    // Magnetized filings slip along two shearing grain beds. Released grains
    // initially share the shear velocity, then fan, turn and lose coherence.
    float shear=.50-.50*cos(ph);
    float travel=fract(s+.23*sin(ph+side*.52)+1.0);
    float lane=float((slot/2)%4)-1.5;
    p=vec2(side*(.10+.55*travel),side*(.09+.20*travel)+lane*.059);
    p+=vec2(side*.12,side*-.14)*(alt?shear:.30)+cloud*vec2(.081,.040);
    p+=vec2(.044,-.019)*sin(ph+tau*w);
    a=(.30+.70*life)*(.44+.56*v);
    if(freeGroup){
        float d=clamp((frame-9.0)/43.0,0.0,1.0);
        float spin=.24+d*(2.60+.69*s);
        vec2 along=vec2(cos(spin),sin(spin));
        vec2 across=vec2(-along.y,along.x);
        p=vec2(.015+.67*d,.045+.57*d-.34*d*d)+
          along*((s-.5)*(.48+.32*d))+across*((u-.5)*(.12+.42*d*d))+
          cloud*(.045+.25*d*d);
        a=smoothstep(0.0,8.0,frame-u*4.0)*(1.0-smoothstep(28.0+12.0*w,51.0,frame))*(.38+.62*v);
    }
}else if(family==2){
    // Three scintillation sites take turns. Motes along each recoil path
    // brighten in sequence, leaving dark intervals between points.
    vec2 roots[3]=vec2[3](vec2(-.28,-.16),vec2(.13,.05),vec2(-.02,.27));
    vec2 dirs[3]=vec2[3](vec2(.90,.43),vec2(.74,-.67),vec2(-.93,.36));
    int site=slot%3;
    float beat=fract(t+float(site)/3.0);
    float id=float((slot/3)%5);
    float along=id==0.0?0.0:(id==1.0?.15:(id==2.0?.31:(id==3.0?.47:.68)));
    p=roots[site]+dirs[site]*(along*(.72+.28*sin(3.14159*beat)))+cloud*(id==0.0?.052:.029);
    float flash=1.0-smoothstep(.015,.17,abs(beat-(.19+id*.092)));
    a=id==0.0?(.22+.65*flash+.12*life):flash*(.34+.66*life);
    if(freeGroup){
        float band=float((slot-640)%3);
        float tick=frame-12.0;
        float d=clamp(tick/21.0,0.0,1.0);
        p=roots[0]+dirs[0]*(.08+.30*d+band*(.16+.064*d))+cloud*(.024+.028*d);
        a=(1.0-smoothstep(11.0+2.5*band,21.0,tick))*
          smoothstep(-11.0,0.0,tick-2.0*band)*(.43+.57*u);
    }
}else if(family==3){
    // Char consists of ragged granular tracks. Two offset hot fronts move
    // through the fork, occasionally spitting ash beyond the lit section.
    float branch=slot%3==0?-1.0:1.0;
    float x=-.68+1.36*s;
    float y=.092*sin(8.0*s)+.15*s+1.02*branch*max(0.0,s-.44);
    float heat=1.0-smoothstep(.025,.23,abs(fract(s-t+.5)-.5));
    p=vec2(x,y-.10)+cloud*vec2(.067,.074);
    if(slot%4==0){p+=vec2(.09+.22*w,.30+.19*v)*age*heat+vec2(.064*sin(tau*(age+w)),0);}
    a=slot%4==0?heat*life:(.28+.65*life);
    if(freeGroup){
        float d=clamp((frame-12.0)/48.0,0.0,1.0);
        float spin=.25+d*(3.1+.7*s);
        vec2 along=vec2(cos(spin),sin(spin));
        vec2 across=vec2(-along.y,along.x);
        p=vec2(.016+.51*d,.04+.72*d-.25*d*d)+along*((s-.5)*(.43+.45*d))+
          across*((u-.5)*(.12+.34*d))+cloud*(.033+.26*d*d);
        if(slot%5==0) p+=vec2(.06+.15*d,.04+.09*d)*(.45+w);
        a=smoothstep(1.0,11.0,frame-7.0*w)*(1.0-smoothstep(34.0+13.0*v,60.0,frame))*(.36+.64*w);
    }
}else if(family==4){
    // Staggered fibres braid loosely around an aperture with open ends.
    // The short bank sheds a curled fringe. Individual fibres unspool late.
    float z=slot%5==0?age:s;
    float bow=sin(3.14159*z);
    float pull=.51+.49*sin(ph+side*1.32+1.45*z);
    float strand=(float((slot/2)%4)-1.5)*.043;
    p=vec2(-.68+(side>0.0?1.34:1.12)*z,.10*sin(4.1*z-.7)+
        side*bow*(.145+.258*pull+strand)+strand);
    p+=vec2(.043*sin(tau*(1.45*z+w)+ph),.026*cos(tau*(1.6*z+w)+ph))+cloud*.045;
    if(slot%5==0){p+=vec2(-.10,.19)*age*age;}
    a=life*(.49+.51*w);
    if(freeGroup){
        float d=clamp((frame-18.0)/59.0,0.0,1.0);
        float angle=-1.95+3.45*s+d*(.6+1.1*s);
        float radius=.17+.17*s+.12*d;
        p=vec2(-.14-.44*d,-.10+.70*d)+radius*vec2(cos(angle),sin(angle))+
          cloud*(.023+.12*d*d)+vec2(.012*sin(15.0*s+4.0*d),.021*cos(14.0*s+3.0*d));
        a=smoothstep(5.0,20.0,frame-6.0*w)*(1.0-smoothstep(49.0+14.0*s,77.0,frame))*(.34+.66*v);
    }
}else{
    // The active segment routes from last contact to next with a short
    // growing leader, then an ionized return. No hub emits radial spokes.
    vec2 sites[6]=vec2[6](vec2(-.58,-.16),vec2(-.22,.39),vec2(.34,.16),
                           vec2(.55,-.32),vec2(-.16,-.37),vec2(-.58,-.16));
    int cuts[6]=int[6](0,9,17,26,35,44);
    int tick=int(mod(frame,48.0));
    int hop=tick<9?0:(tick<17?1:(tick<26?2:(tick<35?3:4)));
    float beat=float(tick-cuts[hop])/float(cuts[hop+1]-cuts[hop]);
    vec2 start=sites[hop]; vec2 end=sites[hop+1];
    vec2 normal=normalize(vec2(start.y-end.y,end.x-start.x));
    // Interpolate consecutive leader bends. Both sides of every corner
    // meet at the same point, including when the advancing head crosses it.
    float bend=s<.21?mix(0.0,.073,s/.21):
               (s<.43?mix(.073,-.088,(s-.21)/.22):
               (s<.69?mix(-.088,.096,(s-.43)/.26):
               (s<.82?mix(.096,-.038,(s-.69)/.13):mix(-.038,0.0,(s-.82)/.18))));
    float jitter=bend*(hop%2==0?1.0:-1.0);
    p=mix(start,end,s)+normal*jitter+cloud*(slot%13==0?.067:.011);
    if(slot%13==0) p+=normal*.16*sin(3.14159*s)*pow(sin(3.14159*beat),2.0)*(v-.3);
    float progress=min(1.0,(beat+.12)*2.45);
    a=(1.0-smoothstep(progress,progress+.08,s))*(1.0-smoothstep(.69,1.04,beat))*(.39+.61*u);
    if(slot%17==0){p=end+cloud*(.023+.06*beat);a=smoothstep(.25,.72,beat)*(.45+.55*v);}
    if(tick>=44){p=sites[5]+cloud*.04;a=slot%17==0?.65:.0;}
    if(freeGroup){
        float f=clamp((frame-44.0)/3.0,0.0,1.0);
        vec2 bend=vec2(-.43,-.36);
        vec2 tip=s<.5?mix(vec2(-.24,-.35),bend,s*2.0):mix(bend,sites[5],(s-.5)*2.0);
        p=mix(tip,bend,f*.78)+cloud*(.016+.011*f);
        a=(1.0-f)*(.38+.62*v);
    }
}
/* SELECTED MOTION */
particle.velocity=(vec3(p,clamp(a,0.0,1.0))-particle.position)*min(60.0,1.0/max(doc.delta,.00001));
