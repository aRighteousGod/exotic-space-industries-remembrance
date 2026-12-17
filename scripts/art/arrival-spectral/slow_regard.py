"""The Slow Regard. One camera-facing coordinate system for the globe, scales and torn lids."""
import numpy as np

from choreography import Frame, ease, noise, xyz


ISO = np.sqrt(.5)
TAU = 2*np.pi
CENTER = np.array([-.08, 1.63, .12])
GLOBE = .62
IRIS = .345
PUPIL_TRAVEL = -.142
FLANK = True
LID_ID_OFFSET = 1 << 30


def world(x, up, depth):
    return xyz(x, ISO*(up-depth), ISO*(up+depth))


def angle_at(frame):
    # Shoulder the weight into the turn gradually; the 45-degree pose lands near f128.
    t = np.clip((frame-33)/159, 0, 1)**1.45
    return np.deg2rad(80*(1-t*t*(3-2*t)))


def eye_point(x, y, z, angle, size):
    c, s = np.cos(angle), np.sin(angle)
    return world(CENTER[0]+size*(c*x-s*z), CENTER[1]+size*y, CENTER[2]+size*(s*x+c*z))


def rim_radius(phi):
    # One asymmetric bite stays on the same physical sector throughout the turn.
    delta = np.angle(np.exp(1j*(phi-.32)))
    return IRIS*(1-.32*np.maximum(0, 1-np.abs(delta)/.28))


def iris_response(eye_frame, phi, depth):
    # The pupil stays circular. A delayed band of tissue beside the old nick
    # yields to the pull as the lower lid rises, then retains the new shape.
    half_cos = .5 + .5*np.cos(phi - .08)
    progress = ease(159,191,eye_frame)
    local = ease(164 + 9*half_cos,192,eye_frame)
    return PUPIL_TRAVEL * ((1-depth)*progress + .65*depth*(1-depth)*(local-progress))


def tear(points, frame, size):
    # Work in projection so the same blow separates front and back meridians.
    # Their edges pile up along a bent lip and leave a real hole through both.
    x = points[:,0]-CENTER[0]
    y = ISO*(points[:,1]+points[:,2])-CENTER[1]
    for side, start, peak, close, end, height in (
            (1, 50, 68, 73, 95, -.12), (-1, 112, 131, 140, 163, .14),
            (-1, 177, 191, 201, 220, .14), (-1, 231, 242, 275, 283, .14)):
        if not start < frame < end:
            continue
        span = np.exp(-((side*x-.44*size)/(.195*size))**4)
        seam = y-size*height-.31*(side*x-.44*size)
        late = 5*np.exp(-(seam/(.10*size))**2)
        pull = ease(start,peak,frame)*(1-ease(close+late,end+late,frame))
        lip = np.where(seam>=0,1.,-.64)
        shift = size*.21*pull*lip*span*np.exp(-(seam/(.205*size))**2)
        points[:,0] += .32*side*shift
        points[:,1:] += (ISO*shift)[:,None]
    return points


def lid_margin(x, lower, frame):
    # The eyelid has one continuous inner margin even between individual scales.
    # Keep a full dark pupil within the central slit and more exposed copper at its shoulders.
    side = -1 if lower else 1
    seat = ease(159 if lower else 145,190 if lower else 186,frame)
    shoulder = np.abs(x)**1.5
    lip = (.150 if lower else .154) + .19*shoulder
    bend = (.025 if lower else -.034)*x + .006*np.sin(13*x + (1.4 if lower else .3))
    return side*(lip+.72*(1-seat))+bend


