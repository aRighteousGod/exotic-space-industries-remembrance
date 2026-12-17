"""Orthographic material geometry drawn around the evaluated NeXus particles."""
from math import atan2, cos, hypot, pi, sin
import numpy as np
from corrosive_ink import corrosive_ink, vapor_curl

TAU = 2*pi
DURATIONS = dict(compound=102, corrosive=96, cryo=108, oxyfluoride=84,
                 morphium=180, hexafluoride=120, arc=54, neutron=180)
PALETTES = {
    "cryo": ("234067","6098c7","b2e8fc","f2fcff"),
    "arc": ("292053","4b51c6","93b3ff","effbff"),
    "hexafluoride": ("174d50","3c998f","81debd","d7ffe1"),
    "compound": ("254655","527c91","8fd5dc","ecffff"),
    "corrosive": ("344124","7d9a37","bee956","e9ffac"),
    "oxyfluoride": ("82391a","d36b1e","ffbc46","fff2bd"),
    "morphium": ("40205d","79399e","cf6be8","ffd0ff"),
    "neutron": ("253557","527bb3","a8d7f5","f5fbff"),
}
NATIVE_FIELDS = {"cryo": "native-cryo-mist-sites", "corrosive": "native-corrosive-ink"}

# First world-space pose, ticks between births, remaining lifetime. The first
# pose uses the same native slot and camera origin as the last attached pose.
RELEASES = {
    "cryo": ((13,72,59),(49,72,59),(42,72,59)),
    "corrosive": ((1,240,66),(63,240,70),(123,240,63),(183,240,66)),
}

def sheet_counts(key, period):
    counts = {"primary": period, "accent": DURATIONS[key]}
    for slot, (_, _, lifetime) in enumerate(RELEASES.get(key, ())):
        counts[f"release-{slot+1}"] = lifetime
    return counts

