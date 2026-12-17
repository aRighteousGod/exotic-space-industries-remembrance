"""Frame-exact, camera-oriented choreography for the three spectral arrivals.

X is screen right, Y is horizontal depth away from the camera, Z is height.
Native birth identities keep their material, size and flow lane for life. The
few large, persistent silhouettes describe the same event at every density.
"""
from __future__ import annotations

import numpy as np


TAU = 2 * np.pi
LAYERS = ("ground", "rear", "front", "luminous")
VARIANTS = ("witness-engine", "palimpsest", "black-suture")


def ease(start, end, value):
    u = np.clip((value - start) / (end - start), 0, 1)
    return u * u * (3 - 2 * u)


def envelope(a, b, c, d, value):
    return ease(a, b, value) * (1 - ease(c, d, value))


def mix(a, b, weight):
    return a + (b - a) * weight


def noise(identity, salt):
    """Stable hash. Adding fine particles interleaves new IDs between old lanes."""
    x = np.asarray(identity, dtype=np.uint32) + np.uint32(salt * 65537)
    x ^= x >> 16
    x *= np.uint32(0x7FEB352D)
    x ^= x >> 15
    x *= np.uint32(0x846CA68B)
    x ^= x >> 16
    return x.astype(np.float64) / 4294967296


def xyz(x, y, z):
    return np.stack(np.broadcast_arrays(x, y, z), axis=-1)


def along(path, fraction):
    path = np.asarray(path, float)
    distance = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    position = np.clip(fraction, 0, 1) * distance[-1]
    return np.stack([np.interp(position, distance, axis) for axis in path.T], axis=-1)


class Frame(dict):
    def __init__(self):
        super().__init__(particles=[], curves=[], surfaces=[])

    def particles(self, layer, material, shape, pos, size, angle):
        pos = np.asarray(pos, float).reshape(-1, 3)
        if len(pos) == 0:
            return
        size = np.broadcast_to(size, pos.shape)
        visible = np.min(size, axis=1) > 0.0001
        if visible.any():
            self["particles"].append(dict(layer=layer, material=material, shape=shape,
                xyz=pos[visible], size=size[visible],
                angle=np.broadcast_to(angle, (len(pos),))[visible]))

    def curve(self, layer, material, points, radii):
        points = np.asarray(points, float)
        radii = np.broadcast_to(radii, (len(points),))
        if len(points) > 1 and radii.max() > 0.0003:
            self["curves"].append(dict(layer=layer, material=material,
                points=points, radii=np.maximum(0.00002, radii)))

    def ribbon(self, layer, material, a, b):
        """Two edges sharing a longitudinal parameter; preserve their local folds."""
        a, b = np.asarray(a), np.asarray(b)
        if np.max(np.linalg.norm(b-a, axis=1)) < .001:
            return
        vertices = np.stack([a, b], axis=1).reshape(-1, 3)
        faces = [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(a)-1)]
        self["surfaces"].append(dict(layer=layer, material=material,
                                     vertices=vertices, faces=faces))


class Stream:
    def __init__(self, ids, positions, age, density):
        ids = np.asarray(ids, dtype=np.int64)
        # The original 1x members retain the first slot of each denser cohort.
        keys = ids // density + (ids % density) * 104729
        self.u, self.v, self.w, self.h, self.m = [noise(keys, i) for i in range(1, 6)]
        self.native = np.tanh(np.asarray(positions, float).reshape(-1, 3))
        self.size = (.53 + 1.08 * self.h**2) * envelope(-.015, .09, 1.36, 1.51, np.asarray(age))

    def scatter(self, frame, pos, length, thickness, angles, groups, shape):
        length = np.broadcast_to(length, (len(self.u),)) * self.size
        thickness = np.broadcast_to(thickness, length.shape) * self.size
        size = xyz(length, thickness * .75, thickness)
        for mask, layer, material in groups:
            frame.particles(layer, material, shape, pos[mask], size[mask], angles[mask])


