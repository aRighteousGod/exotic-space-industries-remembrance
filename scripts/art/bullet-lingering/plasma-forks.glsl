// Optical overlay only. Each stem inherits a bend on the selected moving leader.
// The two frayed tips share their root. One recedes while its neighbor grows.
int fork=id%3;
float sweep=sin(1.07*float(age-pilot)+.66*float(hop));
float rootAt=(fork==0?.28:(fork==1?.62:.68))+(fork==0?.032:-.019)*sweep;
float direction=(hop%2==0?1.:-1.)*(fork==0?1.:-1.);
int seg=min(3,int(rootAt*4.));
vec2 root=mix(points[seg],points[seg+1],fract(rootAt*4.));
vec2 forward=normalize(points[seg+1]-points[seg]);
vec2 outward=vec2(-forward.y,forward.x)*direction;
float reach=(fork==0?.40:(fork==1?.23:.14))*(.92+.08*sin(float(hop)));
float grow=clamp((progress-rootAt)*4.8,0.,1.);
float curl=(.033*sin(u*5.4+float(hop))+.027*sin(u*9.+.45*float(age)))*u;
position=root+forward*(.105*u+curl)+outward*(reach*u+.024*sin(4.*u))+
    forward*((v-.5)*.011);
coverage=(conducting && u<grow && !(fork==2 && (hop%2==1 || touch!=0)))?
    (.66+.31*w)*(1.-.47*u)*(fork==0?1.:.75)*(touch==1?(fork==0?.48:.10):1.):0.;
