"""World-space registration shared by the fluid source, sill and sewn membrane."""
import numpy as np


def smooth(a,b,t):
    q=np.clip((t-a)/(b-a),0,1)
    return q*q*(3-2*q)


def station(t):
    return .34+.29*smooth(139,280,t)


def seam(u):
    u=np.asarray(u)
    return np.stack(np.broadcast_arrays(-1.38+2.91*u+.17*np.sin(2*np.pi*u),
        .30+.08*np.sin(3.4*u),1.63+1.19*u+.79*u**3-.16*np.sin(2*np.pi*u)),axis=-1)


def aperture(u,t,sync=False):
    u=np.asarray(u)
    # The two fronts propagate along the same sewn seam, leaving one pressure pocket.
    first=smooth(138,282,t)*(1-smooth(.45,.66,u)) if not sync else 0.
    last=smooth(337,393,t)
    return (1-np.maximum(first,last))*smooth(0,42,t)*np.maximum(0,np.sin(np.pi*u))**.74*(
        .44+.19*np.exp(-((u-.34)/.20)**2)+.10*first*np.exp(-((u-.65)/.15)**2))


def bank(u,side,t,outer=0,sync=False):
    u=np.asarray(u); w=aperture(u,t,sync); arc=np.maximum(0,np.sin(np.pi*u))
    shape=seam(u)
    tissue=(.055+.16*arc)*outer
    # The same material-coordinate surface is evaluated for the punctures.
    nap=.020*np.sin(32*u+side*.9)+.014*np.sin(57*u+side)+.008*np.sin(109*u)
    dx=side*(-.30*w-.27*tissue)
    dy=(side*.18-.13)*w-.12*np.sin(np.pi*np.clip(outer,0,1))*arc+nap*.38
    dz=side*(w+tissue)+nap*arc+.15*smooth(138,276,t)*np.exp(-((u-.34)/.17)**2)
    delta=np.stack(np.broadcast_arrays(dx,dy,dz),axis=-1)
    return shape+delta


def nozzle(t):
    p=seam(station(t)).copy()
    # The native birth surface is embedded behind the recessed wall. Camera-depth
    # displacement keeps its projection inside the aperture as the active bay moves.
    p[1]+=.60
    p[2]-=.24
    return p