def witness(frame, s, t):
    opening = envelope(.02, 1.30, 3.38, 4.66, t)
    rise = ease(.02, 1.30, t)
    breath = (1 + .085*np.sin(3*t) + .036*np.sin(6.9*t))
    side = np.where(s.v < .52, 1., -1.)
    x = -2.08 + 4.16*s.u
    arc = np.sin(np.pi*s.u)**.74
    gathering = ease(.12+.58*s.w, 1.17+.18*s.w, t)
    winding = .62*np.sin(6.2*s.u+3*s.v+1.9*t)
    trailing = ease(1.42+.20*s.h, 1.52+.28*s.h, t)
    catching = envelope(1.42, 1.51, 2.04, 2.58, t)
    bunch = np.exp(-((x-.58)/.58)**2) * catching
    x += .14*np.sin(5.2*s.u+1.3*t)*opening + .23*bunch*trailing
    y = .26 + (s.w-.5)*(.65+.3*arc) + .09*np.sin(8*s.u+2*t)
    z = .24 + 1.64*rise + side*arc*(.78+.19*s.h)*breath
    z += (s.h-.5)*(.23+.52*arc) + bunch*.14*np.sin(s.u*46-2*t)
    # Two asymmetric feeder wakes. At the dart the old bank thins before it fills in.
    x += (1-gathering)*side*(.66+1.08*s.h) + .19*(1-opening)*np.sin(8*s.h+t)
    z = mix(.04+.22*s.v+.19*np.sin(3*s.u+t)**2, z, gathering)
    y += (1-gathering)*(winding+2*(s.h-.5))
    tail = ease(3.24+.45*s.h, 4.69, t)
    x += tail*(side*.66 + .25*np.sin(t+8*s.w))
    z = mix(z, .08+.23*s.h, tail)
    pos = xyz(x, y, z)
    angle = side*np.arctan(1.14*np.cos(np.pi*s.u))+.22*np.sin(10*s.w+1.4*t)
    scale = envelope(.01,.53,3.96,4.78,t)
    size = (.024+.036*s.h)*scale
    # Leave a visible pupil channel. Highlights follow a stable subset of each shoal.
    groups = [(s.m<.39,"rear","soot"), ((s.m>=.39)&(s.m<.77),"rear","violet"),
              ((s.m>=.77)&(s.m<.91),"front","iron"), ((s.m>=.91)&(s.m<.982),"rear","ivory"),
              (s.m>=.982,"luminous","ember")]
    s.scatter(frame, pos, size, size*(.24+.19*s.v), angle, groups, "flake")

    q = np.linspace(0, 1, 43)
    for bank in (-1, 1):
        xx = (-1.94+3.88*q)*opening
        a = np.sin(np.pi*q)**.78
        zz = .24+1.62*rise+bank*a*.89*breath
        center = xyz(xx, .25+.12*np.sin(5*q+bank+t), zz)
        center[:, 2] = mix(.11, center[:, 2], opening)
        width = (.032+.102*a)*opening
        lip = center+xyz(np.zeros_like(q), -.07*a*opening, bank*width*(1+.35*np.sin(24*q+t)))
        frame.ribbon("rear","violet",center,lip)
        frame.curve("rear","iron",lip,(.009+.019*a)*opening)
        # Three fractured ribs and cilia are the last traces of the Engine.
        for idx in (7, 19, 32):
            root = lip[idx]
            u = np.linspace(0,1,10)
            omen = envelope(1.14,1.44,1.58,2.17,t) if bank>0 and idx==32 else 0
            delta = xyz((.16*np.sign(xx[idx])-.17*omen)*u+.07*u*u,
                        -.13*u, bank*(.255+.08*np.sin(idx))*u*(1-.8*omen*u))
            frame.curve("rear","iron",root+opening*delta,.029*opening*(1-.84*u))
    # The leading knot stops before the back of the shoal catches up.
    dart = ease(1.418,1.503,t)
    relax = ease(2.84,3.64,t)
    watch = envelope(.61,1.25,3.20,4.18,t)
    px = -.48 + 1.17*dart - .13*relax
    pz = 1.91 + .20*dart + .065*np.sin(t*3.3)
    knot = xyz(px, -.12, pz)
    frame.particles("rear","soot","seed", [knot], [.275*watch,.115*watch,.22*watch], .12)
    frame.particles("rear","ivory","seed", [knot+xyz(.015,-.04,.025)],
                    [.175*watch,.085*watch,.105*watch], .23)
    frame.particles("luminous","ember","chip", [knot+xyz(.105,-.09,.018)],
                    [.074*watch,.035*watch,.06*watch], -.12)
    for i in range(6):
        u = np.linspace(0,1,22)
        lag = ease(1.418+.11*u,1.503+.16*u,t)
        # The head stops. Each following packet folds across the flow; open air
        # becomes visible in the vacated tail. No strand spans the old and new eye.
        bow = .17*np.sin(u*5.4-1.7*t+i*.48)*u
        pleat = .18*np.sin(12*u-8*t+i*.67)*catching*u
        points = xyz(-.48+1.17*lag-.13*relax-u*(.39+.018*i)+.055*np.sin(9*u)*catching,
                     -.10+.027*i+.13*u, pz+bow+pleat+(i-2.5)*.067*u)
        for start,end in ((0,8),(10,16),(18,22)):
            section=u[start:end]
            # Short overlapping wisps travel with the knot and separate toward the tip.
            frame.curve("rear", "ivory" if i==0 and start==0 else "violet",
                        points[start:end],(.028 if start==0 else .021)*watch*(1-.78*section))
    for i in range(5):
        u=np.linspace(0,1,19)
        a=i*2.39996
        r=(.55+1.51*u)*(1+.16*np.sin(3*u+t))
        ground=xyz(r*np.cos(a+.19*u),r*np.sin(a+.19*u),.016+.014*np.sin(np.pi*u))
        frame.curve("ground","violet",ground,.018*opening*np.sin(np.pi*u)**.7)
    last=envelope(3.65,4.03,4.39,4.67,t)
    frame.particles("luminous","ember","seed", [xyz(.31,-.28,.12)], [.068*last,.042*last,.055*last], .2)


