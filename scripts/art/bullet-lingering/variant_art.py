"""Shade individual NeXus IDs with tapered kernels at native XY and coverage."""
from functools import lru_cache
from math import pi
import numpy as np

PERIOD={"hexafluoride":96,"compound":48,"neutron":72,"oxyfluoride":48,"morphium":96,"arc":48}
STATUS={"hexafluoride":360,"compound":240,"neutron":360,"oxyfluoride":240,"morphium":420,"arc":150}
EVENT={("hexafluoride","a"):(24,52,96),("compound","a"):(14,38,0),
       ("neutron","b"):(12,22,72),("oxyfluoride","b"):(20,41,0),
       ("morphium","b"):(32,46,96),("arc","b"):(44,4,48)}
SURFACE=640
SLOTS=1024
NATIVE_DIR="native-particle-variants-1024"
PAGE_DIR="dense-pages"
# Leave space in front of a traveling release without changing its game size.
FREE_CAMERA={"hexafluoride":(.23,.10),"compound":(.18,.06),"oxyfluoride":(.22,.14)}

def camera_center(key,role):
    return FREE_CAMERA.get(key,(0.,0.)) if role=="free" else (0.,0.)

# Palette order runs from the unlit material through its brightest response.
PALETTES={
    "hexafluoride":("183f43","236467","4d9e8e","88e3bb","cef4c6"),
    "compound":("26333e","4d6776","829bab","c1d5d7","fff4d9"),
    "neutron":("363b66","55659f","7c9fd9","b9ddfa","fffaf1"),
    "oxyfluoride":("292223","513322","a0431e","ff9824","fff2b3"),
    "morphium":("402043","713571","a350ae","e889ea","ffe0fa"),
    "arc":("28225f","514ab5","7c89ff","bddcff","fbfdff")}

def counts(key,v):
    out={"attached":PERIOD[key]}
    if (key,v) in EVENT:
        handoff,life,_=EVENT[key,v]
        if key!="arc": out["launch"]=handoff
        out["free"]=life
    return out

def linear(code):
    val=np.array([int(code[k:k+2],16)/255 for k in (0,2,4)])
    return np.where(val<=.04045,val/12.92,((val+.055)/1.055)**2.4)

@lru_cache(maxsize=None)
def brush(key,secondary):
    ids=np.arange(SURFACE,SLOTS) if secondary else np.arange(SURFACE)
    rng=np.random.default_rng(13071)
    h,j,k=rng.random((3,SLOTS))[:,ids]
    radius=.037+.039*h
    aspect=.70+.26*j
    angle=2*pi*k
    tone=np.floor(h*4.85).astype(int)
    opacity=.91+.09*j
    if key=="hexafluoride":
        smoke=np.full(len(ids),True) if secondary else ids%3!=0
        billow=ids%7==0
        radius=np.where(smoke,np.where(billow,.105+.066*h,.046+.048*h),.035+.043*h)
        aspect=np.where(smoke,.50+.40*j,.64+.31*j)
        tone=np.where(smoke,np.where(k>.82,4,np.where(k>.47,3,np.where(k>.22,2,1))),tone)
        opacity=np.where(smoke,np.where(billow,.28+.14*j,.38+.26*j),.95)
    elif key=="compound":
        radius=.049+.040*h
        aspect=.24+.29*j
        angle=.44+(k-.5)*1.48
    elif key=="neutron":
        radius=.032+.038*h
        aspect=.71+.27*j
        tone=np.where(k>.52,4,np.where(k>.27,3,1))
        if secondary:
            radius=.020+.019*h
            aspect=.78+.17*j
    elif key=="oxyfluoride":
        radius=.036+.060*h
        aspect=.46+.45*j
        tone=np.where(k>.72,3,np.where(k>.43,2,np.where(k>.21,1,0)))
        if secondary:
            radius=np.where(ids%5==0,.037+.019*h,.050+.052*h)
            opacity=np.where(ids%5==0,.94,.43+.20*j)
    elif key=="morphium":
        radius=.047+.054*h
        aspect=.31+.39*j
        angle=.35+(k-.5)*1.46
    elif key=="arc":
        radius=.036+.032*h
        aspect=.26+.27*j
        halo=ids%13==0
        radius=np.where(halo,.061+.030*h,radius)
        tone=np.where(halo,1,np.where(k>.86,3,2))
        opacity=np.where(halo,.30,.83)
        if secondary:
            tone=np.where(k>.90,4,np.where(k>.45,3,2))
    # The larger grains carry material value. The finer population resolves
    # the shape between them without erasing its gaps at gameplay scale.
    radius*=np.where(ids%4==0,1.02,.71+.09*j)
    opacity*=np.where(ids%4==0,.94,.82)
    return ids,radius,aspect,angle,tone,opacity,np.array([linear(c) for c in PALETTES[key]])

