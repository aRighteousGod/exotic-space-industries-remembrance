"""The Failed Catch, a 4.8-second Ash Inheritance choreography.

Pose stations follow the hem, hip, shoulder and hood in projected tiles.
The original shroud pattern supplies the torn silhouette. Its bones bend
independently, and one physical shoulder fragment changes owners at the ground.
"""
import numpy as np

from choreography import Frame, HOOK, SHROUD, Stream, along, ease, envelope, mix, noise, xyz


# Frame, four (horizontal, up-screen) stations, transverse cloth stretch.
DONOR = np.array([
    [2,   -2.55,.05, -1.93,.12, -1.45,.22, -1.08,.29, .52],
    [19,  -2.53,.09, -1.71,.33, -1.38,.73, -1.52,1.02, .80],
    [43,  -1.75,.12, -1.26,.96, -1.24,2.01, -1.14,2.88, 1.12],
    [59,  -1.71,.21, -1.18,1.26, -1.67,2.51, -2.22,3.04, 1.33],
    [77,  -1.64,.39, -1.51,1.61, -2.23,2.75, -2.88,2.70, 1.45],
    [96,  -1.73,.84, -2.17,1.79, -2.99,1.61, -3.16,.96, 1.53],
    [113, -1.57,1.78,-2.53,1.48, -2.68,.80, -2.26,.35, 1.42],
    [137, -1.80,2.02,-2.96,.84, -2.95,.19, -2.52,.14, 1.16],
    [167, -2.40,.91, -3.15,.35, -2.92,.19, -2.39,.58, 1.02],
    [193, -3.04,.46, -3.25,.20, -2.80,.46, -2.45,.86, .94],
    [230, -3.75,.17, -3.54,.26, -3.10,.51, -2.81,.87, .92],
    [255, -3.86,.12, -3.50,.25, -3.18,.62, -2.93,.82, .86],
    [273, -3.88,.10, -3.17,.27, -2.80,.65, -2.51,.68, .68],
    [287, -3.64,.06, -3.24,.11, -2.92,.15, -2.63,.13, .22],
], dtype=float)

SUCCESSOR = np.array([
    [2,    2.98,.05,  2.72,.13,  2.49,.18,  2.28,.20, .44],
    [27,   2.94,.12,  2.85,.47,  2.69,.97,  2.36,1.21, .71],
    [55,   2.93,.15,  2.70,.97,  2.73,1.78,  2.56,2.43, 1.02],
    [98,   2.91,.14,  2.78,.99,  2.73,1.84,  2.60,2.50, 1.10],
    [168,  2.91,.13,  2.76,.99,  2.72,1.83,  2.58,2.48, 1.08],
    [176,  2.96,.28,  2.68,1.04,  2.32,1.42,  1.98,1.28, 1.19],
    [190,  3.03,1.01, 2.21,.80,  1.79,.22,  1.43,-.10, 1.26],
    [201,  2.55,1.22, 2.10,1.36, 1.72,.70,  1.49,.17, 1.21],
    [220,  2.14,.37,  2.85,1.76,  2.48,2.75,  1.90,2.83, 1.52],
    [237,  1.94,.31,  3.14,1.83,  3.00,3.22,  2.50,3.87, 1.49],
    [254,  2.28,.49,  3.28,1.55,  3.23,2.88,  2.91,3.51, 1.32],
    [269,  2.37,1.02,  3.23,1.36,  3.60,.88,  3.41,.34, 1.16],
    [280,  2.72,1.14,  3.54,.59,  3.69,.21,  3.29,.10, .84],
    [287,  3.17,.27,  3.46,.17,  3.63,.14,  3.52,.12, .30],
], dtype=float)


def station_pose(keys, tick):
    """Cubic Hermite travel between poses, using actual frame intervals."""
    ticks, values = keys[:,0], keys[:,1:]
    t = np.clip(tick, ticks[0], ticks[-1])
    i = int(np.clip(np.searchsorted(ticks,t,side="right")-1,0,len(keys)-2))
    span = ticks[i+1]-ticks[i]
    u = (t-ticks[i])/span
    before, after = max(0,i-1), min(len(keys)-1,i+2)
    a = (values[i+1]-values[before])/(ticks[i+1]-ticks[before])
    b = (values[after]-values[i])/(ticks[after]-ticks[i])
    # The witness must remain upright until the missed catch has hit the floor.
    if keys is SUCCESSOR and i in (2,3,4):
        if i in (3,4):
            a = a*0
        if i in (2,3):
            b = b*0
    return ((1+2*u)*(1-u)**2*values[i] + u*(1-u)**2*span*a
            + u*u*(3-2*u)*values[i+1] - u*u*(1-u)*span*b)