# Open outer contour; the upper right shoulder is a separate physical piece.
SHROUD = np.array([[.12,0,2.63],[-.14,.01,2.67],[-.31,0,2.50],[-.29,0,2.31],
    [-.54,.02,2.19],[-.69,0,1.89],[-.57,.07,1.55],[-.50,.14,1.14],
    [-.34,.18,.76],[-.38,.10,.48],[-.12,.16,.68],[.04,.18,.39],
    [.19,.12,.74],[.39,.06,.53],[.41,.02,.97],[.52,0,1.24],[.55,0,1.65],
    [.66,0,1.90]])
HOOK = np.array([[.12,0,2.63],[.29,0,2.53],[.26,0,2.34],[.42,-.025,2.29],
    [.60,-.045,2.30],[.75,-.07,2.12],[.74,-.06,2.02],[.66,0,1.90]])


def shroud_pose(local, index, clock, visible):
    x,y,z=np.moveaxis(np.asarray(local),-1,0)
    lean = (.075+.045*index)*np.sin(2.85*z+clock*2.4+.6*index)
    x = x+(-1.55,.26,1.67)[index]+lean*(.2+.12*z)
    y = y+(.16,.47,.76)[index]+.12*np.sin(1.8*z+clock+index)
    z = .08+z*(.25+.75*visible)+.09*np.sin(1.8*clock+index+.5*z)*visible
    return xyz(x,y,z)


