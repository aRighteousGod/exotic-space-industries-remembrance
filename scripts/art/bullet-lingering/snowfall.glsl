// Slots 0 and 1 are large flakes, 2 and 3 are small ice grains.
// Slots 4 onward carry the flattened condensation folds. Z carries the
// actual solver phase so fading and facet growth stay attached to each seat.
float n = mod(float(particle.id), 32.0);
float h = fract(n * .618034 + .19);
float side = mod(n, 2.0) < 1.0 ? -1.0 : 1.0;
float offset = n < 2.0 ? 36.0 * n : mod(n * 19.0 + 5.0, 72.0);
float tick = floor(doc.time * 60.0 + .5) - 24.0;
float age = mod(tick + offset, 72.0) / 72.0;
float angle = 6.2831853 * age;
vec2 p;
if (n < 4.0) {
    // A short lift off the shell, a long sideways drift, then a slow fall.
    float drift = 1.0 - pow(1.0 - age, 1.55);
    p.x = side * (.10 + .12*h + (.63 + .26*h)*drift);
    p.x += .086 * sin(angle + .9*n) * sin(3.14159265*age);
    p.y = .12 + .12*cos(1.8*n) + (.27 + .23*h)*sin(3.14159265*age)
          - (.10 + .20*h)*age*age;
} else {
    // Each condensation packet grows at its own seat and dies there before
    // recycling. The next site is already exhaling during the handoff.
    int site = int(mod(n-4.0,6.0));
    vec2 source = vec2(.22,-.06), end = vec2(.85,-.18);
    float birth = 0.0, duration = 69.0, bow = .12;
    if (site==1) {
        source=vec2(-.24,.18); end=vec2(-.76,.48);
        birth=32.0; duration=73.0; bow=.10;
    } else if (site==2) {
        source=vec2(.03,-.23); end=vec2(.38,-.73);
        birth=71.0; duration=68.0; bow=-.13;
    } else if (site==3) {
        source=vec2(.27,.19); end=vec2(.81,.41);
        birth=105.0; duration=73.0; bow=.09;
    } else if (site==4) {
        source=vec2(-.23,-.19); end=vec2(-.85,-.49);
        birth=145.0; duration=69.0; bow=.08;
    } else if (site==5) {
        source=vec2(-.08,.23); end=vec2(-.24,.78);
        birth=179.0; duration=76.0; bow=-.12;
    }
    age = min(1.0,mod(tick-birth,216.0)/duration);
    vec2 delta = end-source;
    p = source + delta*smoothstep(0.0,1.0,age)
        + bow*normalize(vec2(-delta.y,delta.x))*sin(3.14159265*age);
    p.y -= .08*age*age;
}
particle.velocity = (vec3(p, age) - particle.position) *
                    min(60.0, 1.0/max(doc.delta, .00001));