def stage(x, up, depth):
    # Negative screen height is foreground paving. Let low pieces rest on the
    # ground even where the hem sweeps towards the camera.
    total = np.sqrt(2)*up
    y = np.minimum(depth,total-.028)
    return xyz(x,y,total-y)


class Shroud:
    """Skin the old open contour to a flexing four-station centerline."""
    def __init__(self, keys, tick, echo=False):
        stations = station_pose(keys,tick)
        self.centers = stations[:8].reshape(4,2)
        self.stretch = stations[8]
        self.tick = tick
        self.right = keys is SUCCESSOR
        self.echo = echo

    def point(self, local):
        local = np.asarray(local)
        h = np.clip((local[...,2]-.39)/2.28,0,1)
        knots = np.array([0.,.36,.74,1.])
        k = np.clip(np.searchsorted(knots,h,side="right")-1,0,2)
        u = (h-knots[k])/(knots[k+1]-knots[k])
        centers = self.centers
        slope = np.gradient(centers,knots,axis=0)
        delta = (knots[k+1]-knots[k])[...,None]
        s = u[...,None]
        p = ((1+2*s)*(1-s)**2*centers[k] + s*(1-s)**2*delta*slope[k]
             + s*s*(3-2*s)*centers[k+1] - s*s*(1-s)*delta*slope[k+1])
        tangent = (6*s*(1-s)*(centers[k+1]-centers[k])
                   + (1-s)*(1-3*s)*delta*slope[k]+s*(3*s-2)*delta*slope[k+1])
        normal = np.stack((tangent[...,1],-tangent[...,0]),axis=-1)
        normal /= np.maximum(np.linalg.norm(normal,axis=-1,keepdims=True),.001)
        time = self.tick/60
        cloth = local[...,0]*self.stretch
        cloth += (.052+.036*(1-h))*np.sin(9*h-3.7*time+1.4*local[...,0])
        p += normal*cloth[...,None]
        # A tattered rim flexes all the way around the hood, out of phase with
        # the hip. This bending survives even in a single-color silhouette.
        p[...,1] += .048*np.sin(11*local[...,0]+4*h-4.8*time)*(.35+.65*h)
        if self.echo:
            p[...,0] = 1.17 + .82*(p[...,0]-1.17) -.55
            p[...,1] = .82*p[...,1] + .42
        return stage(.91*p[...,0],p[...,1],.16+.15*h+.17*np.sin(4*h+time)+local[...,1])


def project(points):
    return np.stack((points[...,0],(points[...,1]+points[...,2])/np.sqrt(2)),axis=-1)


def fringe(pattern, q, shroud, width, tick, side=1):
    local = along(pattern,q)
    inner = shroud.point(local)
    # The torn ribbon has a broad folded face, a dark underside and intermittent
    # silver fibers. Width varies along its original cut instead of uniformly.
    wave = .53+.25*np.sin(19*q+side)+.17*np.sin(43*q-.042*tick+side)
    outer_local = local.copy()
    outer_local[...,0] += side*width*wave
    outer_local[...,2] += width*(.26*np.sin(12*q+.035*tick)+.24*np.cos(29*q))
    outer_local[...,1] -= width*(.35+.28*np.cos(18*q-.05*tick))
    return inner,shroud.point(outer_local)