def palimpsest(frame,s,t):
    alive=envelope(.04,.85,3.87,4.76,t)
    # Accumulated dwell time prevents jumps on release.
    clock=t-sum(np.clip(t-a,0,b-a) for a,b in ((.72,.8),(1.34,1.43),(2.16,2.23)))
    enter=[envelope(.12+.18*i,.98+.23*i,3.57+.23*i,4.64+.055*i,t) for i in range(3)]
    q=np.linspace(0,1,72)
    for i in range(3):
        points=shroud_pose(along(SHROUD,q),i,clock-.20*i,enter[i])
        fray=np.sin(q*47+.8*i+clock)*.032
        ribbon=points+xyz(.038+.012*np.sin(q*23),.035+.027*np.cos(q*18),fray)*enter[i]
        frame.ribbon("rear","ash" if i<2 else "violet",points,ribbon)
        frame.curve("rear","scar",points,(.035 if i==0 else .028)*enter[i]*(.48+.52*np.sin(np.pi*q)))
        frame.curve("rear","teal" if i!=2 else "ash",ribbon,(.013 if i!=2 else .009)*enter[i])
    transit=ease(2.775,3.15,t)
    def travelling_hook(u, delay=0):
        u=np.asarray(u)
        local=along(HOOK,u)
        donor=shroud_pose(local,0,clock,enter[0])
        receiver=shroud_pose(local,1,clock-.20,enter[1])
        # A rolled packet advances nose-first. The hook remains identifiable mid-flight.
        progress=ease(2.74+.085*u+delay,3.12+.092*u+delay,t)
        rise=np.sin(np.pi*progress)
        result=mix(donor,receiver,progress[...,None])
        result[...,1]-=.30*rise
        result[...,2]+=(.32+.09*np.sin(np.pi*u))*rise
        result[...,0]+=.025*rise*np.sin(5.5*u+2.6*t)
        return result
    hook=travelling_hook(q)
    hookvis=mix(enter[0],enter[1],transit)
    moving=np.sin(np.pi*transit)
    frame.curve("rear","scar",hook,(.038+.023*moving)*hookvis*(.67+.33*np.sin(np.pi*q)))
    fold=hook+xyz(.022*np.cos(6*q),-.023,.035+.012*np.sin(6*q))*hookvis
    frame.ribbon("rear","ash",hook,fold)
    # A narrow lit ridge catches progressively when its tip reaches the receiving
    # shoulder. During flight a single matte rolled crook carries the silhouette.
    peel=1-ease(2.70+.12*q,2.78+.12*q,t)
    print_edge=ease(3.12+.092*q,3.20+.092*q,t)
    frame.curve("luminous","teal",fold,.017*hookvis*np.maximum(peel,print_edge))
    late=ease(3.27,3.66,t)*enter[2]
    latehook=shroud_pose(along(HOOK,q),2,clock-.46,enter[2])
    frame.curve("rear","ash",latehook,.019*late*(.56+.44*np.sin(np.pi*q)))
    # Native grains in the transfer preserve identity and a coherent rolled fold.
    ispacket=s.m<.48
    paper=s.m>=.89
    pos=travelling_hook(s.u, (s.h-.5)*.033)
    transferwidth=np.sin(np.pi*ease(2.75,3.22,t))
    pos+=xyz((s.v-.5)*(.11+.065*transferwidth), (s.w-.5)*.15,
             (s.h-.5)*(.12+.045*transferwidth)+.035*np.sin(7*s.u+3*t)*transferwidth)
    plume=ispacket & (s.w<.25)
    pos[plume,0]-=.42*transferwidth*(1-4*s.w[plume])**1.5
    pos[plume,2]-=.16*transferwidth*(1-4*s.w[plume])
    idx=np.minimum((s.v*3).astype(int),2)
    for i in range(3):
        mask=(~ispacket)&(idx==i)
        local=along(SHROUD,s.u[mask])
        drift=(s.h[mask]-.5)
        local+=xyz(.12*drift*np.sin(17*s.u[mask]+t),.12*(s.w[mask]-.5),.13*drift)
        pos[mask]=shroud_pose(local,i,clock-.20*i,enter[i])
    # Edge fragments outside the frozen contour continue moving during its hold.
    wisps=paper
    pos[wisps,0]+=(s.w[wisps]-.5)*.72+.16*np.sin(3*t+8*s.w[wisps])
    pos[wisps,2]+=.25*np.sin(2.2*t+11*s.u[wisps])-.15
    size=(.025+.029*s.w)*alive
    target_visibility=np.where(ispacket,hookvis,np.take(enter,idx))
    size*=target_visibility
    shade=s.h
    groups=[(shade<.36,"rear","soot"),((shade>=.36)&(shade<.74),"rear","ash"),
            ((shade>=.74)&(shade<.90),"rear","veil"),((shade>=.90)&(shade<.98),"front","violet"),
            ((shade>=.98)&~ispacket,"luminous","teal"),((shade>=.98)&ispacket,"rear","ash")]
    s.scatter(frame,pos,size,size*(.25+.17*s.v),.34*np.sin(9*s.u+t*2)+.62*transferwidth,groups,"ash")
    for i in range(3):
        u=np.linspace(0,1,37)
        ground=xyz(-1.8+3.6*u,.38*np.sin(5*u+.5*i)+.18*i,.03+.012*np.sin(np.pi*u))
        frame.curve("ground","ash",ground,.011*alive*np.sin(np.pi*u)**.8)


VEIN = np.array([[-1.78,-.72,.045],[-1.37,-.52,.075],[-1.08,-.28,.19],
    [-.87,.08,.48],[-.74,.35,.85],[-.72,.37,1.19],[-.52,.35,1.46],
    [-.36,.36,1.77],[-.47,.40,2.03],[-.22,.43,2.31],[.07,.52,2.59],
    [.21,.55,2.90],[.42,.57,3.06]])
BRANCH = np.array([[-.72,.37,1.19],[-.89,.46,1.44],[-1.15,.47,1.68],[-1.09,.46,1.89],[-1.23,.49,2.11]])
RETURN = np.array([[.42,.57,3.06],[.70,.47,2.84],[.81,.46,2.59],[.79,.40,2.35],
    [.76,.39,2.08],[.78,.35,1.80],[.73,.20,1.51],[.68,-.04,1.19],[.62,-.27,.78],
    [.50,-.49,.43],[.22,-.67,.19],[-.52,-.73,.11],[-1.38,-.67,.08],[-1.78,-.72,.045]])