def seat_globe(points, frame, omit_lids):
    # The visible scales are finite ribbons. Tuck the rest of the globe under
    # each ribbon as its inner lip advances, or the poles show on the far side.
    x = points[:,0]-CENTER[0]
    up = ISO*(points[:,1]+points[:,2])-CENTER[1]
    shift = np.zeros_like(up)
    for role, side, first in ((3,1,145),(2,-1,159)):
        if role in omit_lids or frame < first:
            continue
        margin = lid_margin(x,role==2,frame)
        covered = np.maximum(0.,side*(up-margin))
        # Match the sphere's tangent at the margin. Further around the pole the
        # covered meridians curve back into a narrow pocket behind the lid.
        pocket = .085
        tucked = -pocket*np.expm1(-covered/pocket)
        shift += side*(tucked-covered)
    seated = points.copy()
    seated[:,1:] += (ISO*shift)[:,None]
    return seated


def lid_underside(art, lower, frame, gesture):
    if frame < (159 if lower else 145) or gesture >= 239:
        return
    side = -1 if lower else 1
    x = np.linspace(-1.08,1.08,101)[:,None]
    v = np.linspace(0,1,8)[None,:]
    q = x/2.70
    taper = 1-ease(.58,1.08,np.abs(x))
    width = (.295+.019*np.sin(8*x+side))*taper*ease(159 if lower else 145,187,frame)
    up = lid_margin(x,lower,frame)+side*width*v
    depth = .776+.027*np.sin(np.pi*v)+.009*np.sin(14*x+4*v+side)
    # Narrow into the same socket as the jaw scales. By full tooth formation
    # the lining is underneath its own gum, ready to disappear with that gum.
    mid,gap = mouth_profile(q)
    start = 204+4*(1-np.abs(q))+2.7*(q<0)
    blend = ease(start,start+27+(3 if lower else 0),gesture)
    bend = np.sin(np.pi*blend)
    xx = x+.11*q*bend
    up = (1-blend)*up+blend*(mid+side*(gap+.008*v))+.16*(np.abs(q)-.35)*bend
    depth = (1-blend)*depth+blend*(.48+.015*v)+.09*side*bend
    vertices = world(CENTER[0]+xx,CENTER[1]+up,CENTER[2]+depth).reshape(-1,3)
    row,col = np.indices((len(x)-1,v.size-1))
    first = row*v.size+col
    quads = np.stack((first,first+v.size,first+v.size+1,first+1),axis=-1)
    grain = np.sin(.34*row+1.06*col+side)+.55*np.sin(.73*row-.56*col)
    for material,which in (("soot",grain<.43),("wine",(grain>=.43)&(grain<1.07)),("iron",grain>=1.07)):
        art["surfaces"].append(dict(layer="front" if lower else "rear",material=material,
                                    vertices=vertices,faces=quads[which]))


