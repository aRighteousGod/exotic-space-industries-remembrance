// Six surface sites shape a single liquid sheet. Four staggered releases
// sample the same liquid tips at necking time. Each records its root and head.
int n=int(mod(float(particle.id),32.0));
float tick=mod(floor(doc.time*60.0+.5)-24.0,240.0);
int event=int(mod(float(max(0,n-6)),4.0));
float births[4]=float[4](221.0,43.0,103.0,163.0);
float lives[4]=float[4](86.0,90.0,83.0,86.0);
vec2 winds[4]=vec2[4](vec2(-.35,.73),vec2(.34,.76),vec2(-.49,.59),vec2(.38,.62));
float elapsed=mod(tick-births[event]+240.0,240.0);
float age=min(1.0,elapsed/lives[event]);
int lobe=n<6 ? n : (mod(float(event),2.0)<.5 ? 0 : 5);
float sampleTick=n<6 ? tick : mod(births[event]+min(elapsed,12.0),240.0);
// Open hook, spreading fork, folded loop, broken S, and a low flowing tongue.
vec2 knots[30]=vec2[30](
    vec2(-.54,-.18),vec2(-.43,.11),vec2(-.19,.25),vec2(.09,.19),vec2(.29,-.04),vec2(.08,-.23),
    vec2(-.64,.16),vec2(-.40,.31),vec2(-.20,.06),vec2(.08,-.16),vec2(.42,-.09),vec2(.57,.11),
    vec2(-.33,.04),vec2(-.34,.31),vec2(.00,.42),vec2(.33,.19),vec2(.24,-.13),vec2(-.13,-.16),
    vec2(-.50,-.25),vec2(-.32,-.34),vec2(-.03,-.15),vec2(.08,.17),vec2(.34,.32),vec2(.58,.25),
    vec2(-.51,.40),vec2(-.48,.14),vec2(-.31,-.12),vec2(.09,-.33),vec2(.35,-.27),vec2(.48,-.41));
float stepPhase=sampleTick/48.0;
int pose=int(floor(stepPhase));
vec2 point=mix(knots[6*pose+lobe],knots[6*((pose+1)%5)+lobe],smoothstep(0.0,1.0,fract(stepPhase)));
float t=6.2831853*sampleTick/240.0;
point+=vec2(.07*sin(2.0*t+.8*lobe),.065*cos(3.0*t+1.1*lobe));
float radius=.17+.041*cos(2.0*t+.95*lobe)+.027*sin(3.0*t-1.8*lobe);
for(int j=0;j<4;j++){
    int tip=(j%2==0) ? 0 : 5;
    if(lobe==tip){
        float local=mod(sampleTick-births[j]+240.0,240.0);
        radius*=1.0-.81*smoothstep(2.0,18.0,local)*(1.0-smoothstep(27.0,51.0,local));
    }
}
float channel=radius;
if(n>=6){
    vec2 wind=winds[event];
    vec2 tangent=normalize(vec2(wind.y,-wind.x));
    float handed=(event%2==0) ? -1.0 : 1.0;
    point+=normalize(wind)*radius*.78;
    if(n>=10){
        point+=wind*(.12+.88*smoothstep(0.0,1.0,age))
              +tangent*handed*(.19*sin(3.14159265*age));
    }
    channel=age;
}
particle.velocity=(vec3(point,channel)-particle.position)*min(60.0,1.0/max(doc.delta,.00001));