def dress(frame, cloth, tick, strength, ghost=False):
    if strength < .001:
        return
    q = np.linspace(0,1,107)
    edge, rim = fringe(SHROUD,q,cloth,.53*strength,tick)
    hem = np.sin(np.pi*q)**.54
    frame.ribbon("rear","violet" if ghost else "soot",edge,rim)
    crease = mix(edge,rim,(.40+.18*np.sin(21*q-.05*tick))[:,None])
    crease[:,1] -= .075*strength*hem
    frame.ribbon("rear","ash" if not ghost else "scar",crease,rim)
    frame.curve("rear","violet",edge,(.016+.035*hem)*strength)
    for a,b in ((3,19),(22,33),(44,62),(72,87),(96,106)):
        thickness = (.016 if not ghost else .009)*strength*np.sin(np.linspace(0,np.pi,b-a))
        frame.curve("rear","veil",rim[a:b],thickness)
    # Strips lag behind the actual hem. A moving fold shows openings between
    # the tatters, particularly where the skirt comes overhead and falls back.
    previous = Shroud(SUCCESSOR if cloth.right else DONOR,tick-11,ghost)
    for i,at in enumerate((.46,.56,.65,.72)):
        root = along(SHROUD,at)
        u = np.linspace(0,1,17)
        loc = np.tile(root,(len(u),1))
        loc[:,0] += (.13+.03*i)*np.sin(3.4*u+i+.045*tick)*u
        loc[:,2] -= (.33+.085*i)*u
        current = cloth.point(loc)
        wake = mix(current,previous.point(loc),(.85*u**1.7)[:,None])
        wake[:,0] -= (.19+.08*i)*u*u*strength
        second = wake + xyz(.12*(1-u)*strength,.022*strength, .046*(1-u)*strength)
        frame.ribbon("rear","ash" if i==1 else "violet",wake,second)


def fallen_hook(q):
    # A long dog-ear comes down on one end. The pavement inside its elbow is
    # visible through the whole flight and during the wait for the successor.
    fold = np.array([[-.58,0,.33],[-.35,0,.48],[-.16,0,.37],
                     [-.20,0,.08],[-.08,0,-.14],[.18,0,-.19],
                     [.48,0,-.13],[.64,0,-.27]])
    loc = along(fold,q)
    return stage(1.49+loc[...,0],-.28+loc[...,2],-1.25+.16*q)


def hook_position(q,tick,donor,receiver):
    q = np.asarray(q)
    if tick<=112:
        return donor.point(along(HOOK,q))
    if tick>=191:
        return receiver.point(along(HOOK,q))
    landed = fallen_hook(q)
    if tick<=167:
        origin = Shroud(DONOR,112).point(along(HOOK,q))
        u = np.clip((tick-112-.9*q)/(55-.9*q),0,1)
        # Throw, then fall. A twist in the packet separates the blunt root from
        # the thin silver tip while its center crosses below the engineer.
        progress = u*(1.78-.78*u)
        # The fold opens on release, ahead of its sideways travel. Its sides
        # would merge mid-flight if the two projected shapes merely crossfaded.
        base = Shroud(DONOR,112).point(along(HOOK,.45))
        floor = fallen_hook(np.array(.45))
        center = mix(base,floor,progress[...,None])
        p = center+mix(origin-base,landed-floor,ease(112,130,tick))
        arc = np.sin(np.pi*u)
        here = project(p)
        up = here[...,1] - .93*arc + .24*np.sin(2*np.pi*u)*arc
        up += .33*(q-.45)*np.sin(2*np.pi*u)
        return stage(here[...,0]+.28*(q-.5)*arc,up,-1.53*arc-.90)
    if tick<184:
        rock = envelope(167,171,171,182,tick)
        landed[...,2] += .15*rock*q
        return landed
    return mix(landed,receiver.point(along(HOOK,q)),ease(184,191,tick))