def bank(frame, u, v, w, rank, native, near, size, held_ticks, supplemental):
    side = -1 if near else 1
    # Unequal, interleaved wakes share stretches of the rim. Each tail thins to
    # a filament inside the next wake, avoiding transverse cuts in the silhouette.
    packet = np.searchsorted([.36,.76],w)
    starts,ends = (([0,.19,.58],[.49,.83,1]) if near else
                   ([0,.29,.51],[.59,.78,1]))
    base = np.take(starts,packet)
    span = np.take(ends,packet)-base
    along = base+span*u
    # Extra scales furnish both the whole margin and the dense tissue at its center.
    along = np.where(supplemental & (v<.54),.5+.16*(2*u-1),along)
    arc = np.sin(np.pi*along)**.76
    # The bank tips arrest with the gaze. Inner folds continue moving behind them.
    t = (frame-.78*np.clip(frame-182,0,25)+.30*held_ticks)/60
    plume = np.sin(np.pi*u)**.68
    phase = 7.3*u-1.15*t+1.97*packet+.83*side
    twist = np.sin(phase)
    x = -2.65+5.3*along+.17*plume*twist
    fold = np.sin(2.3*x-.76*t+.6*side)
    up = side*arc*(.87 if near else 1.02)
    up += arc*plume*((v-.5)*(.37+.17*twist)+.18*twist)
    up += .075*fold+.035*np.sin(19*along+.9*t)
    travel = ease(48+18*along,188+8*along,frame)
    if near:
        # Only the lower bank parts. Its two lips peel apart around a traveling
        # thin place, with a few strays still bridging it.
        tip = np.exp(-((x-.72)/.92)**2)
        overshoot = .12*np.sin(np.pi*ease(185,208,frame))
        up -= tip*(.27*travel+overshoot)
        x += tip*(.29*travel+overshoot)
        crease = x-(.54+.51*ease(160,208,frame))
        peel = ease(153,199,frame)*(1-.22*ease(209,228,frame))
        x += .16*peel*np.tanh(crease/.045)*np.exp(-(crease/.65)**2)*(.42+.58*plume)
        up += .055*peel*np.tanh(crease/.09)*tip
    arrival = 1-ease(2+20*w,38+16*w,frame)
    x += side*(.42+.50*w)*arrival
    up -= (.46+.44*v)*arrival
    depth = (.32 if near else -.24)+.10*fold+.16*plume*np.cos(phase)+(v-.5)*.16*arc
    x += native[:,0]*.027
    up += native[:,2]*.023
    brace = (ease(163+6*along,188+6*along,frame) if near else ease(143,182,frame))
    corner = np.abs(2*along-1)**2
    x += brace*(.20*np.tanh(2*x)*corner-.09*(1-corner))
    target = side*(.26+.21*np.abs(x)+.065*x)*arc
    if near:
        target -= .105*arc*ease(-.20,1.15,x)
    # A sloping top lid bears down over a lower lip that rises unevenly.
    up += brace*(1-.18*corner)*(target+.48*(v-.5)*plume-up)
    # The lip margins roll towards the viewer as they cross the convex iris.
    # Ease the squeeze across its center while keeping both corners under tension.
    contact = (1-ease(210,230,frame))*np.exp(-(x/.83)**4)
    up += brace*contact*(side*(.113 if near else .083)-.22*(v-.5)*plume)
    forward = ease(151 if near else 137,178 if near else 166,frame)*contact
    depth += forward*(.875+.035*np.cos(phase)-depth)
    central = (1-ease(.58,1.08,np.abs(x)))*ease(159 if near else 145,190 if near else 186,frame)
    inner = lid_margin(x,near,frame)
    scaly = inner+side*(.006+.27*v+.029*np.sin(phase)*plume)
    up += central*(scaly-up)
    depth += central*(.836+.032*np.cos(phase)+.039*v-depth)
    points = world(CENTER[0]+x,CENTER[1]+up,CENTER[2]+depth)
    length = size*(.010+.057*rank**3)*(.38+.62*plume)*(.60+.40*arc)
    roll = side*.67*np.cos(np.pi*along)+.48*np.cos(phase)*plume+.17*fold+(v-.5)*.29
    return points,length,roll


def mouth_profile(q):
    # Corners climb along an uneven arc; the central dark pocket drops below
    # the old gaze. Upper and lower rims join at the tips of the original lids.
    q = np.clip(q,-1,1)
    mid = -.54+1.59*np.abs(q)**1.83+.13*q+.045*np.sin(5.2*q)
    gap = .65*np.maximum(0,1-q*q)**.82
    return mid,gap


def crown(q,upper,depth,across,c):
    # Five upper crowns and three lower ones. Root widths, inclinations and
    # lengths differ; the long right canine hangs beside an open black pocket.
    centers = np.array([-.79,-.48,-.12,.21,.58]) if upper else np.array([-.66,-.27,.47])
    lengths = np.array([.40,.66,.42,.48,.83]) if upper else np.array([.48,.36,.45])
    widths = np.array([.132,.117,.146,.104,.131]) if upper else np.array([.13,.149,.136])
    hooks = np.array([.072,.25,.037,-.093,-.37]) if upper else np.array([.24,.06,-.17])
    tooth = np.searchsorted((centers[1:]+centers[:-1])*.5,q)
    root = centers[tooth]
    mid,gap = mouth_profile(root)
    pointed = (tooth==1)|(tooth==4) if upper else (tooth==0)|(tooth==2)
    taper = 1-.23*depth-np.where(pointed,.72,.36)*ease(.37,1,depth)
    x = 2.70*root+2.70*widths[tooth]*across*taper+hooks[tooth]*depth**1.55
    mid,gap = mouth_profile(np.clip(x/2.70,-1,1))
    reach = 2*gap*lengths[tooth]*depth*(1-.13*np.abs(across)**1.7)
    edge = 1 if upper else -1
    y = mid+edge*(gap*.90-reach)
    y += .019*np.sin(8*across+3*tooth)*depth**3
    z = .45+.13*(1-across**2)+.06*np.sin(np.pi*depth)+.019*(c-.5)
    return x,y,z,root,tooth


