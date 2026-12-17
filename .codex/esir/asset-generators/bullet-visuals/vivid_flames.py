"""Filled combustion tongues, replacing the first revision's electrical zigzags."""
import math


def tongue(api,name,x,y,length,width,alpha,phase):
    # Irregular lobes share a filled interior. Only the distant tip narrows;
    # the two short tongues never form a single curved filament from the body.
    lean=.12*math.sin(phase*math.tau)
    shape=[(-.36,0),(.31,.025),(.50,-.18),(.26,-.34),(.42,-.49),
           (.14,-.66),(lean,-1),(-.19,-.76),(-.31,-.60),(-.23,-.40),(-.50,-.23)]
    batch=[]
    for i,(sx,sy,color,emission,role) in enumerate([
        (1,1,(1,.17,.009),.65,'base'),
        (.61,.79,(1,.67,.12),1.6,'glow'),
        (.30,.43,(1,.97,.76),2.1,'glow')]):
        polygon=[(a*width*sx,b*length*sy) for a,b in shape]
        mat=api.shared.material(name+f'_heat{i}',color,emission=emission,alpha=alpha)
        batch.append(api.polygon_object(name+f'_tongue{i}',[polygon],[mat],(x,y,.025+i*.004),
            0,lambda a,b:0,role=role))
    return batch


def present(api,name,family,phase,opacity,residue):
    batch=[]
    if not residue:
        for side in (-1,1):
            offset=phase+(0 if side==-1 else .08)
            length=.40+.055*math.sin(offset*math.tau)
            width=.095+.008*math.cos(offset*math.tau)
            batch+=tongue(api,f'{name}_flame{side}',side*.055,-.205,length,width,opacity*.98,offset)
    for slot in range(3):
        t=(phase+slot/3)%1
        if residue:t=min(.99,phase+slot*.09)
        for side in (-1,1):
            x=side*(.08+.055*t)
            y=(-.61-.39*t) if not residue else -.08-.30*t
            alpha=opacity*min(1,(1-t)/.24)
            batch+=tongue(api,f'{name}_cinder{slot}_{side}',x,y,.075+.025*(slot%2),
                .036,alpha,phase+slot*.2)
    return batch
