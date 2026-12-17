// Material-specific motion for the selected folds, shear, track, flame and tear.
if(family==0 && freeGroup){
    float d=clamp((frame-5.)/68.,0.,1.);
    bool lip=slot%5<2;
    float theta=-1.18+2.95*s+(lip?.78:1.66)*d;
    float radius=(lip?.238:.145)+.055*u+.092*d;
    p=vec2(-.23+.85*d,.045+.43*d)+vec2(cos(theta)*radius,sin(theta)*radius*.81)+
      cloud*(lip?.021+.024*d:.043+.066*d);
    if(!lip) p-=vec2(.15,.06)*sin(3.14159*d);
    a=smoothstep(0.,14.,frame-5.*w)*(1.-smoothstep(57.+8.*s,75.,frame))*(lip?.86:.41);
}else if(family==1){
    // Both filing beds run along the cut. The center stays open through the stroke.
    vec2 along=normalize(vec2(.89,.46)),across=vec2(-along.y,along.x);
    float z=(s-.5)*1.26+side*.105*sin(ph);
    float taper=.23+.77*pow(sin(3.14159*s),.67);
    float grains=.030*sin(31.*s+side)+.022*sin(57.*s);
    p=along*(z+side*.032*sin(19.*s))+across*(side*(.069+taper*(.195+grains)*v+.028*sin(ph))
       +.018*sin(16.*s+ph))+cloud*.020;
    a=(.56+.39*w)*(.49+.51*taper);
}else if(family==2){
    vec2 root=vec2(-.34,-.13),along=normalize(vec2(.93,.35));
    if(!freeGroup){
        float beat=mod(frame,72.);
        float flash=1.-smoothstep(1.,5.,abs(beat-7.));
        p=root+along*((s-.28)*(.07+.20*flash))+cloud*(.027+.017*flash);
        a=(.40+.48*flash)*(.31+.65*w);
    }else{
        int site=(slot-640)%3;
        float ageAt=frame-12.-float(site)*8.;
        float flash=smoothstep(-2.,.6,ageAt)*(1.-smoothstep(1.,5.,ageAt));
        p=root+along*(.17+.28*float(site))+
          along*((s-.5)*.092*flash)+cloud*(.028+.010*flash);
        a=flash*(.49+.50*w);
    }
}else if(family==3){
    if(!freeGroup){
        // Advect small parcels from a scalloped ember bed into three unequal tongues.
        float strand=float(slot%3)-1.;
        float h=fract(s+t*(strand>0.?3.:4.));
        float breath=.5+.5*sin(ph*(strand<0.?2.:3.)+2.14*strand);
        float height=.52+.30*(1.-abs(strand))+.28*breath;
        float root=.245*strand;
        float taper=mix(.19,.014,pow(h,.76));
        float wave=.088*sin(5.*h-2.*ph+strand*1.7)+.092*sin(10.*h-3.*ph+2.2*strand);
        float x=root+.075*strand*h+wave*h+.08*h*h+(v-.5)*2.*taper;
        p=vec2(x,-.27+height*h+.023*sin(ph*2.+v*5.));
        a=smoothstep(0.,.07,h)*(1.-smoothstep(.76+.12*w,1.,h))*(.53+.45*w);
        if(slot%9==0){p=vec2((s-.5)*.77,-.26+.045*sin(s*9.+ph)+.053*v);a=.83;}
    }else{
        // A packet lifts out of the base, swells, curls, then dissolves in world space.
        float d=clamp(frame/47.,0.,1.);
        float stream=float((slot-640)%3)-1.;
        float roll=-1.94+3.78*s+(1.05+.43*stream)*d;
        float radius=(.076+.042*v)*(.64+1.12*d);
        float high=(s-.45)*(.19+.28*d)+stream*(.018+.068*d);
        float trail=(1.-s)*(.060+.20*d);
        p=vec2(.024+.18*d+.095*sin(5.4*d+1.3*s)+stream*(.031+.095*d),
               .23+.71*d+high-trail)+vec2(cos(roll)*radius,sin(roll)*radius*.70)+
               cloud*(.013+.044*d*d);
        float ragged=.58+.42*sin(7.*s+1.23*stream+.7*d);
        a=(.16+.84*smoothstep(0.,6.,frame))*(1.-smoothstep(23.+14.*w,47.,frame))*(.13+.27*u)*ragged;
    }
}else if(family==4){
    float lift=smoothstep(19.,34.,frame)*(1.-smoothstep(51.,73.,frame));
    float gate=1.-smoothstep(.10,.24,abs(s-.55));
    float bow=sin(3.14159*s);
    float lipY=side*bow*(.22+.078*sin(ph+side*.91));
    if(!freeGroup){
        p=vec2(-.62+1.22*s,.085*sin(4.1*s-.7)+lipY)+cloud*vec2(.037,.043);
        if(side<0.){a*=1.-lift*gate;p.y+=lift*gate*.090;}
        if(slot%13==0 && side<0.){
            float stitch=smoothstep(51.,62.,frame)*(1.-smoothstep(69.,82.,frame));
            p.y+=.105*sin(s*39.)*stitch*gate;
            a=max(a,stitch*gate*.73);
        }
    }else{
        float d=clamp((frame-32.)/45.,0.,1.);
        float z=.37+.36*s;
        float curve=.085*sin(4.1*z-.7)-sin(3.14159*z)*(.22+.078*sin(ph-.91));
        vec2 start=vec2(-.62+1.22*z,curve);
        float angle=-2.52+3.65*s+1.12*d;
        vec2 curl=vec2(-.11-.36*d,-.19+.68*d)+(.145+.073*s)*vec2(cos(angle),sin(angle));
        p=mix(start,curl,smoothstep(23.,52.,frame))+cloud*(.021+.040*d*d);
        a=smoothstep(17.,31.,frame)*(1.-smoothstep(55.+14.*s,77.,frame))*(.54+.45*w);
    }
}
