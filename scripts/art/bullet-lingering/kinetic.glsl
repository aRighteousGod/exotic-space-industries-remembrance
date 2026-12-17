// The previous plate and its angular chips provide the registered contact.
// The upper lip vibrates more than the root and three combs of grains break off.
if(family==1){
    float beat=.50+.50*cos(tau*(age-14.)/36.);
    float swing=.067*sin(tau*age/9.)+.031*sin(tau*age/6.);
    if(id<640){
        float leverage=clamp(.26+(.94*p.x+.34*p.y+.57)*.70,0.,1.);
        p+=vec2(-.42,1.)*swing*(.29+.71*beat)*leverage;
    }else if(id>=1024){
        int grain=(id-1024)%31;
        float g=float(grain)+.5;
        float scatter=fract(g*.618034),speed=fract(g*.75488),tilt=fract(g*.41421);
        float d=clamp((frame-18.)/40.,0.,1.);
        float x=-.38+.83*scatter;
        float h=.115+.11*sin((scatter+.03)*3.14);
        vec2 origin=vec2(.94*x-.34*h,.34*x+.94*h);
        float angle=.27+2.67*tilt;
        float spread=(.20+.83*speed)*d;
        vec2 direction=vec2(cos(angle),sin(angle));
        float flight=angle+d*(1.+4.*scatter),size=.62+.68*fract(g*.37);
        vec2 axis=vec2(cos(flight),sin(flight));
        vec2 chip=(axis*(u-.5)*.105+vec2(-axis.y,axis.x)*(v-.5)*.049)*size;
        p=origin+direction*spread+vec2(.016*sin(11.*d+g),-.44*d*d)+chip;
        a=smoothstep(9.+5.*tilt,17.,frame)*(1.-smoothstep(36.+13.*speed,57.,frame))*(.51+.46*w);
    }
}else if(family==2){
    float t=mod(frame,144.);
    int pass=int(floor(t/48.));float sub=mod(t,48.);
    vec2 seeds[3]=vec2[3](vec2(-.39,-.16),vec2(.32,-.18),vec2(-.19,.23));
    vec2 start=seeds[pass];
    int next=(pass+1)%3;
    if(id<640){
        float pulse=1.-smoothstep(1.,5.,abs(sub-(pass==1?7.:4.)));
        p=mix(start,seeds[next],smoothstep(39.,48.,sub))+noise*(.019+.045*pulse);
        a=(.055+.79*pulse)*(.21+.75*w);
    }else{
        int branch=(id-640)%10;
        int strand=branch<6?0:(branch<9?1:2);
        float b=float(strand),h=pass==0?10.:(pass==1?11.:12.);
        float life=pass==0?35.:(pass==1?37.:33.);
        float d=sub-h;
        vec2 along,base=start;
        if(pass==0){
            along=strand==0?vec2(.98,.32):vec2(.46,.51);
            if(strand>0)base+=vec2(.14,.05);
        }else if(pass==1){
            along=strand==0?vec2(-.94,.49):vec2(-.41,-.33);
            if(strand>0)base+=vec2(-.38,.13);
        }else{
            along=strand==0?vec2(.78,-.56):(strand==1?vec2(.60,-.13):vec2(.23,.14));
            if(strand==2)base+=vec2(.49,.04);
        }
        vec2 across=normalize(vec2(-along.y,along.x));
        float bend=(strand==0?.038:-.048)*sin(3.14159*u);
        if(pass==1&&strand==0)bend+=.23*max(u-.45,0.);
        p=base+along*u+across*(bend+.013*sin(9.*u+b))+noise*(.012+.019*clamp(d/life,0.,1.));
        float lag=strand==0?0.:(pass==0?3.:(strand==2?10.:6.));
        float writing=smoothstep(-2.,2.,d-lag-u*(pass==1?13.:8.));
        float erase=1.-smoothstep(life-16.-9.*u,life-2.-10.*u,d);
        a=writing*erase*(.41+.56*w)*(.77+.23*sin(17.*u+b));
    }
}else{
    // The left and right contacts take turns. Each gesture returns to an
    // identical rest pose before the next contact begins a different motion.
    float t=mod(frame,144.),sub=mod(t,48.),pulse=smoothstep(3.,16.,sub)*(1.-smoothstep(29.,46.,sub));
    int pass=int(floor(t/48.));
    vec2 left=vec2(-.48,-.085),mid=vec2(-.055,.22),right=vec2(.44,-.13);
    if(pass==0)right+=pulse*vec2(-.39,.25);
    if(pass==1){left+=pulse*vec2(-.13,.22);right+=pulse*vec2(.10,-.10);mid+=pulse*vec2(-.04,-.16);}
    if(pass==2){left+=pulse*vec2(.47,-.10);mid+=pulse*vec2(.14,.08);right+=pulse*vec2(.06,.13);}
    if(id<240){
        int node=id%3;vec2 pin=node==0?left:(node==1?mid:right);
        float r=node==0?.11:(node==1?.14:.09);
        p=pin+noise*vec2(1.,.76)*r*(1.+.12*pulse);
        a=.64+.32*w;
    }else{
        bool first=id%7<3;vec2 base=first?left:mid,tip=first?mid:right;
        vec2 vec=tip-base,normal=normalize(vec2(-vec.y,vec.x));
        float arch=sin(3.14159*u),strand=float((id/7)%4)-1.5;
        float bow=first?-.054:.085;
        if(pass==0&&!first)bow+=pulse*.20;
        if(pass==1)bow+=pulse*(first?-.085:.16);
        if(pass==2&&first)bow-=pulse*.20;
        float twist=pulse*.044*sin(u*10.+float(pass)*2.);
        p=mix(base,tip,u)+normal*arch*(bow+.034*strand+twist)+noise*.018;
        a=(.39+.51*j)*(.89+.11*cos(11.*u-tau*t/48.));
    }
}
