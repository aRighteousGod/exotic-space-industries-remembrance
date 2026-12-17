"""Timing and shading for the six selected NeXus motion studies."""
from functools import lru_cache
import numpy as np
from variant_art import CORNERS, linear

PERIOD={"arc":48,"oxyfluoride":96,"hexafluoride":96,"compound":48,"neutron":72,"morphium":96}
# Handoff tick, free lifetime, repeat cadence. Smoke starts emitting on tick 1.
RELEASE={"oxyfluoride":(1,48,16),"hexafluoride":(24,52,96),
         "neutron":(12,22,72),"morphium":(32,46,96)}
SPECTRA={
    "arc":("4c3d8d","7362bb","9285d9","beaef4","dfd9ff"),
    "oxyfluoride":("46221c","9d3513","ea5017","ff9b24","ffed9c"),
    "smoke":("353035","51464a","71676a","998c87","b9aaa2"),
    "hexafluoride":("163e44","246263","459481","88d8ad","cdedb7"),
    "compound":("26323e","4d6375","7d95a5","bed2d5","fff1da"),
    "neutron":("35344e","5d638e","91b8de","c3e8ff","fff9dc"),
    "morphium":("412541","6c396e","aa59a4","e68dd0","ffd3e8")}

@lru_cache(maxsize=1)
def seeds():
    return np.random.default_rng(71412).random((4,1024))

def selected_marks(key,variant,role,tick,poses,offset):
    secondary=role=="free"
    frame=tick+(RELEASE[key][0] if secondary and key!="oxyfluoride" else 0)
    points=poses[frame]
    ids=np.arange(1024)
    if key=="arc":
        ids=ids[32:]
    elif secondary:
        ids=ids[640:]
    elif key not in ("hexafluoride","neutron","morphium") or tick>=RELEASE[key][0]:
        ids=ids[:640]
    coverage=points[ids,2].clip(0,1)
    alive=coverage>.012
    ids,coverage=ids[alive],coverage[alive]
    if not len(ids): return None
    x,y=points[ids,:2].T
    u,v,w,j=seeds()[:,ids]
    tone=np.floor(w*4.85).astype(int)
    radius=.052+.028*v
    angle=6.28*u
    aspect=.65+.25*j
    depth=ids*.000013
    spectrum=key
    if key=="arc":
        radius=.020+.010*v
        aspect=.82+.15*w
        tone=np.where(w>.86,4,np.where(w>.48,3,2))
        coverage*=.93
    elif key=="oxyfluoride" and secondary:
        spectrum="smoke"
        radius=(.041+.074*v)*(1.+.43*tick/47)
        aspect=.43+.36*j
        angle=.72+.75*np.sin(9*y+1.2*x+.025*tick)
        tone=np.clip(np.floor(1.8+.82*w+.96*np.sin(8.*y-2.7*x-.084*tick)),0,4).astype(int)
        coverage*=.63
        # The smoke axes tilt as the packet spreads. Fit the entire free track
        # in its atlas using the same origin as its first visible pose.
        y=.28+.86*(y-.28)
    elif key=="oxyfluoride":
        bed=ids%9==0
        # Hot material is rooted at the bottom. The orange envelope tapers
        # upward; only a few pale parcels crest over it during a breath.
        height=np.clip((y+.26)/.88,0,1)
        radius=(.063+.052*v)*(1.-.59*height)
        aspect=.37+.30*j
        angle=1.52+.27*np.sin(6.*height+.18*tick+ids%3)
        local_width=abs(x-(ids%3-1)*.245)
        heat=4.85-1.88*height-5.1*local_width+.84*(w-.5)+.33*np.sin(.196*tick+ids%3)
        tone=np.clip(np.floor(heat),1,4).astype(int)
        tone=np.where(bed,np.where(w>.54,3,1),tone)
        radius=np.where(bed,.055+.034*v,radius)
        angle=np.where(bed,.13*np.sin(ids),angle)
        depth+=(1.-height)*.017
    elif key=="hexafluoride":
        crest=(ids%5<2)&(ids>=640)
        radius=np.where(crest,.061+.041*v,.057+.073*v)
        aspect=np.where(crest,.57+.24*j,.73+.23*j)
        tone=np.where(crest,np.where(w>.43,4,3),np.minimum(tone,3))
        coverage*=np.where(crest,.78,.49)
        depth+=crest*.017
    elif key=="compound":
        side=np.where(ids%2==0,-1.,1.)
        along=(.89*x+.46*y)/1.26
        glint=np.cos(2*np.pi*(along-side*tick/48)+.31*np.sin(ids*.73))
        tone=np.where(glint>.84,4,np.where(glint>.49,3,np.where(glint<-.1,1,2)))
        radius=.047+.049*v
        aspect=.23+.18*j
        angle=.48+side*.13+.13*(u-.5)
    elif key=="neutron":
        radius=(.040+.040*v) if secondary else (.030+.033*v)
        tone=np.where(w>.63,4,np.where(w>.27,3,1))
        angle=.36
        aspect=.58+.30*j
    elif key=="morphium":
        radius=.043+.043*v
        aspect=.29+.27*j
        angle=.25+.46*np.sin(x*4.7+y*2.5+.08*frame)
        if secondary: angle=np.arctan2(y-y.mean(),x-x.mean())+np.pi/2
        tone=np.where(w>.86,4,np.where(w>.58,3,np.minimum(tone,2)))
    axis=np.column_stack((np.broadcast_to(np.cos(angle),x.shape),np.broadcast_to(np.sin(angle),x.shape)))*radius[:,None]
    cross=np.column_stack((-axis[:,1],axis[:,0]))*aspect[:,None]
    xyz=np.empty((len(ids),4,3),np.float32)
    xyz[:,:,:2]=np.column_stack((x,y))[:,None]+offset+axis[:,None]*CORNERS[None,:,0,None]+cross[:,None]*CORNERS[None,:,1,None]
    xyz[:,:,2]=depth[:,None]
    palette=np.array([linear(s) for s in SPECTRA[spectrum]])
    core=np.column_stack((palette[tone],np.minimum(1,coverage*1.25)))
    edge=np.column_stack((palette[np.maximum(0,tone-1)],coverage*.69))
    return xyz,core,edge