def disperse(frame,p,q,d,teeth,upper,owner,tooth,grain,a,b,c):
    # Each crown owns its root and can shed its tip without taking a bite out
    # of the opposite jaw. The remaining material unravels along the gum.
    mid,gap=mouth_profile(q)
    y0=ISO*(p[:,1]+p[:,2])-CENTER[1]
    height=(y0-mid)/np.maximum(.17,gap)
    sites=np.array([-.79,-.31,.08,.58,.90])
    pockets = np.abs(q[:,None]-sites)
    # The neighboring upper and lower margins meet the same cloud at different
    # times. Offset their crests to leave a scalloped boundary around each root.
    waves = np.array([258.,260.,262.,257.,261.])+17*pockets
    waves += np.abs(height[:,None]-np.array([-.7,.8,-.65,.86,.22]))*2.8
    group=np.argmin(waves,axis=1)
    start=np.min(waves,axis=1)+1.8*np.sin(13*q+2.2*height)+1.8*c
    if teeth.any():
        group[teeth]=np.argmin(np.abs(owner[teeth,None]-sites),axis=1)
        u=teeth&upper
        l=teeth&~upper
        start[u]=np.take([258,260,263,264,253],tooth[u])
        start[l]=np.take([260,267,264],tooth[l])
        start[teeth]+=8.4*(1-d[teeth])+1.7*c[teeth]+.9*np.sin(5*a[teeth])
    span = np.maximum(8,np.minimum(np.take([23,23,21,25,22],group),286-start))
    t = np.clip((frame-start)/span,0,1)
    release = ease(.17,.98,t)
    centers = 2.70*sites[group]
    mid,_ = mouth_profile(centers/2.70)
    phase = TAU*a+1.71*group+3.06*t+b*.88
    x = p[:,0]-CENTER[0]
    y = ISO*(p[:,1]+p[:,2])-CENTER[1]
    z = ISO*(p[:,2]-p[:,1])-CENTER[2]
    x += release*(.50*(centers-x)+np.take([-.62,-.12,.21,.67,.30],group))
    y += release*(.46*(mid-y)+np.take([.71,.91,-.29,.80,1.05],group))
    x += release*(.12+.40*b)*np.cos(phase)
    y += release*(.14+.38*b)*np.sin(phase)+.46*t*t
    z += release*.38*np.cos(phase+2*c)
    vapor = ~grain | (t>.10+.18*c)
    mass = (1-ease(.32,1,t))**1.3*(1-ease(282,287,frame))
    return world(CENTER[0]+x,CENTER[1]+y,CENTER[2]+z),vapor,mass,release