def grains(frame,s,tick,donor,receiver,echo,alive,grain_rank=None):
    # Give the native particles different material jobs. Stable IDs and native
    # solver coordinates drive the rolling folds, wake curvature and flake size.
    packet = s.m<.24
    left = (s.m>=.24)&(s.m<.59)
    right = (s.m>=.59)&(s.m<.88)
    past = s.m>=.88
    pos = np.empty_like(s.native)
    width = np.empty(len(s.u))
    rolls = np.empty(len(s.u))
    echo_life = envelope(173,218,255,282,tick)
    gather = ease(1,40,tick)
    recoil = envelope(68,111,125,170,tick)
    heave = envelope(173,194,227,267,tick)
    for mask,cloth,activity in ((left,donor,recoil),(right,receiver,heave),(past,echo,heave)):
        u,v,w=s.u[mask],s.v[mask],s.w[mask]
        native=s.native[mask]
        time=tick/60
        q=np.clip(u+.039*np.sin(9*u-3.45*time+3*w)+.031*native[:,2],0,1)
        local=along(SHROUD,q)
        spread=(.19+.11*np.sin(np.pi*q)**.7)*(1+.68*activity)
        # Distinct dark bodies with grouped, moving shoals of ash. Ground is
        # visible between adjacent streams.
        lane=np.floor(5*v)/4-.5
        local[:,0]+=spread*(.82*lane+.54*native[:,0]+.47*np.sin(18*q-4.6*time+lane))
        local[:,2]+=.11*native[:,2]+.10*np.sin(13*q-4*time+5*w)
        local[:,1]+=.10*native[:,1]+.13*(w-.5)
        hand=cloth.point(local)
        if mask is past:
            # Before the third impression forms these same grains continuously
            # feed the two hems. They never appear as a third stationary icon.
            feed=receiver.point(local)
            hand=mix(feed,hand,echo_life)
        previous=Shroud(SUCCESSOR if cloth.right else DONOR,cloth.tick-12,cloth.echo).point(local)
        trailing=np.clip((w-.59)/.41,0,1)
        hand=mix(hand,previous,(.68*activity*trailing**2)[:,None])
        if grain_rank is not None:
            # The finest splinters peel outward off the two shoulders. They
            # breathe along the rim while the body and hood opening travel.
            fine=np.clip((grain_rank[mask]-.43)/.57,0,1)
            curl=12*u-3.8*time+1.4*native[:,1]
            wind=fine*(.18+.33*activity)*(.55+.45*np.sin(curl)**2)
            hand[:,0]+=wind*(1 if cloth.right else -1)
            hand[:,2]+=wind*(.28+.62*np.sin(curl))
        hand[:,0]+=.37*trailing*np.sin(8*u-2.7*time)+.14*native[:,0]
        hand[:,2]+=.32*trailing*np.sin(12*u-4.4*time)+.08*native[:,2]
        if tick<40:
            ground=stage(np.where(cloth.right,2.35,-2.2)+(u-.5)*1.98,
                         -.24+.44*w+.13*np.sin(5*u),-.7+.44*w)
            hand=mix(ground,hand,gather)
        pos[mask]=hand
        width[mask]=(.040+.045*s.h[mask]**1.8)*(.88+.24*trailing)
        rolls[mask]=.82*np.sin(9*q+3*time)+1.46*activity*(.45+u)+.18*native[:,1]
    q=s.u[packet]
    p=hook_position(q,tick,donor,receiver)
    airborne=envelope(111,124,154,168,tick)
    breadth=.14+.10*airborne
    w=s.w[packet]
    native=s.native[packet]
    p[:,0]+=breadth*(s.v[packet]-.5)+.05*native[:,0]
    p[:,1]+=.10*(w-.5)+.04*native[:,1]
    p[:,2]+=.11*(s.h[packet]-.5)+.04*native[:,2]
    # Only the lightest friable margins lag; the marked root stays compact.
    trail=np.clip((w-.58)/.42,0,1)**1.4
    p[:,0]-=airborne*trail*(.83+.28*q)
    p[:,2]+=.22*airborne*trail*np.sin(7*q+.07*tick)
    # Bias the powder to the convex side, leaving the folded interior bare.
    p[:,2]+=.10+.08*w
    if grain_rank is not None:
        fine=np.clip((grain_rank[packet]-.43)/.57,0,1)
        p[:,0]-=.15*airborne*fine*trail
        p[:,2]+=.09*fine*(.35+.65*np.sin(9*q-.047*tick)**2)
    pos[packet]=p
    width[packet]=.022+.027*s.h[packet]**1.5
    rolls[packet]=.55*np.sin(10*q-.05*tick)+2.2*airborne
    # Ash falls and disperses after the last lash instead of shrinking in place.
    dust=ease(255+15*s.v,286,tick)
    pos[:,0]+=dust*(.14+.39*s.w)*np.where(s.m<.59,-1,1)
    pos[:,2]-=dust*(.18+.30*s.h)
    size=alive*width
    if grain_rank is not None:
        # Keep the dog-ear and hood cut legible at 64k. Large teeth catch the
        # light, medium shavings separate the folds, and dust feathers the wake.
        size*=np.interp(grain_rank,[0,.12,.16,.42,.53,1],[1.03,.95,.65,.54,.37,.29])
        # As the receiver rises, the dust streams around the empty breast of
        # the shroud. Register the draft to its moving shoulder and leave the
        # coarsest teeth where they were thrown. The loose edge ripples in time.
        opening=envelope(200,220,250,268,tick)
        if opening:
            follow=right|past
            center=project(receiver.point(np.array([.30,0.,1.97])))
            offset=project(pos[follow])-center
            axis=project(receiver.point(np.array([.30,0.,2.14])))-center
            axis/=max(np.linalg.norm(axis),.001)
            cross=np.array([axis[1],-axis[0]])
            x,y=offset@cross,offset@axis
            phase=np.arctan2(y/.74,x/.55)
            radius=np.hypot(x/.55,y/.74)
            lip=1+.12*np.sin(3*phase-.035*tick)+.07*np.sin(5*phase+.043*tick)
            slip=(1-ease(.12,1.24*lip,radius))*opening*ease(.05,.38,grain_rank[follow])
            # Route the wake into separate folds rather than a circular rim.
            outward=(np.cos(phase)[:,None]*cross+.75*np.sin(phase)[:,None]*axis)
            displacement=outward*(slip*(.30+.28*s.w[follow]))[:,None]
            pos[follow,0]+=displacement[:,0]
            pos[follow,2]+=np.sqrt(2)*displacement[:,1]
    # Shade and flake size are independent. Let dark fibers make up the body;
    # a handful of large silver catches trace the edges against concrete.
    tone=(s.v+.57*s.w+.23*s.u)%1
    tone[packet] *= .85
    groups=[(tone<.34,"rear","soot"),((tone>=.34)&(tone<.64),"rear","violet"),
            ((tone>=.64)&(tone<.86),"rear","ash"),((tone>=.86)&(tone<.972),"rear","veil"),
            ((tone>=.972)&(tone<.992),"front","ash"),(tone>=.992,"luminous","teal")]
    s.scatter(frame,pos,size,size*(.28+.29*s.w),rolls,groups,"ash")


