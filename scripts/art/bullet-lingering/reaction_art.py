"""Shading and release timing for the four material reaction studies."""
from functools import lru_cache
import numpy as np
from variant_art import CORNERS, linear

PERIOD = {"hexafluoride":96, "compound":72, "neutron":72, "morphium":96}
RELEASE = {"hexafluoride":(24,52,96), "compound":(18,41,72), "neutron":(12,45,72)}
SURFACE = {"hexafluoride":1024, "compound":640, "neutron":640, "morphium":1024}
ALLOCATION = {"hexafluoride":3072, "compound":1024, "neutron":1024, "morphium":1024}
KINETIC_PERIOD = {"compound":72,"neutron":144,"morphium":144}
KINETIC_ALLOCATION = {"compound":2048,"neutron":1024,"morphium":1024}
# Each release has its own sheet and uses the same root as its attached lead-in.
KINETIC_RELEASES = {"compound":[(18,41,72)],"neutron":[(10,35,144),(59,37,144),(108,33,144)]}
TEAL_PERIOD = {"hexafluoride":252}
TEAL_ALLOCATION = {"hexafluoride":2048}
TEAL_RELEASES = {"hexafluoride":[(21,46,252),(112,50,252),(114,48,252),(184,55,252)]}
COLORS = {
    "hexafluoride":("24261a","605421","94a12a","d5e751","f5ffb0",
                    "743518","d4661b","ffad32","ffe285"),
    "fume":("443d39","646151","858873","9ea38a","c0c4a1"),
    "teal-folds":("163e44","246263","459481","88d8ad","cdedb7"),
    "compound":("232933","36404d","566673","8da5ae","d4e1df","fff2cf"),
    "compound-ammo":("101b1d","1f393f","0e5462","07849e","00d2fd","c9ffff"),
    "neutron":("32323f","687a94","9abbcf","c6e7f4","f1f8ea"),
    "morphium":("391c3d","622f62","935186","be70aa","eca3ce","ffe3e6"),
}

@lru_cache(maxsize=None)
def palette(name):
    return np.array([linear(value) for value in COLORS[name]])