def grin(art,frame,role,p,length,roll,layer,bands,color,a,b,c,h,life,crest,hide_smoke,rest=None):
    anatomy = p if rest is None else rest
    x0=anatomy[:,0]-CENTER[0]
    y0=ISO*(anatomy[:,1]+anatomy[:,2])-CENTER[1]
    # Order the transfer by the actual side of the original eye. The bright
    # inner edge of a wedge becomes the tip, its outer rim remains at the root.
    spread = {0:.40/IRIS,1:.79/GLOBE,5:.86/(IRIS*.51),6:.40/IRIS}.get(role,1/2.70)
    q = np.clip(x0*spread,-.996,.996)
    if role==4:
        q=np.clip(x0/2.06,-.99,.99)
    if role==6:
        q=np.full_like(q,-.48)
    upper = y0>=0 if role in (0,1,5) else np.full(len(q),role in (3,6,7))
    teeth = ((role==0)&(b<.88))|((role==1)&(c<.68))|((role in (2,3))&(h<.31))|(role==6)
    gum = ~teeth&((role in (0,2,3,4))|((role==1)&(c>.87)))
    d = 1-b if role==0 else a if role in (2,3) else b
    across = 2*c-1 if role in (0,2,3,6) else 2*h-1
    mid,gap = mouth_profile(q)
    edge = np.where(upper,1.,-1.)
    x=2.70*q
    y=mid+np.where(gum,edge*(gap+.12*(b-.45)),(2*b-1)*gap*.84)
    z=np.where(gum,.59+.19*h,-.22+.12*h)
    owner=q.copy()
    tooth=np.zeros(len(q),dtype=int)
    if role>=7:
        y=mid+gap*(.39*edge+.46*(b-.5)+.15*np.sin(5.2*q+2*edge))
        z=-.21+.29*np.cos(TAU*b)
    for is_upper in (False,True):
        which = teeth&(upper==is_upper)
        if which.any():
            x[which],y[which],z[which],owner[which],tooth[which]=crown(q[which],is_upper,d[which],across[which],c[which])
    # Pull up one corner before the opposite root catches. The middle follows
    # along a bowed path. Teeth form on their own margins, with a brief fossil
    # of the iris nick still visible at its future upper root.
    start=204+4*(1-np.abs(q))+2.7*(q<0)
    if role in (0,1,5,6):
        start+=2
    blend=ease(start,start+27+3*(~upper),frame)
    target=world(CENTER[0]+x,CENTER[1]+y,CENTER[2]+z)
    p=p+(target-p)*blend[:,None]
    bend=np.sin(np.pi*blend)
    p+=world(.11*q*bend,.16*(np.abs(q)-.35)*bend, .09*edge*bend)
    grain=np.full(len(q),role<7,dtype=bool)
    q_end=x/2.70
    p,vapor,mass,release=disperse(frame,p,q_end,d,teeth,upper,owner,tooth,grain,a,b,c)
    if vapor.any() and not hide_smoke:
        active=vapor&(mass>.0003)
        if active.any():
            existing=(.55+.75*h)*life if role>=7 else (.16+.37*h)*life
            curl=np.maximum(0,np.cos(TAU*a+1.6*c+2.9*release))**2
            ridge=crest*(1-release)+release*curl
            art.setdefault("smoke",[]).append(dict(xyz=p[active],mass=(mass*existing)[active],
                                                    heat=np.zeros(int(active.sum())),crest=ridge[active]))
    if role>=7:
        return
    ltarget=np.where(teeth,.014+.018*h,np.where(gum,.019+.030*h,.024+.025*h))
    l=(length+(ltarget*life-length)*blend)*(1-.64*release)
    newroll=np.where(teeth,np.pi/2-.30*q,1.15*q)
    roll=roll+blend*np.arctan2(np.sin(newroll-roll),np.cos(newroll-roll))
    layersize=xyz(l,(.38+.05*blend)*l,(.50+.07*blend)*l)
    # Individual chips turn from the old pigments to enamel as their root
    # seats. The nearly black pigment behind the crowns is the spread pupil.
    changed=blend>(.12+.76*c)
    old=~vapor&~changed
    low=0.
    for limit,material in bands:
        sel=old&(color>=low)&(color<limit)
        if sel.any():
            art.particles(layer,material,"flake",p[sel],layersize[sel],roll[sel])
        low=limit
    new=~vapor&changed
    # First an ochre root, then shaded dentin, then small warm enamel facets.
    shade=.46*d+.28*(1-np.abs(across))+.26*h
    palette=((.21,"wine"),(.35,"patina"),(.57,"pearl"),(1.01,"ivory"))
    low=0.
    for limit,material in palette:
        sel=new&teeth&(shade>=low)&(shade<limit)
        if sel.any():
            art.particles("rear",material,"flake",p[sel],layersize[sel],roll[sel])
        low=limit
    for material,where in (("glass",~teeth&~gum),("wine",gum&(h<.44)),("violet",gum&(h>=.44)&(h<.80)),
                           ("patina",gum&(h>=.80)&(h<.95)),("pearl",gum&(h>=.95))):
        sel=new&where
        if sel.any():
            art.particles("rear",material,"flake",p[sel],layersize[sel],roll[sel])