def arrival_frame(variant,frame,density,ids,positions,life):
    if variant!="palimpsest" or density not in (None,16) or not 1<=frame<=288:
        raise ValueError((variant,frame,density))
    art=Frame()
    if frame in (1,288):
        return art
    alive=envelope(1,25,269,288,frame)
    donor=Shroud(DONOR,frame)
    receiver=Shroud(SUCCESSOR,frame)
    echo=Shroud(SUCCESSOR,frame-17,True)
    dress(art,donor,frame,alive)
    dress(art,receiver,frame,alive*(.55+.45*ease(154,201,frame)))
    dress(art,echo,frame-17,.52*envelope(177,221,246,275,frame),True)
    q=np.linspace(0,1,61)
    root=hook_position(q,frame,donor,receiver)
    flight=envelope(111,125,181,206,frame)
    ridge=root+xyz(.029*np.cos(8*q),-.065,.065+.032*np.sin(8*q))*alive
    # Foreground crossing takes the packed spine below the engineer's boots.
    hook_layer="front" if 113<=frame<=190 else "rear"
    art.curve(hook_layer,"soot",root,(.078+.039*flight)*alive*(1-.37*q))
    art.ribbon(hook_layer,"violet",root,ridge)
    art.curve(hook_layer,"veil",ridge,(.017+.015*flight)*alive*(1-.58*q))
    contact=ease(188+8*q,204+5*q,frame)
    old=1-ease(98+8*q,113+6*q,frame)
    art.curve("luminous","teal",ridge,.025*alive*np.maximum(old,contact)*(1-.5*q))
    # Tiny damp ash impressions remain below the folding bodies. Actor center
    # remains empty while the shoulder passes in front of it.
    u=np.linspace(0,1,40)
    for side in (-1,1):
        x=side*(1.15+2.5*u)
        path=xyz(x, -.31+.31*np.sin(4.8*u+side+.016*frame), .033+.021*np.sin(np.pi*u))
        art.curve("ground","ash",path,.020*alive*np.sin(np.pi*u)**.9)
    if density is None:
        # The 64k PBD emitter lives for 80 ticks. Map its native age to the
        # shared shroud envelope and keep newborn grains physically present.
        stream=Stream(ids,positions,life*(90/80),1)
        stream.size=np.maximum(stream.size,.20+.09*stream.h)
        grain_rank=noise(ids,17)
    else:
        stream=Stream(ids,positions,life,density)
        grain_rank=None
    grains(art,stream,frame,donor,receiver,echo,alive,grain_rank)
    return art