def suture(frame,s,t):
    alive=envelope(.01,.57,4.54,4.78,t)
    u=np.linspace(0,1,55)
    breach=envelope(.46,1.56,3.4,4.49,t)
    lift=ease(.16,1.37,t)
    surge=ease(2.45,3.85,t)
    ebb=ease(4.18,4.65,t)
    head_fraction=.09+.91*surge
    central=along(VEIN,u)
    path=central.copy()
    path[:,2]*=lift
    recovery=1-ease(.0,.12,head_fraction-u)
    wave=np.exp(-((u-head_fraction)/.12)**2)*breach
    w=(.08+.48*np.sin(np.pi*u)**.70)*(1-.52*ease(2.8,3.55,t))
    gap=w*breach*(.18+.82*recovery)
    for side in (-1,1):
        lip=path+xyz(side*gap,.06*np.sin(15*u+side+t),.045*np.sin(12*u+side))
        fold=(.105+.24*np.sin(np.pi*u)**.77)*breach
        outside=lip+xyz(side*fold*(1+.26*np.sin(16*u+t)),
                        -.12*breach*np.sin(np.pi*u),.09*breach*np.sin(8*u+side))
        under=outside+xyz(side*fold*.32,.13*fold,-.16*fold)
        frame.ribbon("rear","wine",lip,outside)
        frame.ribbon("rear","scar",outside,under)
        frame.curve("rear","glass",lip,(.031+.043*wave)*alive)
        frame.curve("rear","copper",outside,(.016+.014*wave)*alive)
    # Ground capillaries fill from their junction outward at different times.
    for i in range(7):
        a=.81+i*.84
        r=1.32+.58*np.sin(i*2.1)**2
        fill=ease(.10+.075*i,.89+.16*i,t)
        q=u*fill
        root=np.array([-.89,.03,.028])
        rad=q*r
        cap=root+xyz(rad*np.cos(a+.19*np.sin(5*q+i)),rad*np.sin(a+.3*q),.027*np.sin(np.pi*q))
        size=(.021+.021*np.sin(np.pi*q))*(1-.74*ease(3.05,4.39,t))*alive*fill
        frame.curve("ground","glass",cap,size*(1-.75*u))
        frame.curve("ground","copper",cap[:24]+xyz(0,-.009,.014),size[:24]*.26)
    branch=along(BRANCH,u)
    recoil=envelope(2.83,3.04,3.17,3.56,t)
    branch[:,0]-=.20*u*recoil
    branch[:,2]=(branch[:,2]-.13*u*recoil)*lift
    frame.curve("rear","wine",branch,.052*breach*(1-.77*u))
    frame.curve("rear","copper",branch+xyz(0,-.018,.018),.014*breach*(1-.81*u))
    scar=along(RETURN,u)
    scar[:,2]*=lift
    scar_width=envelope(.88,2.2,4.51,4.77,t)
    frame.curve("rear","scar",scar,.048*scar_width*(.73+.27*np.sin(np.pi*u)))
    frame.curve("rear","wine",scar+xyz(.025,0,.015),.018*scar_width)
    # Distinct native fluid cohorts form a broad slipping film on both wound banks.
    lane=np.where(s.v<.57,-1.,1.)
    phase=np.clip(.03+.94*s.u+.065*np.sin(4.5*s.u+2.1*t)+.065*surge,0,1)
    center=along(VEIN,phase)
    press=np.tanh(s.native[:,0]*1.6)
    native_z=s.native[:,2]
    swelling=np.exp(-((phase-head_fraction)/.12)**2)*breach
    healed=ease(0,.12,head_fraction-phase)*surge
    span=(.10+.38*np.sin(np.pi*phase)**.85)*breach*(1-.65*healed)
    center[:,0]+=lane*(span+(.04+.19*s.w)*breach)+.05*press*breach
    center[:,1]+=(s.w-.5)*.25+.045*s.native[:,1]
    center[:,2]=center[:,2]*lift+.07*(s.h-.5)+.055*native_z*alive
    ground=s.m<.18
    a=np.floor(7*s.v)*.84+.81
    r=(.29+1.4*s.u)*(1-.48*surge)
    center[ground]=xyz(-.89+r*np.cos(a+.17*np.sin(5*s.u)),.03+r*np.sin(a+.3*s.u),.032+.045*s.h)[ground]
    # The deposited film is one connected skin. Nearby native PBD samples feed
    # its thickness; the authored lips and the hero's clear return keep their shape.
    if breach>.001 and len(phase):
        cells=np.clip(((s.native+1)*8).astype(int),0,15)
        voxel=(cells[:,0]*16+cells[:,1])*16+cells[:,2]
        neighbors=np.bincount(voxel,minlength=4096)[voxel]
        wetness=s.size*(1-np.exp(-neighbors/6))
        for bank in (-1,1):
            keep=(lane==bank)&~ground
            station=phase[keep]*(len(u)-1)
            lo=np.minimum(station.astype(int),len(u)-2)
            fraction=station-lo
            load=(np.bincount(lo,weights=wetness[keep]*(1-fraction),minlength=len(u))
                  +np.bincount(lo+1,weights=wetness[keep]*fraction,minlength=len(u)))
            load=np.convolve(load,[.12,.22,.32,.22,.12],mode="same")
            coat=(1-np.exp(-load/13.0))*np.sin(np.pi*u)**.7*breach
            # A rolling specular shoulder follows the swollen front. In its wake,
            # the trough falls back inside the fold that physically supports it.
            foot=path+xyz(bank*(gap+(.10+.12*np.sin(np.pi*u))*breach),
                          -.062*breach, .03*np.sin(12*u+bank)*breach)
            crest=foot+xyz(bank*(.018+.090*coat)*coat, -(.065+.065*wave)*coat,
                           (.050+.085*wave)*coat)
            far=foot+xyz(bank*(.035+.15*coat)*coat,-.014*coat,.015*coat)
            frame.ribbon("rear","glass",foot,crest)
            frame.ribbon("rear","wine",crest,far)
            frame.curve("rear","glass",crest,(.006+.013*wave)*coat)
    last=ease(3.90,4.66,t)
    size=(.018+.029*s.w+.012*swelling)*alive*(1-.80*last)
    near=ground & (center[:,1]<-.19)
    rare=(s.h>=.989)&(s.m>.6)&(s.u<.3)
    groups=[((s.h<.65)&~near,"rear","glass"),((s.h>=.65)&(s.h<.90)&~near,"rear","wine"),
            ((s.h>=.90)&~near&~rare,"rear","patina"),
            (near&~rare,"front","glass"),(rare,"luminous","pearl")]
    s.scatter(frame,center,size,size*(.40+.18*s.v),.7+1.35*np.sin(4*phase),groups,"bead")
    for i in range(5):
        lag=.07*i
        progress=.09+.91*ease(2.45+lag,3.85+lag,t)-.067*i
        bead=along(VEIN,max(.015,progress))
        bead[2]*=lift
        if i==0:
            bead=mix(bead,along(RETURN,ebb),ease(4.14,4.25,t))
        bead[1]-=.16
        visible=envelope(.60+.16*i,1.49+.15*i,4.62 if i==0 else 3.81+.09*i,
                         4.74 if i==0 else 4.15+.09*i,t)
        size=(.184 if i==0 else .093/(1+.11*i))*visible
        elongation=1+.34*np.sin(np.pi*surge)**4
        layer="front" if i==0 and ebb>.01 else "rear"
        frame.particles(layer,"glass","bead",[bead],[size*elongation,size*.80,size*.81],.93)
        if i==0:
            heel=bead+xyz(-.081*visible,-.090*visible,-.055*visible)
            frame.particles(layer,"patina","chip",[heel],[size*.62,size*.28,size*.45],-.32)
            glint=envelope(.40,1.2,3.95,4.23,t)
            frame.particles(layer,"copper","chip",[heel+xyz(-.018,-.018,.018)*visible],
                            [size*.30*glint,size*.12*glint,size*.16*glint],-.30)
    nick=along(VEIN,0)
    frame.particles("ground","wine","chip",[nick],[.13*alive,.055*alive,.051*alive],.17)


def arrival_frame(variant, frame, density, ids, positions, life):
    if variant not in VARIANTS or density not in (1,4,8,16) or not 1<=frame<=288:
        raise ValueError((variant,frame,density))
    result=Frame()
    if frame not in (1,288):
        stream=Stream(ids,positions,life,density)
        {"witness-engine":witness,"palimpsest":palimpsest,"black-suture":suture}[variant](
            result,stream,(frame-1)/60)
    return result
