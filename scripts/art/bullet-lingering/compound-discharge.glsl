// The plate owns its contacts. Each release bank is
// captured independently so later host movement cannot drag its sparks along.
/* VOLLEY_PARAMETERS */
int id=int(mod(float(particle.id),fieldSlots));
float n=float(id)+.5;
float u=fract(n*.61803399),v=fract(n*.75487767),w=fract(n*.56984029);
float tick=mod(floor(doc.time*60.+.5)-24.,period);
vec2 tangent=vec2(.94,.34),normal=vec2(-.34,.94);
float x=0.,y=0.,alpha=0.;
const float plateScale=.75;
if(id<1024){
    int prior=banks-1;
    for(int i=0;i<banks;i++) if(tick>=launch[i]) prior=i;
    int nextBank=(prior+1)%banks;
    float dt=mod(tick-launch[prior],period);
    float until=mod(launch[nextBank]-tick,period);
    float charge=1.-smoothstep(1.,7.,until);
    float polarity=charge>0.?contactSide[nextBank]:contactSide[prior];
    float rebound=exp(-dt*.37)*sin(dt*1.31);
    float breath=.012*sin(6.2831853*tick/period);
    float flex=breath+.035*charge*sin(tick*1.8)-(.13+.09*reach[prior])*rebound;
    if(id<640){
        x=-.58+1.15*u;
        float edge=(.24+.76*sin(3.14159*u))*(.208+.032*sin(19.*u));
        float lever=polarity>0.?u:1.-u;
        y=.055*sin(5.*u)+(2.*v-1.)*edge+lever*lever*flex;
        alpha=.72+.26*w;
    }else if(id<944){
        float side=id%2==0?-1.:1.;
        float lever=polarity>0.?u:1.-u;
        x=-.48+.96*u;
        y=.035*sin(4.*u)+side*(.063+.061*sin(3.14159*u))+lever*lever*flex;
        float sweep=mix(.02,.99,charge);
        float gate=(1.-smoothstep(.055,.23,abs(lever-sweep)))*charge;
        alpha=.17+.82*gate;
    }else{
        x=polarity*.475+.015*(v-.5);
        y=(u-.5)*.17-.018;
        alpha=dt==0.?1.:0.;
    }
    x*=plateScale;
    y*=plateScale;
}else{
    // Each spark is a tapered hot head and a crooked tail sampled by 32
    // persistent NeXus IDs. Each bank has its own contact and fan geometry.
    int spark=(id-1024)/32;
    int part=(id-1024)%32;
    int volley=0;
    for(int i=0;i<banks-1;i++) if(spark>=pathEnd[i]) volley=i+1;
    float seed=float(spark)+.5;
    float angleRoll=fract(seed*.61803399);
    float speedRoll=fract(seed*.41421356);
    float lifeRoll=fract(seed*.75487767);
    float bendRoll=fract(seed*.56984029);
    float start=launch[volley];
    float age=tick-start;
    float delay=float(spark%4);
    float t=max(0.,age-delay);
    float signX=contactSide[volley];
    float center=heading[volley],width=spread[volley];
    float angle=center+(angleRoll-.5)*2.*width;
    // A few lateral strays make the hottest last shower wider.
    if(width>2.7 && spark%5==0) angle+=2.75;
    vec2 dir=vec2(cos(angle),sin(angle)),perp=vec2(-dir.y,dir.x);
    // Neighbours in the same launch beat share a scalloped front. The other
    // beats expand behind it at different speeds.
    float ripple=1.+.16*sin(3.*angle-.25*age+float(volley));
    float speed=(.22-.035*delay+.035*(speedRoll-.5))*speedFactor[volley];
    float drag=.065+.07*lifeRoll;
    float lengthLimit=(.99-.115*delay+.13*bendRoll)*reach[volley];
    float travel=lengthLimit*(1.-exp(-speed*t/lengthLimit));
    float behind=1.-float(part)/31.;
    float stroke=(.06+1.02*speed)*(.36+.64*smoothstep(0.,2.,t))*exp(-drag*t*.65);
    float d=max(0.,travel*ripple-stroke*behind);
    float kink=(bendRoll-.5)*(.021+.12*d)*sin(d*(7.+7.*lifeRoll));
    float curl=curlStrength[volley]*smoothstep(.04,.64,d)*sin(2.*angle+4.8*d-.31*age+float(volley));
    vec2 contact=vec2(signX*(.45-.13*lifeRoll),-.018+(bendRoll-.5)*.13)*plateScale;
    vec2 pos=contact+dir*d+perp*(kink+curl);
    // Only the heavier, slower embers fall appreciably before burning out.
    pos.y-=.00042*t*t*(.30+lifeRoll);
    x=pos.x; y=pos.y;
    float maximumLife=lifetime[volley]-4.;
    float life=maximumLife*(.50+.50*lifeRoll);
    float extinguish=1.-smoothstep(life*.63,life,t);
    alpha=age>=delay?extinguish*(.60+.40*(1.-behind)):0.;
}
vec2 xy=tangent*x+normal*y;
particle.velocity=(vec3(xy,clamp(alpha,0.,1.))-particle.position)*min(60.,1./max(doc.delta,.00001));