def rgb(code):
    return tuple(((int(code[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))

class Geometry:
    def __init__(self):
        self.xyz=[]; self.colors=[]; self.faces=[]
        self.offset=(0,0); self.depth=0; self.opacity=1

    def polygon(self, pts, cols, alphas):
        start=len(self.xyz)
        self.depth+=.00002
        x,y=self.offset
        self.xyz.extend((x+px,y+py,self.depth) for px,py in pts)
        self.colors.extend((*c,a*self.opacity) for c,a in zip(cols,alphas))
        self.faces.append(tuple(range(start,start+len(pts))))

    def streak(self, a,b,w,colors,alpha=1):
        dx,dy=b[0]-a[0],b[1]-a[1]
        length=max(.00001,hypot(dx,dy)); nx,ny=-dy*w/length,dx*w/length
        shoulder=(a[0]+dx*.36,a[1]+dy*.36)
        l=(shoulder[0]+nx,shoulder[1]+ny); r=(shoulder[0]-nx,shoulder[1]-ny)
        self.polygon([a,l,b],[colors[0],colors[1],colors[2]],[alpha]*3)
        self.polygon([a,b,r],[colors[1],colors[2],colors[0]],[alpha]*3)

    def disk(self,x,y,rx,ry,colors,alpha=1,soft=False):
        n=12
        rim=[(x+rx*cos(TAU*j/n),y+ry*sin(TAU*j/n)) for j in range(n)]
        center=(x-rx*.27,y+ry*.32)
        for j in range(n):
            self.polygon([center,rim[j],rim[(j+1)%n]],[colors[2],colors[0],colors[0]],
                         [alpha,0 if soft else alpha,0 if soft else alpha])

    def line(self,points,w,color,alpha=1):
        for a,b in zip(points,points[1:]):
            dx,dy=b[0]-a[0],b[1]-a[1]; norm=max(.0001,hypot(dx,dy))
            u,v=-dy*w/norm,dx*w/norm
            self.polygon([(a[0]+u,a[1]+v),(a[0]-u,a[1]-v),(b[0]-u,b[1]-v),(b[0]+u,b[1]+v)],
                         [color]*4,[alpha]*4)


# Start tick, source/destination NeXus particle IDs, pilot ticks, leader ticks,
# and signed bend. The lower-right seat is revisited from an interior crease.
ARC_HOPS = (
    (0, 6, 13, 2, 3, .15),
    (8, 13, 25, 1, 4, -.13),
    (19, 25, 2, 1, 2, .18),
    (26, 2, 18, 1, 2, -.17),
    (32, 18, 25, 1, 3, .11),
    (40, 25, 6, 1, 2, .12),
)

def arc_relay(g, role, tick, particles, colors):
    dark, mid, light, hot = colors
    phase = tick % 48
    start, source, target, pilot, travel, bend = next(hop for hop in reversed(ARC_HOPS) if hop[0] <= phase)
    age = phase - start
    # Each seat is attached to the same simulated particle throughout the loop.
    a, b = particles[[source, target], :2] * (1.26, 1.18)
    span = b - a
    normal = np.array((-span[1], span[0]))
    points = [a, a + .28*span + bend*normal, a + .49*span - .82*bend*normal,
              a + .70*span + .56*bend*normal, b]
    since_touch = age - (pilot + travel - 1)
    if role == "accent":
        # The one-shot adds a surface glint under the first receiving seat.
        # Its bright edge meets the same contact as the primary on the same tick.
        if tick != phase or start or since_touch not in (0, 1, 2):
            return
        energy = (1., .70, .32)[since_touch]
        foot = b - .23*span + (0., -.065)
        g.streak(foot, b, .053*energy, (mid, light, hot), energy)
        g.disk(*b, .14*energy, .080*energy, (mid, light, hot), .84*energy, True)
        return

    # A single traveling leader writes progressively more of the kinked channel.
    # Extinguish the entire channel before the next departure.
    head = a if age < pilot else b
    strength = .51
    if age >= pilot and since_touch <= 1:
        progress = min(1., (age - pilot + 1) / travel)
        index = min(3, int(progress*4))
        head = points[index] + (points[index+1]-points[index]) * (progress*4-index)
        path = points[:index+1] + [head]
        if since_touch >= 0:
            strength = (1., .84)[since_touch]
        else:
            strength = .70
        g.line(path, .057, dark, .88)
        g.line(path, .040, mid, .96)
        g.line(path, .019 if since_touch >= 0 else .014, hot)
    elif since_touch >= 2:
        strength = max(.51, .73 - .20*(since_touch-2))
    # The contact holds through the dark gap between edges. Its violet footprint
    # and white pinprick remain readable over both pale sand and dark carapace.
    radius = .09*strength
    g.disk(*head, radius*1.9, radius*1.35, (dark, mid, light), .80, True)
    g.disk(*head, radius, radius*.73, (mid, light, hot))
    g.disk(*head, radius*.48, radius*.41, (light, hot, hot))


def arc_ions(g,particles,tick,colors):
    """Draw the higher-count study's individually solved ions under the November leader."""
    extra=particles[32:]
    live=np.flatnonzero(extra[:,2]>.015)
    if not len(live): return
    xy=extra[live,:2]+g.offset
    strength=np.clip(extra[live,2],0,1)
    phase=tick%48
    start,source,target,pilot,travel,bend=next(h for h in reversed(ARC_HOPS) if h[0]<=phase)
    touch=phase-start-pilot-travel+1
    if touch in (0,1,2):
        tip=live%6>=4
        a,b=particles[[source,target],:2]*(1.26,1.18)
        span=b-a
        incoming=-.30*span+.56*bend*np.array((-span[1],span[0]))
        radial=extra[live[tip],:2]-b
        alignment=(radial@incoming)/np.maximum(1e-8,np.linalg.norm(radial,axis=1)*np.linalg.norm(incoming))
        # A few backlit grains briefly retrace the incoming edge at touchdown.
        # By the third frame the archived pinprick again owns the contact.
        strength[tip]*=(.04+.96*np.clip((alignment-.35)/.65,0,1)**2)*(1.,.43,.075)[touch]
    fraction=np.mod((live+.5)*.7548777,1.)
    radius=(.021+.031*fraction)*(.71+.29*strength)
    angles=np.arange(8)*TAU/8
    rim=np.column_stack((np.cos(angles),np.sin(angles)*.82))
    geom=np.empty((len(live),9,3))
    geom[:,0,:2]=xy
    geom[:,1:,:2]=xy[:,None,:]+rim[None,:,:]*radius[:,None,None]
    geom[:,:,2]=(g.depth+live*.000005)[:,None]
    shade=np.empty((len(live),9,4))
    palette=np.asarray(colors)
    tone=np.where(live%11==0,3,np.where(live%3==0,2,1))
    shade[:,0,:3]=palette[tone]
    shade[:,1:,:3]=palette[np.maximum(0,tone-1),None,:]
    shade[:,0,3]=strength*.92
    shade[:,1:,3]=0.
    first=len(g.xyz)
    g.xyz.extend(geom.reshape(-1,3))
    g.colors.extend(shade.reshape(-1,4))
    for i in range(len(live)):
        start=first+i*9
        g.faces.extend((start,start+1+j,start+1+(j+1)%8) for j in range(8))
    g.depth+=.006


def snow_crystal(g, x, y, radius, angle, squash, age, colors):
    dark, mid, light, hot = colors
    # Give the seed a moment on the shell before the two rows of barbs clear it.
    unfold = min(1., max(0., (age-.045)/.14))
    alpha = min(1., age/.045, (1.-age)/.21)
    radius *= .30 + .70*unfold
    for arm in range(6):
        a = angle + arm*pi/3
        def point(along, across=0.):
            return (x + radius*(along*cos(a)-across*sin(a)),
                    y + radius*squash*(along*sin(a)+across*cos(a)))
        tip = point(1.)
        # Opposite faces catch different light. At delivery size the blue facet
        # carries the silhouette on sand and the pale facet catches against grass.
        ridge = point(.53)
        g.polygon([point(0.),point(.48,.13),tip,ridge],
                  [mid,light,hot,light],[alpha]*4)
        g.polygon([point(0.),ridge,tip,point(.48,-.15)],
                  [dark,mid,light,mid],[alpha]*4)
        for side in (-1,1):
            g.streak(point(.45),point(.78,.29*side*unfold),.092*radius,
                     (mid,light,hot) if side==1 else (dark,mid,light),alpha)
    g.disk(x,y,radius*.24,radius*.21,(mid,light,hot),alpha)


MIST_X, MIST_Y = np.meshgrid(np.linspace(-1.,1.,29),np.linspace(-1.,1.,19))
MIST_EDGE = np.maximum(0., 1.-MIST_X**4) * np.maximum(0., 1.-MIST_Y**4)
MIST_SHADOW = np.array(rgb("405e78"))
MIST_CREST = np.array(rgb("def4f5"))

# Layout follows NeXus slots 4–9: outflow direction, depth and slope for each site.
MIST_SITES = ((1,1.13,-.11),(-1,1.02,.075),(1,.96,-.15),
              (1,1.12,.13),(-1,1.18,-.10),(-1,1.04,.055))

def cold_mist(g, seat, root, side, age, strength, height, slope):
    # Model a rolling bank in cross-section. A soft crescent of light curls
    # around a darker pocket. The trailing lobes flatten against the ground.
    x,y = seat
    phase = TAU*age + side
    q,h = MIST_X,MIST_Y
    flow = q + .10*np.sin(3.2*h+phase) + .04*np.sin(7*q+3*h-phase)
    lift = h + .16*q - .14*np.sin(5*q-phase) - .10*np.cos(8*q+phase)
    def lobe(cx,cy,rx,ry):
        return np.exp(-2.*(((flow-cx)/rx)**2 + ((lift-cy)/ry)**2))
    body = lobe(-.43,-.11,.70,.45) + lobe(-.03,.08,.63,.72) + lobe(.43,-.05,.53,.78)
    pocket = lobe(.36,.08,.29,.37)
    folds = np.clip(.44 + .55*lift + .24*np.cos(6.*flow-2.*lift-phase) - .68*pocket,0,1)
    tones = MIST_SHADOW + folds[:,:,None]*(MIST_CREST-MIST_SHADOW)
    opacity = np.clip(body,0.,1.) * (1.-.46*pocket) * MIST_EDGE
    opacity *= strength * min(1.,age/.13,(1.-age)/.18)

    reach = min(.52+.10*age, 1.25-abs(x))
    # Flatten the sinking tail close to the edge of the tile; keep a clear
    # gutter around every frame, including the last traces of condensation.
    depth = min((.29+.10*age)*height,1.23-abs(y)-abs(slope))
    origin = len(g.xyz)
    g.depth += .00002
    xx = g.offset[0] + x + side*reach*q
    yy = g.offset[1] + y + depth*h + slope*q
    # The heel clings to its emitting site as the thick fold rolls out. Late in
    # the packet's life the tail tears free while the next site's heel grows.
    hold = np.clip((-q-.05)/.82,0.,1.)**2 * min(1.,(1.-age)/.31)
    xx += hold*(root[0] - (x-.87*side*reach))
    yy += hold*(root[1] - (y-.87*slope))
    g.xyz.extend(zip(xx.ravel(),yy.ravel(),np.full(xx.size,g.depth)))
    g.colors.extend(zip(*[tones[:,:,j].ravel() for j in range(3)],(opacity*g.opacity).ravel()))
    cols = xx.shape[1]
    for row in range(xx.shape[0]-1):
        for col in range(cols-1):
            a = origin + row*cols + col
            g.faces.append((a,a+1,a+cols+1,a+cols))


def cryo_snowfall(g, role, tick, count, particles, roots, colors):
    dark, mid, light, hot = colors
    accent = role=="accent"
    life = tick/(count-1)
    for i,(side,height,slope) in enumerate(MIST_SITES,start=4):
        x,y,age = particles[i]
        root = roots[i-4]
        if 0. < age < 1.:
            if accent:
                # A smaller shelf of colder air rolls from the same active site.
                cold_mist(g,(x+.07*side,y-.11-.08*life),root,side,age,
                          .72*(1.-life)**.8,.81*height,slope-.06)
            else:
                cold_mist(g,(x,y-.045),root,side,age,.94,height,slope)
    if accent:
        return
    x,y,age = particles[3]
    opacity = min(1.,age/.10,(1.-age)/.24)
    g.streak((x-.036,y-.040),(x+.047,y+.048),.026,(mid,light,hot),opacity*.80)
    for slot,(first,period,life) in enumerate(RELEASES["cryo"]):
        if (tick-first)%period >= life:
            flake(g,slot,particles,colors)

def flake(g,slot,particles,colors):
    x,y,age = particles[slot]
    radius,angle,squash,dy = ((.262,.22,.91,0),(.224,.48,.98,0),(.115,.31,.90,-.13))[slot]
    snow_crystal(g,x,y+dy,radius,angle,squash,age,colors)

def release_pose(g,key,slot,age,poses):
    first,period,life = RELEASES[key][slot]
    if age==life-1:
        return
    particles=poses[(first+age)%period]
    colors=tuple(map(rgb,PALETTES[key]))
    g.opacity=1.
    if key=="cryo":
        flake(g,slot,particles,colors)
    else:
        x,y,phase=particles[6+slot]
        vapor_curl(g,slot,np.array((x,y)),particles[10+slot,:2],phase,colors,False)


def reaction(g,key,role,tick,count,particles,roots=None):
    dark,mid,light,hot=map(rgb,PALETTES[key])
    accent=role=="accent"
    u=tick/max(1,count-1)
    if accent and tick==count-1: return
    phase=TAU*u if accent else TAU*tick/count
    g.opacity=min(1.,(1-u)*3.2) if accent else 1.
    p=particles[:,:2]
    def chip(x,y,a,length,w,cs=(mid,light,hot),alpha=1):
        g.streak((x,y),(x+length*cos(a),y+length*sin(a)),w,cs,alpha)
    if key=="cryo":
        cryo_snowfall(g,role,tick,count,particles,roots,(dark,mid,light,hot))
    elif key=="arc":
        if not accent and len(particles)>32:
            arc_ions(g,particles,tick,(dark,mid,light,hot))
        arc_relay(g,role,tick,particles,(dark,mid,light,hot))
    elif key=="hexafluoride":
        for i in range(3 if accent else 4):
            x,y=p[i*4]; a=phase+i*2.39
            if accent:
                side=(-1 if i%2 else 1)
                x=side*(.14+u*.58)+.18*x; y=.25*y-.18+.12*u
                for j in range(14):
                    angle=.25+j*.28+side*.49*sin(phase)
                    radius=.08+.015*j
                    g.disk(x+side*radius*cos(angle),y+.64*radius*sin(angle),
                           .125+.006*j,.065+.003*j,(dark,mid,light),.25*(1-j/19),True)
                continue
            chip(x-.12,y-.06,.62,.26,.063,(dark,mid,light))
            pts=[(x+.38*(q-.5)+.10*sin(4.8*q+a),y+.12*cos(5.8*q+a)+.27*q)
                 for q in np.linspace(0,1,16)]
            for j,(xx,yy) in enumerate(pts):
                fade=sin(pi*(j+.5)/16)
                g.disk(xx,yy,.09+.045*fade,.047+.034*fade,(dark,mid,light),.19*fade,True)
            g.line(pts[3:12],.012,light,.57)
    elif key=="compound":
        for i in range(9 if accent else 5):
            x,y=p[i];a=atan2(y,x)
            if accent:
                x=x*.2+cos(a)*(.21+.62*u); y=y*.2+sin(a)*(.18+.41*u)-.35*u*u
                chip(x,y,a+u,.13-.06*u,.019)
            else:
                chip(x*.76,y*.69,a+.30,.38 if i==0 else .26,.087 if i==0 else .044,(dark,mid,hot))
                chip(x*.76,y*.69,a+.42,.16,.021,(mid,light,hot))
                if (tick+8*i)%24<6:
                    b=p[(i+3)%5]*.7
                    g.line([(x*.76,y*.69),((x+b[0])*.43,(y+b[1])*.43+.075),b],.013,hot)
    elif key=="corrosive":
        corrosive_ink(g,role,tick,count,particles,(dark,mid,light,hot),RELEASES[key])
    elif key=="oxyfluoride":
        for i in range(7 if accent else 6):
            x,y=p[i]*.90; a=i*2.39+.24*sin(phase+i)
            pulse=max(0,sin(phase*(3 if accent else 2)+i*2))
            length=(.12+.39*pulse)*(1.25 if accent else 1)
            if accent:
                x+=.1*cos(a);y+=.1*sin(a)
                length*=1.28
            else:
                pts=[(x-.19,y-.075),(x-.055,y+.025),(x+.045,y+.008),(x+.17,y+.095)]
                g.line(pts,.036,dark,.88)
                g.line(pts[i%2:i%2+2],.021,light,.55+.45*pulse)
                length*=.42
            g.disk(x,y,.14,.09,(dark,mid,mid),.44,True)
            chip(x,y,a,length,.05,(dark,mid,light))
            chip(x,y,a+.06,length*.68,.022,(mid,light,hot))
            chip(x+length*.6*cos(a),y+length*.6*sin(a),a+.46,.10*pulse,.012)
    elif key=="morphium":
        for i in range(2):
            a=phase+i*pi
            if accent:
                for j in range(3):
                    x,y=p[i*4+j];chip(x*.66+i*.14,y+.08*sin(a+j),a*.65+j,.25,.073,(dark,light,hot))
                continue
            pts=[(.48*cos(q+a)+.17*i+.10*p[i,0],(.25+.12*i)*sin(q+a+.56*sin(q-phase))
                  +.13*(q-1)+.12*p[i,1]) for q in np.linspace(.24*i,2.18-.40*i,29)]
            for j,(a1,b1) in enumerate(zip(pts,pts[1:])):
                w=(.014+.071*sin(pi*j/28)**1.8)*(1-.36*i)
                g.line([a1,b1],w,mid if i else dark)
                if 7<j<21: g.line([a1,b1],w*.45,light if i else mid)
            g.line(pts[3:19],.015,light if i else mid)
            chip(*pts[14],a+.5,.14,.046,(mid,light,hot))
    elif key=="neutron":
        for i in range(8 if accent else 6):
            age=(tick+i*11)%24
            if age>13: continue
            x,y=p[(i*3+(tick//24)*2)%24]*(1.15 if accent else .95)
            a=i*2.399+int(tick//24)*.82
            if accent:
                x=x*.42+.28*sin(phase*.50+i%2); y=y*.48
                g.disk(x,y,.080,.064,(dark,mid,hot),.83)
            length=(.19+.22*(i%3)/2)*(1.2 if accent else 1)
            alpha=(1-age/18)
            chip(x,y,a,length,.032 if i else .047,(dark,mid,hot),alpha)
            g.disk(x,y,.052,.044,(dark,mid,hot),alpha)
            g.disk(x,y,.021,.022,(light,hot,hot),alpha)
            for j in (1,2):
                d=length+j*.039
                g.disk(x+d*cos(a),y+d*sin(a),.013,.012,(mid,light,light),.68*alpha)