def lid_smoke(frame,a,b,c,h,native,upper,held_ticks):
    side = 1 if upper else -1
    t = (frame+.88*held_ticks)/60
    eddy = np.searchsorted([.23,.54,.78],c)
    flank = np.where(eddy<2,-1.,1.)
    front = b < (.56 if upper else .62)
    # A dense, hooked leading fold overlaps slower stock. Angular concentration
    # is fixed to the parcels: turning a uniform cylinder would look stationary.
    center = np.take([-1.86,-1.02,1.02,1.86],eddy)
    time = t*np.where(front,2.63 if upper else 2.19,.84 if upper else .67)
    phase = 1.76*np.pi*a+time*side+.94*eddy+np.where(front,.0,1.53)
    radius = (.13+.55*a)*(.84+.21*np.sin(4*a+.91*eddy))
    cx = center+.18*np.sin(.98*t+1.49*eddy)+.12*flank*np.cos(time)
    x = cx+radius*np.cos(phase)+(.22 if upper else .26)*(h-.5)
    x = np.where(front,x,center+1.65*(a-.5)+.14*np.sin(time+3*a+eddy))
    arc = np.maximum(.04,1-(np.abs(x)/2.72)**1.73)**.76
    brace = ease(145 if upper else 163,184 if upper else 195,frame)
    ceiling = arc*((1-brace)*(1.01 if upper else .96)+brace*(.31+.19*np.abs(x)+.055*x))
    section = .49+.55*radius*np.sin(phase)+.25*(h-.5)+.11*np.sin(5.4*a-1.21*t+eddy)
    section = np.where(front,section,.44+.65*(h-.5)+.16*np.sin(phase))
    y = side*ceiling*section
    # Crowd horizontally against the shell. This keeps smoke inside the narrowed
    # lids and avoids piling it into a hoop above the pupil or across the tear.
    clear = np.sqrt(np.maximum(0,.64**2-y*y))
    x = flank*(clear+np.logaddexp(0,8*(np.abs(x)-clear))/8)
    depth = np.where(front,.02,-.37)+.25*np.cos(phase)+.16*(h-.5)+.035*native[:,1]
    x += .026*native[:,0]
    p = world(CENTER[0]+x,CENTER[1]+y,CENTER[2]+depth)
    # Broken, facing scallops pick up weak cool light; the return fold falls dark.
    crest = front*np.maximum(0,np.cos(phase-.6))**2*(.24+.76*np.sin(np.pi*a)**.75)
    return p,crest


