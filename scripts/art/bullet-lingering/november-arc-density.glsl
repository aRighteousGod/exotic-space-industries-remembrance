// Keep the November field's first 32 ranks. Its old emitter started at ID 1.
int slot=int(mod(float(particle.id)-1.0,1024.0));
float time=doc.time*60.0-24.0;
float t=6.2831853*time/48.0;
int tick=int(mod(floor(time+.5),48.0));
int hop=0,start=0,source=0,target=0,pilot=0,travel=1;
float bend=0.0;
/* HOPS */
vec2 seats[3];
for(int i=0;i<3;i++){
    float n=mod(float((i==0?slot:(i==1?source:target))+1),32.0);
    float angle=n*2.399963;
    float r=.14+.56*sqrt((n+.5)/32.0);
    seats[i]=r*vec2(cos(angle),.75*sin(angle))+vec2(.08*sin(3.0*t+angle),.06*cos(4.0*t-n));
}
vec2 position=seats[0];
float coverage=0.0;
if(slot>=32){
    int id=slot-32;
    float u=fract((float(id)+.5)*.618034);
    float v=fract((float(id)+.5)*.7548777);
    float w=fract((float(id)+.5)*.5698403);
    vec2 a=seats[1]*vec2(1.26,1.18), b=seats[2]*vec2(1.26,1.18);
    vec2 span=b-a,normal=vec2(-span.y,span.x);
    vec2 points[5]=vec2[5](a,a+.28*span+bend*normal,a+.49*span-.82*bend*normal,
                             a+.70*span+.56*bend*normal,b);
    int age=tick-start,touch=age-(pilot+travel-1);
    float progress=clamp(float(age-pilot+1)/float(travel),0.0,1.0);
    bool conducting=age>=pilot && touch<=1;
    int strand=id%6;
    float pos=u;
    float intensity=.43+.41*w;
    if(strand<4){
        // Two thin uneven filaments flank the conducting part of the same edge.
        float side=strand%2==0?-1.0:1.0;
        int segment=min(3,int(pos*4.0));
        vec2 tangent=normalize(points[segment+1]-points[segment]);
        vec2 across=vec2(-tangent.y,tangent.x);
        float fringe=(.030+.072*pow(sin(3.14159265*pos),2.0))*
                     (.62+.38*sin(pos*13.0+float(strand)+float(hop)));
        position=mix(points[segment],points[segment+1],4.0*pos-float(segment))+
                 across*(side*fringe+(v-.5)*.066+.012*sin(2.0*t+float(id)));
        coverage=conducting && pos<=progress ? intensity*(touch==1?.60:1.0) : 0.0;
    }else{
        // Ions collect at the traveling tip. A few jump out at each touchdown.
        int segment=min(3,int(4.0*progress));
        vec2 head=mix(points[segment],points[segment+1],4.0*progress-float(segment));
        float angle=6.2831853*u+.13*sin(t+float(id));
        float spread=(touch>=0 && touch<=2) ? .095+.077*float(touch+1) : .062;
        position=head+vec2(cos(angle),.78*sin(angle))*spread*(.23+.77*sqrt(v));
        coverage=(touch>=0 && touch<=2 ? (1.0-.25*float(touch)) : .36)*intensity;
    }
    /* TRACE STUDY */
}
particle.velocity=(vec3(position,coverage)-particle.position)*min(60.0,1.0/max(doc.delta,.00001));