def reaction_marks(key, variant, role, tick, poses, offset):
    kinetic = variant == "kinetic"
    teal = variant == "teal-folds"
    free = role.startswith("free")
    release = RELEASE.get(key)
    if teal:
        packet=int(role[4:] or 1)-1 if free else (0,2,3)[tick//84]
        release=TEAL_RELEASES[key][packet]
        bank=release[0]//84 if free else tick//84
    if kinetic:
        packets = KINETIC_RELEASES.get(key,[])
        if free:
            release=packets[int(role[4:] or 1)-1]
        else:
            release=next((packet for packet in packets if tick<packet[0] and
                          (key!="neutron" or tick//48==packet[0]//48)),None)
    frame = tick + release[0] if free else tick
    count = 768 if teal else SURFACE[key]
    ids = np.arange(poses.shape[1])
    if free:
        ids = ids[count:]
        if teal and bank==1:
            ids=ids[ids%2==(1 if packet==1 else 0)]
    elif not release or tick >= release[0]:
        ids = ids[:count]
    elif teal and bank==1 and tick>=TEAL_RELEASES[key][1][0]:
        ids=ids[(ids<count)|(ids%2==0)]
    points = poses[frame,ids]
    alive = points[:,2] > .003
    ids, points = ids[alive], points[alive]
    if not len(ids):
        return None
    x,y,alpha = points.T.copy()
    n = ids+.5
    u,v,w = n*.61803399%1,n*.75487767%1,n*.56984029%1
    phase = 2*np.pi*frame/(KINETIC_PERIOD[key] if kinetic else PERIOD[key])
    depth = ids*.000008
    colors = palette(key)
    if teal:
        colors=palette("teal-folds")
        sub=(frame%84)*(96/84)
        phase=2*np.pi*sub/96
        loose=ids>=count
        # The dense teal foot grounds the lip on pale terrain. Mint is reserved
        # for the outward face of a fold and breaks as its thinning film opens.
        foot=(ids%4<2)&~loose
        open_weight=np.clip(min(sub/16,(96-sub)/28),0,1)
        gleam=np.cos(2*np.pi*(u-.12)-phase)
        tone=np.where(gleam>.71,3,np.where(gleam>-.1,2,1))
        tone[foot]=np.where(w[foot]>.78,3,np.where(w[foot]>.44,2,np.where(v[foot]>.40,1,0)))
        radius=.045+.030*v
        aspect=.47+.29*w
        angle=.33+.53*np.sin(6*u+phase)
        if bank==1: angle+=open_weight*.72*np.where(ids%2,1.,-1.)
        if bank==2: angle*=1.-.64*open_weight
        # The upper comma takes light first. The veil keeps a short rolled
        # leading edge above a much thinner film, with clear gaps between lanes.
        vapor=((ids//2)%8<5)&loose
        lip=(v>.63)&loose&~vapor
        if bank==2:
            lip=loose&~vapor&((ids//2)%3==2)&(u>.42)&(u<.88)
        elif bank==1:
            lip&=(ids%2==1)|(w>.48)
        tone[loose]=np.where(w[loose]>.55,2,1)
        tone[lip]=np.where(w[lip]>.67,4,3)
        depth+=lip*.026
        radius[loose]=(.038+.030*v[loose])*(1. if bank==2 else 1.08)
        radius[vapor]=.068+.044*w[vapor]
        aspect[loose]=.47+.30*w[loose]
        aspect[vapor]=.57+.32*v[vapor]
        alpha[loose]*=np.where(lip[loose],.91,.53 if bank==2 else .72)
        tone[vapor]=np.where(w[vapor]>.85,3,np.where(v[vapor]>.45,2,1))
        radius[foot]=.063+.052*v[foot]
        aspect[foot]=.62+.30*w[foot]
        alpha[foot]*=.83
        fold=~(foot|loose)
        ripple=.5+.5*np.sin(19.*u[fold]-2.*phase+.42*np.sin(8.*u[fold]))
        alpha[fold]*=.53+.43*ripple
        tone[fold]=np.where((ripple>.80)&(v[fold]>.60),3,tone[fold])
    elif key == "hexafluoride":
        # Only the narrow inner rim catches a moving reflection. Amber belongs
        # to the rising tips; the downward runs carry the cooler acid color.
        turn = 2*np.pi*u
        glint = np.cos(turn-phase-.62)
        tone = np.where(glint>.83,4,np.where(glint>.40,3,np.where(v>.57,2,0)))
        radius = .036+.025*w
        aspect = .51+.27*v
        angle = turn+np.pi/2
        runs = (ids>=538)&(ids<750)
        tone[runs] = np.where(v[runs]>.78,4,np.where(w[runs]>.37,2,1))
        angle[runs] = 1.52+.12*np.sin(u[runs]*5)
        flame = (ids>=750)&(ids<1024)
        height = (u+frame/np.where(ids%2==0,32.,24.))%1.
        tone[flame] = np.where(height[flame]>.68,6,np.where(v[flame]>.75,8,7))
        radius[flame] = (.061+.022*w[flame])*(1-.53*height[flame])
        angle[flame] = 1.48+.22*np.sin(6*height[flame]+phase*2)
        aspect[flame] = .38+.20*v[flame]
        fume = ids>=1024
        # Sparse wider kernels bind the wisps without filling their open cores.
        radius[fume] = .027+.025*w[fume]+.021*(ids[fume]%13==0)
        aspect[fume] = .41+.37*v[fume]
        angle[fume] = .52+.66*np.sin(6*y[fume]+phase)
        alpha[fume] *= .75
        vapor_tone = np.clip((2.2+1.05*np.sin(7*y-3*x-.046*frame)+.9*w).astype(int),0,4)
        tone[fume] = 0
    elif key == "compound":
        if kinetic: colors=palette("compound-ammo")
        along = .94*x+.34*y
        across = -.34*x+.94*y
        sweep = np.clip((frame-2)/20,0,1)
        facet = abs(across-.12*along-(-.12+.26*sweep))
        scar = (along>.01)&(along<.48)&(across>.045)&(v>.66)&(frame>=15)&(frame<63)
        tone = np.where(facet<.020,4,np.where(across>.13,3,np.where(across>0,2,1)))
        tone[scar] = np.where(w[scar]>.69,5,4)
        radius = .042+.037*w
        aspect = .31+.28*v
        angle = np.full(len(ids),.34)
        chips = ids>=640
        t = np.clip((frame-18)/40,0,1)
        chip_angle = np.where(ids%2==0,.49+3.45*t,-.34-4.80*t)
        angle[chips] = chip_angle[chips]
        tone[chips] = np.where(v[chips]>.75,5,np.where(np.cos(chip_angle[chips]*2)>.3,3,1))
        radius[chips] = .038+.018*w[chips]
        if kinetic:
            # One broad petrol face carries the cyan edge. Individual filings
            # alternate between a turquoise face and their dark narrow edge.
            tone[~chips]=np.where(facet[~chips]<.044,4,np.maximum(tone[~chips],2))
            tone[scar]=np.where(w[scar]>.84,5,4)
            grains=ids>=1024
            g=(ids[grains]-1024)%31+.5
            turn=.27+2.67*(g*.41421%1)+t*(1.+4.*(g*.618034%1))
            glint=np.cos(2*turn)
            tone[grains]=np.where(glint>.69,5,np.where(glint>-.40,4,2))
            angle[grains]=turn
            radius[grains]=.028+.021*w[grains]
            aspect[grains]=.39+.27*v[grains]
    elif key == "neutron":
        track = ids>=640
        pulse = np.clip(1-abs(frame-5)/6,0,1)
        if kinetic: pulse=np.clip(1-abs((frame%48)-(7 if frame//48==1 else 4))/6,0,1)
        # A dark seed persists between short hits. The condensation carries
        # more light than the spent seed and stays legible over pale terrain.
        tone = np.where(track,np.where(w>.67,4,np.where(v>.50,3,1)),
                        np.where((w>.52)&(pulse>.15),4,0))
        radius = np.where(track,.028+.023*w,.030+.021*w)
        aspect = np.where(track,.39+.28*v,.59+.25*v)
        angle = np.where((ids-640)%5<3,.38,.83)
        if kinetic:
            strand=(ids-640)%10
            angles=((.32,.84,.84),(2.65,-2.48,-2.48),(-.62,-.22,.55))[frame//48%3]
            angle=np.where(strand<6,angles[0],np.where(strand<9,angles[1],angles[2]))
            if role=="free3":
                # The fan's secondary arm and isolated echo have fewer IDs.
                # Broaden their condensation film so both survive game scaling.
                offshoot=strand>=6
                radius[offshoot]=.058+.026*w[offshoot]
                aspect[offshoot]=.56+.21*v[offshoot]
                tone[offshoot]=np.where(w[offshoot]>.51,4,np.where(v[offshoot]>.32,3,1))
                alpha[offshoot]=np.minimum(1,alpha[offshoot]*1.85)
        alpha[~track] *= .41+.58*pulse
    else:
        pad = ids<240
        # The fibers have separate dark and pearly sides. One moving tip can
        # fold into the middle knot while the other two knots remain distinct.
        tone = np.where(pad,np.where((u<.5)&(w>.52),4,np.where(v>.67,2,1)),
                        np.where((ids//7)%4==3,4,np.where((ids//7)%4==0,1,2)))
        radius = np.where(pad,.047+.028*w,.043+.019*v)
        angle = np.where(ids%7<3,.68+.26*np.sin(5*u+phase),-.54+.53*np.cos(4*u+phase))
        aspect = np.where(pad,.66+.22*v,.26+.19*w)
        depth += (tone>=4)*.014
        if kinetic:
            # A traveling pearl on the active arm makes the planted pads, the
            # passing tension and the regrip readable over a dark shell.
            sub=frame%48
            leader=(~pad)&(abs(u-np.clip((sub-4)/28,0,1))<.10)&((ids%7<3)==(frame//48==2))
            tone[leader]=np.where(w[leader]>.50,5,4)
    rgb = colors[tone]
    shoulder = colors[np.maximum(tone-1,0)]
    if key == "hexafluoride" and not teal:
        rgb[fume] = palette("fume")[vapor_tone[fume]]
        shoulder[fume] = palette("fume")[np.maximum(vapor_tone[fume]-1,0)]
    axis = np.column_stack((np.cos(angle),np.sin(angle)))*radius[:,None]
    cross = np.column_stack((-axis[:,1],axis[:,0]))*aspect[:,None]
    xyz = np.empty((len(ids),4,3),np.float32)
    xyz[:,:,:2] = (np.column_stack((x,y))[:,None]+offset+
                  axis[:,None]*CORNERS[None,:,0,None]+cross[:,None]*CORNERS[None,:,1,None])
    xyz[:,:,2] = depth[:,None]
    return xyz,np.column_stack((rgb,np.clip(alpha*1.15,0,1))),np.column_stack((shoulder,alpha*.68))