HOPS=np.array([[-.58,-.16],[-.22,.39],[.34,.16],[.55,-.32],[-.16,-.37],[-.58,-.16]])
CUTS=np.array([0,9,17,26,35,44])
CORNERS=np.array([[-1,-1],[1,-1],[1,1],[-1,1]])

def footprints(key,v,role,tick,poses,offset):
    secondary=role!="attached"
    source_tick=tick+(EVENT[key,v][0] if role=="free" else 0)
    ids,radii,aspects,angles,tones,opacity,palette=brush(key,secondary)
    points=poses[source_tick,ids]
    a=np.clip(points[:,2],0,1)*opacity
    if role=="free" and tick==EVENT[key,v][1]-1: return
    live=a>.016
    if not live.any(): return
    xy=points[live,:2]
    idx=ids[live]
    if secondary:
        before=max(0,source_tick-1)
        after=min(source_tick+1,len(poses)-1)
    else:
        before=(source_tick-1)%PERIOD[key]
        after=(source_tick+1)%PERIOD[key]
    delta=poses[after,idx,:2]-poses[before,idx,:2]
    radius=radii[live]*(.77+.23*np.sqrt(a[live]))
    angle=angles[live].copy()
    tone=tones[live].copy()
    if key=="compound":
        angle+=.35*np.sin(2*pi*source_tick/PERIOD[key]+idx*.32)
        if secondary:
            angle+=2.4*max(0,(source_tick-9)/43)
            glint=np.cos(2*angle+2*pi*source_tick/PERIOD[key]+idx*.17)
        else:
            side=np.where(idx%2==0,-1.,1.)
            along=(side*xy[:,0]-.08)/.67
            glint=np.cos(2*pi*(along-source_tick/PERIOD[key])+.42*np.sin(idx*.83))
        tone=np.where(glint>.69,4,np.where(glint<-.40,1,tone))
    elif key=="oxyfluoride":
        if secondary:
            heat=np.sin(.088*(source_tick-7)+idx*.076)
            tone=np.where((idx%5==0)&(heat>.40),np.where(heat>.92,4,3),np.minimum(tone,1))
            embers=(idx%25==0)
            tone=np.where(embers,np.where(source_tick<35,4,3),tone)
            radius=np.where(embers,radius*1.32,radius)
        else:
            heat=np.cos(2*pi*(xy[:,0]/1.36+.50-source_tick/PERIOD[key]))
            tone=np.where(heat>.82,np.where(idx%5==0,4,3),np.minimum(tone,2))
    elif key in ("arc","morphium","hexafluoride"):
        moving=np.linalg.norm(delta,axis=1)>.007
        angle[moving]=np.arctan2(delta[moving,1],delta[moving,0])
    if key=="arc" and not secondary:
        hop=min(4,int(np.searchsorted(CUTS[1:],source_tick,side="right")))
        direction=HOPS[hop+1]-HOPS[hop]
        phase=(source_tick-CUTS[hop])/(CUTS[hop+1]-CUTS[hop])
        progress=min(1.,(phase+.12)*2.45)
        along=(xy-HOPS[hop])@direction/np.dot(direction,direction)
        channel=(idx%7==0)&(idx%13!=0)
        tip=(abs(along-progress)<.067)&(idx%4==0)
        tone=np.where(channel,3,tone)
        tone=np.where(tip,4,tone)
        angle=np.full_like(angle,np.arctan2(direction[1],direction[0]))
        angle+=.24*np.sin(5.0*along*pi)
    if key=="hexafluoride":
        # Dark underside and pale crest stay readable between the two curls.
        crest=(xy[:,1]>.15)&(idx%5==0)
        tone=np.where(crest,4,tone)
        tone=np.where((xy[:,1]<-.08)&(idx%3!=0),np.minimum(2,tone),tone)
    axis=np.column_stack((np.cos(angle),np.sin(angle)))*radius[:,None]
    cross=np.column_stack((-axis[:,1],axis[:,0]))*aspects[live,None]
    offsets=axis[:,None]*CORNERS[None,:,0,None]+cross[:,None]*CORNERS[None,:,1,None]
    xyz=np.empty((len(idx),4,3),np.float32)
    xyz[:,:,:2]=xy[:,None,:]+offsets+offset
    xyz[:,:,2]=(idx*.000014)[:,None]
    if key=="oxyfluoride" and secondary:
        xyz[embers,:,2]+=.018
    if key=="arc" and not secondary:
        xyz[channel,:,2]+=.016
        xyz[tip,:,2]+=.035
    center=np.column_stack((palette[tone],np.minimum(1,a[live]*1.46)))
    shoulder=np.column_stack((palette[np.maximum(0,tone-1)],a[live]*(.58 if key=="hexafluoride" else .85)))
    return xyz,center,shoulder