def choreograph(variant, frame, density, ids, positions, ages, bare=False, hide_smoke=False,
                omit_lids=(), hide_eye=False):
    if variant!="witness-engine" or density is not None or not 1<=frame<=336:
        raise ValueError((variant,frame,density))
    art = Frame()
    if frame in (1,336):
        return art
    # Hold the direct gaze for 48 more simulation ticks. Native particles continue
    # to age and the side eddies keep turning while the lids retain their purchase.
    held_ticks = min(48,max(0,frame-204))
    gesture = frame-held_ticks
    size = ease(1,30,gesture)
    eye_frame = min(gesture,204)
    angle = angle_at(eye_frame)
    # The 1,600 births each tick include 560 smoke parcels. Over 80 cohorts
    # that gives 44,800 volume samples and 83,200 individual scales at peak.
    identity = np.asarray(ids,dtype=np.int64)
    supplemental = identity>=LID_ID_OFFSET
    slot = (identity*313)%1600
    lid_slot = ((identity[supplemental]-LID_ID_OFFSET)*197)%393
    slot[supplemental] = np.where(lid_slot<245,574,819)
    if not bare:
        for role in (2,3):
            if role not in omit_lids:
                lid_underside(art,role==2,eye_frame,gesture)
    u,v,w,rank,tone = (noise(ids,k) for k in (1,2,3,5,7))
    native = np.tanh(positions)
    fade_age = np.where(supplemental,ages*2,ages)
    life = .60+.40*ease(0,.12,fade_age)*(1-ease(1.19,1.34,fade_age))
    for role,(first,last) in enumerate(((0,204),(204,574),(574,819),(819,967),
                                        (967,997),(997,1030),(1030,1040),(1040,1230),(1230,1600))):
        mask = (slot>=first)&(slot<last)
        ocular = role in (0,1,5,6)
        if not mask.any() or (bare and role not in (0,1,5)) or role in omit_lids or (hide_eye and ocular):
            continue
        a,b,c,h = u[mask],v[mask],w[mask],rank[mask]
        color = tone[mask]
        phi = TAU*a
        layer = "rear"
        rest = None
        if role==0:
            # Amber chips sit on the turning cap. Narrow rivulets between the
            # spokes and the single torn tooth survive around a matte pupil.
            phi += .036*np.sin(20*phi+.5*np.sin(phi*3))
            r = rim_radius(phi)*(.49+.51*b)
            r += .005*np.sin(4*phi+eye_frame*.065)
            if eye_frame > 146:
                if gesture > 204:
                    rest = eye_point(r*np.cos(phi),r*np.sin(phi),np.sqrt(GLOBE**2-r*r)+.008,angle,size)
                r = r + IRIS*iris_response(eye_frame,phi,b)
                if held_ticks:
                    # The inner strand goes taut once. The dark aperture and the
                    # outer lip stay planted throughout the long look.
                    flank_angle = np.angle(np.exp(1j*(phi-.08)))
                    fiber = np.exp(-(flank_angle/.40)**2)*4*b*(1-b)
                    r -= .012*ease(0,15,held_ticks)*fiber
            z = np.sqrt(GLOBE**2-r*r)+.008
            p = eye_point(r*np.cos(phi),r*np.sin(phi),z,angle,size)
            length = size*(.004+.013*h*h)
            color = np.clip(.54*color+.40*ease(.42,.75,b),0,.999)
            if eye_frame > 146:
                # The fixed fork rides the same physical rows as the pigment.
                # Its two branches join as they run inward towards the pupil.
                arc = np.angle(np.exp(1j*(phi-.02)))
                split = .03+.19*ease(.18,.57,b)
                branch = np.minimum(np.abs(arc-split), np.abs(arc+split))
                grit = (1-ease(.055,.145,branch))*ease(.08,.18,b)*(1-ease(.58,.78,b))
                color = np.maximum(color, .89*grit*ease(146,164,eye_frame))
            bands = ((.20,"wine"),(.38,"patina"),(.78,"copper"),(.90,"pearl"),(1,"ivory"))
            roll = phi+.16*np.sin(5*phi)
        elif role==1:
            # A spherical mantle made of individual meridian rows. The empty
            # cap is occupied by the moving iris and pupil, on this same sphere.
            mu = -.995+1.83*b
            ring = np.sqrt(1-mu*mu)
            strand = np.floor(a*21)
            phi = TAU*(strand+.23+.54*(a*21-strand)**2)/21
            wave = np.sin(4.8*mu+.061*eye_frame+strand*.79)
            phi += .12*np.sin(3.4*mu+.31*strand)+.068*wave
            radius = GLOBE+.032*wave+.016*np.sin(7*phi-eye_frame*.099)
            p = eye_point(radius*ring*np.cos(phi),radius*ring*np.sin(phi),radius*mu,angle,size)
            p = tear(p,eye_frame,size)
            length = size*(.006+.016*h*h)
            if FLANK and eye_frame > 146:
                # A desaturated patch is carried by the globe's exposed flank.
                # Irregular meridian grooves remain visible through the ash.
                flank = (ease(.36,.42,radius*ring*np.cos(phi))
                         * (1-ease(.49,.56,radius*ring*np.cos(phi)))
                         * (1-ease(.045,.15,np.abs(radius*ring*np.sin(phi)-.02)))
                         * ease(.39,.63,mu))
                color = color + (.887-color)*(.79*flank*ease(146,166,eye_frame))
            bands = ((.36,"soot"),(.60,"violet"),(.79,"iron"),(.948,"ash"),(.978,"patina"),(1,"pearl"))
            roll = phi+.43*wave
        elif role in (2,3):
            near = role==2
            p,length,roll = bank(eye_frame,a,b,c,h,native[mask],near,size,held_ticks,supplemental[mask])
            layer = "front" if near else "rear"
            bands = ((.40,"soot"),(.77,"violet"),(.92,"iron"),(.979,"patina"),(1,"ivory"))
        elif role==4:
            side = np.where(c<.55,-1.,1.)
            x = side*(.23+1.62*a)+.024*(b-.5)
            y = .05+.12*np.sin(np.pi*a)+.037*np.sin(10*a+side+.044*eye_frame)
            p = world(x,y,.05+.19*np.sin(5*a+side)+.07*(b-.5))
            length = size*(.005+.024*h*h)*(.65+.35*np.sin(np.pi*a))
            bands = ((.45,"soot"),(.80,"violet"),(.96,"ash"),(1,"pearl"))
            roll = .19*np.cos(8*a+side)
            layer = "ground"
        elif role==5:
            r = IRIS*.495*np.sqrt(b)
            if eye_frame > 146:
                if gesture > 204:
                    rest = eye_point(r*np.cos(phi),r*np.sin(phi),np.sqrt(GLOBE**2-r*r)+.007,angle,size)
                r = r + IRIS*PUPIL_TRAVEL*ease(159,191,eye_frame)*np.sqrt(b)
            p = eye_point(r*np.cos(phi),r*np.sin(phi),np.sqrt(GLOBE**2-r*r)+.007,angle,size)
            length = size*(.006+.012*h*h)
            bands = ((.82,"glass"),(1,"soot"))
            roll = phi
        elif role==6:
            r = .029*np.sqrt(b)
            p = eye_point(-.105+r*np.cos(phi),.089+.65*r*np.sin(phi),GLOBE+.005,angle,size)
            length = size*(.0025+.007*h)*(.18+.82*np.cos(angle)**3)
            bands = ((.85,"ivory"),(1,"ember"))
            roll = phi
            layer = "luminous"
        else:
            p,crest = lid_smoke(eye_frame,a,b,c,h,native[mask],role==7,held_ticks)
        if ocular and not bare and eye_frame >= 145:
            if gesture > 204 and rest is None:
                rest = p  # Tooth ownership follows the original globe meridian.
            p = seat_globe(p,eye_frame,omit_lids)
        if gesture>204 and not bare:
            old_length=np.maximum(length*life[mask],.0007) if role<7 else None
            grin(art,gesture,role,p,old_length,roll if role<7 else None,layer,
                 bands if role<7 else (),color,a,b,c,h,life[mask],crest if role>=7 else 0.,hide_smoke,rest)
            continue
        if role>=7:
            if not hide_smoke:
                mass=(.55+.75*h)*life[mask]*size
                keep=mass>.0001
                if keep.any():
                    art.setdefault("smoke",[]).append(dict(xyz=p[keep],mass=mass[keep],
                                        heat=np.zeros(int(keep.sum())),crest=crest[keep]))
            continue
        length=np.maximum(length*life[mask],.0007)
        lower=0.
        for upper,material in bands:
            chosen=(color>=lower)&(color<upper)
            if chosen.any():
                l=length[chosen]
                art.particles(layer,material,"flake",p[chosen],xyz(l,.38*l,.50*l),roll[chosen])
            lower=upper
    return art


def arrival_frame(variant, frame, density, ids, positions, life):
    return choreograph(variant,frame,density,ids,positions,life)
