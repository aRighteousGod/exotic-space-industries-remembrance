"""Reconstruct the Hanging Tear from native PBD parcels in a registered wound and floor space.

Coordinates are screen-right X, ground-depth Y and vertical Z. Every ID owns one
cohort lane. Its native travel and age deposit mass/displacement on a surface.
Only the broken necks and detached beads are instanced separately.
"""
from functools import lru_cache
import numpy as np
from choreography import Frame, TAU, ease, noise, xyz


POPULATION = 128000
COHORT_ENDS = (660,1020,1260,1500,1600)
DOMAINS = ("sheet","inner","lip","pool","drops")
GRID = (56,20)


def parcel_fields(ids, positions, age):
    fields, ownership = {}, {}
    # Native IDs start at zero or one depending on the emitter. A whole
    # 80-tick plateau contains precisely 80 of every residue either way.
    roles = np.searchsorted(COHORT_ENDS,np.asarray(ids)%1600,side="right")
    for i,name in enumerate(DOMAINS):
        keep = roles==i
        ident = ids[keep]
        ownership[name] = ident
        p = positions[keep]
        a = age[keep]
        u = noise(ident,11)
        v = noise(ident,17)
        # Descent and near-lip deflection enter the reconstructed sheet; wrapping
        # its cross section keeps the sampled seam continuous as cohorts expire.
        fall = np.clip(-p[:,2]/1.62,0,1)
        stage = np.clip(.53*fall + .26*np.clip(a*60/80,0,1) + .21*u,0,.99999)
        column = (v + .12*np.tanh(p[:,0])) % 1
        bins = (stage*GRID[0]).astype(int)*GRID[1]+(column*GRID[1]).astype(int)
        counts = np.bincount(bins,minlength=np.prod(GRID)).reshape(GRID)
        weighted = np.bincount(bins,weights=.6*np.tanh(p[:,1]*3)+.4*np.tanh(p[:,0]*3),
                               minlength=np.prod(GRID)).reshape(GRID)
        mass = np.log1p(counts)/(np.log1p(max(1,len(ident)/np.prod(GRID))))
        displacement = .40*mass + .60*weighted/np.maximum(1,counts)
        for _ in range(2):
            padded=np.pad(displacement,((1,1),(0,0)),mode="edge")
            displacement=(4*displacement+padded[:-2]+padded[2:]+
                          np.roll(displacement,1,axis=1)+np.roll(displacement,-1,axis=1))/8
        fields[name] = displacement
    return fields,ownership


def sample(field,u,v):
    u,v=np.broadcast_arrays(u,v)
    x=np.clip(u,0,1)*(GRID[0]-1)
    y=(v%1)*GRID[1]
    i=x.astype(int); j=y.astype(int)%GRID[1]
    f=x-i; g=y-np.floor(y)
    k=np.minimum(i+1,GRID[0]-1); l=(j+1)%GRID[1]
    return (1-f)*((1-g)*field[i,j]+g*field[i,l])+f*((1-g)*field[k,j]+g*field[k,l])


@lru_cache(maxsize=32)
def faces(rows,cols,loop):
    u,v=np.meshgrid(np.arange(rows-1),np.arange(cols if loop else cols-1),indexing="ij")
    a=(u*cols+v).ravel()
    b=(u*cols+(v+1)%cols).ravel()
    return np.stack([np.stack((a,a+cols,b),axis=1),np.stack((b,a+cols,b+cols),axis=1)],axis=1).reshape(-1,3)


def skin(art,layer,material,vertices,loop=False):
    rows,cols,_=vertices.shape
    art["surfaces"].append(dict(layer=layer,material=material,vertices=vertices.reshape(-1,3),
                                faces=faces(rows,cols,loop)))


def wound(u,t,synchronous=False):
    # One hooked cut; the fixed notch on the far corner survives the first pull.
    u=np.asarray(u)
    opening=ease(2,74,t)
    bite=ease(138,279,t)
    hitch=ease(337,393,t)
    contact=(hitch if synchronous else np.maximum(hitch,bite*(1-ease(.43,.66,u))))
    arc=np.maximum(0,np.sin(np.pi*u))**.73
    pressure=np.exp(-((u-.65)/.17)**2)*bite*(1-hitch)
    breath=1+.045*np.sin(t*.042-6*u)+.022*np.sin(t*.073+13*u)
    half=opening*(1-contact)*arc*(.44+.49*np.exp(-((u-.34)/.27)**2)+.24*pressure)*breath
    x=-.99+2.24*u-.49*np.sin(1.58*np.pi*u)+.095*np.sin(3*np.pi*u)
    z=.64+3.13*u+.19*np.sin(2.25*np.pi*u)
    z+=.21*bite*np.exp(-((u-.34)/.20)**2)-.10*pressure
    y=.10+.14*np.sin(4.9*u+.2)
    return x,y,z,half,arc


def lip(u,side,t,sync,bank,across=0.):
    x,y,z,w,arc=wound(u,t,sync)
    wrinkle=.033*np.sin(31*u+.35*np.sin(12*u))+.020*np.sin(61*u+side)+.013*np.sin(101*u)
    ridge=.07+(.14+.045*np.sin(12*u+.7*side)+wrinkle)*arc
    load=sample(bank,u,.25+.16*side)
    return xyz(x+side*(w+across*ridge),
        y-(.19+.07*side)*arc-.082*np.sin(np.pi*across)*arc+.029*load,
        z+side*.14*w+wrinkle*arc+across*.025*arc)


def membrane(art,t,sync,fields):
    u=np.linspace(0,1,93)[:,None]
    v=np.linspace(-1,1,25)[None,:]
    x,y,z,w,arc=wound(u,t,sync)
    field=fields["inner"]; bank=fields["lip"]
    width=w*(1-v*v)
    # Recessed, warped walls share a Cycles pass with the bridge and liquid.
    bed=xyz(x+w*v,y+.41*width+.045*np.sin(11*u+4*v)*width,
            z+.14*w*v+.021*width*sample(field,u,(v+1)/2))
    skin(art,"rear","wound_depth",bed)
    # A smaller offset membrane has its own bowed edges and delayed contraction.
    a=.21+.58*u
    x2,y2,z2,w2,arc2=wound(a,max(0,t-9),sync)
    _,_,_,visible,_=wound(a,t,sync)
    inner=visible*(.25+.36*np.sin(np.pi*u)**.8)
    for side in (-1,1):
        b=np.linspace(0,1,8)[None,:]
        inner_wall=xyz(x2+visible*.18+side*inner*(.29+.70*b),
            y2+.22+.13*np.sin(np.pi*b)*inner+.041*np.sin(u*15+.023*t),
            z2+visible*.12+.036*np.sin(10*u+3*b)*inner)
        if np.max(visible)>.018:
            skin(art,"rear","membrane",inner_wall)
            art.curve("rear","blood_deep",inner_wall[:,0],(.014+.026*np.sin(np.pi*u[:,0]))*ease(.02,.25,visible[:,0]))
    grow=ease(1,43,t)
    decay=1-ease(405,463,t)
    if grow*decay<=0: return
    for side in (-1,1):
        vbank=np.linspace(-.09,1.25,13)[None,:]
        main=lip(u,side,t,sync,bank,vbank*grow*decay)
        skin(art,"rear","membrane" if side>0 else "torn_edge",main)
        # Irregular strips of exposed lining cross in and out of the central crease.
        for k in range(9):
            start=.014+((k*31+(13 if side>0 else 0))%42)/100
            end=min(.987,start+.20+.32*(.5+.5*np.sin(k*3.6)))
            vline=np.linspace(start,end,60)
            cross=(.045+.11*k+.058*np.sin(27*vline+k))*grow*decay
            line=lip(vline,side,t,sync,bank,cross)
            line[:,1]-=.016
            rad=(.004+.009*(k%3==0))*np.sin(np.linspace(0,np.pi,len(line)))**.7*grow*decay
            art.curve("rear",("blood_deep","torn_edge","wine")[k%3],line,rad)
        # A broken edge is more readable against concrete than an unbroken bright outline.
        for k,(lo,hi) in enumerate(((.095,.22),(.30,.42),(.56,.66),(.77,.91))):
            vline=np.linspace(lo+.018*(side>0),hi,28)
            line=lip(vline,side,t,sync,bank,.18)
            line[:,1]-=.033
            art.curve("rear","wet_glint",line,.009*grow*decay*np.sin(np.linspace(0,np.pi,28)))


def outlet(t,sync,fields):
    u=.31+.32*ease(141,280,t)
    x,y,z,_,_=wound(u,t,sync)
    edge=lip(u,-1,t,sync,fields["lip"])
    return np.array([x+.10,y+.32,z+.12]),edge


def land(t):
    move=ease(152,293,t)
    return np.array([-.93+1.64*move,-.85-.27*np.sin(np.pi*move),.045])


def pour(art,t,sync,fields):
    strength=ease(13,55,t)*(1-ease(333,393,t))
    if strength<.0001: return
    source,sill=outlet(t,sync,fields)
    target=land(t)
    u=np.linspace(0,1,78)[:,None]
    v=np.arange(24)[None,:]/24
    # The leading fold reaches the lip, then crosses the gap to the fixed toe.
    progress=.03+.97*ease(13,61,t)
    s=u*progress
    air=np.clip((s-.39)/.61,0,1)
    cross=ease(.01,.40,s)
    center=source[None,None,:]*(1-cross[:,:,None])+sill[None,None,:]*cross[:,:,None]
    center[:,:,0]+=.08*np.sin(np.pi*cross)
    center[:,:,1]-=.17*cross
    center[:,:,2]+=.105*np.sin(np.pi*cross)
    center=(1-air[:,:,None])*center+air[:,:,None]*target
    center[:,:,2]+=.46*air*(1-air)
    center[:,:,1]-=.16*np.sin(np.pi*air)
    crest=sample(fields["sheet"],s,v)
    phase=TAU*v
    corner=ease(141,282,t)
    width=(.15+.22*ease(.08,.41,s)+.10*np.sin(np.pi*air)-.18*corner)*np.sqrt(strength)
    flow=9*s-.065*t+.43*np.sin(.047*t-3*s)
    width*=.91+.12*np.sin(flow)+.047*np.sin(2.7*flow)
    thin=.042+.048*np.sin(np.pi*s)**2+.019*np.sin(flow)**2
    # Broad folded sheet as an actual closed elliptical section, complete with side walls.
    sx=np.cos(phase); sy=np.sin(phase)
    def surface(phase,sx,sy,crest):
        xx=center[:,:,0]+width*sx*(1+.08*np.sin(flow*1.6+phase)+.035*crest)
        yy=center[:,:,1]+thin*sy*np.sqrt(strength)+(.064*np.cos(phase*3+flow)+.046*np.sin(phase*2-flow))*width
        zz=center[:,:,2]+.11*width*sx+.033*width*np.cos(phase+flow)*crest
        return xyz(xx,yy,zz)
    shell=surface(phase,sx,sy,crest)
    skin(art,"rear","blood",shell,True)
    # Advected highlights travel through the bend; avoid a continuous bright red tube.
    for i in range(12):
        a=(.52+.44*i/11+.019*np.sin(flow*1.3+i*.8))%1
        p=surface(TAU*a,np.cos(TAU*a),np.sin(TAU*a),sample(fields["sheet"],s,a))[:,0]
        p[:,1]-=.007
        fold=np.sin(np.pi*s[:,0])**.55*(.30+.70*ease(-.2,.9,np.sin(flow[:,0]*1.4+i)))
        rad=(.010 if i%4 else .015)*fold*np.sqrt(strength)
        art.curve("rear","blood_fold" if i%4 else "blood_deep",p,rad)


def stitches(art,t,sync,fields):
    for index,(station,appear,load,hold,end) in enumerate(((.32,52,135,275,457),(.66,212,335,393,460))):
        s=ease(appear,appear+39,t)*(1-ease(405,end,t))
        if s<.001: continue
        left=lip(station-.035,-1,t,sync,fields["lip"],.83)
        right=lip(station+.045,1,t,sync,fields["lip"],.92)
        u=np.linspace(0,1,67)
        load_fraction=ease(load-37,load,t)
        bend=np.sin(np.pi*u)
        cord=(1-u[:,None])*left+u[:,None]*right
        cord[:,1]-=.09+.28*bend+.045*np.sin(3*np.pi*u)*bend
        cord[:,2]-=((.56 if index==0 else .32)*(1-load_fraction)+.048)*bend
        cord[:,0]+=.13*(1-load_fraction)*np.sin(2*np.pi*u)*bend
        art.curve("rear","wet_thread",cord,(.022+.010*bend)*s)
        sheen=cord[20:44].copy();sheen[:,1]-=.024
        art.curve("rear","patina",sheen,.008*s*np.sin(np.linspace(0,np.pi,len(sheen))))
        for p,sign in ((left,-1),(right,1)):
            tip=p+np.array([sign*.13,.007,.105*(1 if index==0 else -1)])
            q=np.linspace(0,1,13)[:,None]
            art.curve("rear","blood_deep",p*(1-q)+tip*q,(.044-.036*q[:,0])*s)
        if t>=hold:
            knot=(left+right)/2
            art.particles("rear","wet_thread","bead",[knot-[0,.10,0]],[[.064*s,.038*s,.048*s]],[.4])


def puddle(art,t,fields):
    wet=ease(50,83,t)
    if wet<=0 or t>=479: return
    fade=1-ease(437,479,t)
    toe=np.array([-.93,-.85,.026])
    rings=np.linspace(.002,1,18)[:,None]; phi=TAU*np.arange(99)[None,:]/99
    move=ease(150,291,t)
    # As the fall walks sideways its original toe stays on the same paver.
    # A second lobe remains connected to it by a thin, hooked runnel.
    for i,(cx,cy,rx,ry) in enumerate(((-.96,-.88,1.12,.57),(.25,-1.03,.99,.42))):
        amount=wet if i==0 else move
        if amount<.002:continue
        rough=(1+.10*np.sin(phi*3+.6)+.085*np.sin(phi*5-1.8)+.036*np.sin(phi*13+1.2))
        rough=rough+.035*sample(fields["pool"],rings,phi/TAU)*rings
        pulse=.022*np.sin(6*rings-.08*t)*ease(56,100,t)*(1-ease(397,432,t))
        size=amount*(.80+.20*ease(70,310,t))*(.80+.20*fade)
        x=cx+rx*size*rings*rough*np.cos(phi)
        y=cy+ry*size*rings*rough*np.sin(phi)+.085*np.sin(phi*2)*rings*size
        z=.019+.036*(1-rings)**2+.018*pulse*np.sin(phi)+0*x
        skin(art,"ground","suture_stain",xyz(x,y,z),True)
    # Accumulated wet ridges break on the fixed toe, then on the terminal dimple.
    for i,hit in enumerate((61,93,139,204,257,320,359,412)):
        q=(t-hit)/(43 if hit==412 else 26)
        if not 0<=q<1:continue
        center=land(hit); phi=np.linspace(.32,5.81,56)
        r=.065+.38*ease(0,1,q)
        p=xyz(center[0]+r*np.cos(phi),center[1]+.59*r*np.sin(phi),.061+.009*np.sin(phi*4))
        art.curve("ground","blood_fold",p,.015*(1-q)*np.sin(np.linspace(0,np.pi,56)))
    if t>105:
        path=np.linspace(0,1,60)
        p=xyz(toe[0]+1.65*path,-.87-.28*np.sin(np.pi*path),.047+0*path)
        art.curve("ground","blood_deep",p,.026*np.sin(np.pi*path)*move*fade)


def drops(art,t,sync,fields):
    # Each binned area of the broken sheet contributes to one resolved bead;
    # raw native parcels remain identifiable in the filed surface contributions.
    flow=ease(38,73,t)*(1-ease(354,394,t))
    if flow>.001:
        n=np.arange(112)
        phase=(noise(n,17)+t*(.015+.007*noise(n,21)))%1
        through=(phase>.42)&(phase<.94)
        _,edge=outlet(t,sync,fields)
        end=land(t)
        q=np.clip((phase-.42)/.52,0,1)
        random=noise(n,27)
        p=xyz(edge[0]+(end[0]-edge[0])*q+(.91*random-.44)*(.4+q),
              edge[1]-.13+(end[1]-edge[1])*q-.11*np.sin(np.pi*q),
              .04+(edge[2]-.04)*(1-q**1.55))
        rad=(.009+.026*noise(n,22)**2)*flow*np.sqrt(np.maximum(0,np.sin(np.pi*q)))
        rad*=.75+.42*sample(fields["drops"],q,random)
        art.particles("front","blood_fold","bead",p[through],xyz(rad*.72,rad*.72,rad*1.75)[through],np.full(through.sum(),1.34))
    if 381<=t<=412:
        _,sill=outlet(min(t,393),sync,fields)
        target=land(393); q=np.clip((t-393)/19,0,1)
        # Droplet's top is below the sealed lip before it hits its own pool.
        p=sill+np.array([-.015,-.19,-.115])
        p=p+(target-p)*np.array([q,q,q*q])
        radius=.105*ease(381,393,t)*(1-.5*ease(410,412,t))
        art.particles("front","blood","bead",[p],[[radius*(.75+.4*q),radius*.76,radius*(1.4-.6*q)]],[1.48])
        if radius>.03:
            art.particles("luminous","wet_glint","flake",[p+[-radius*.32,-radius*.57,radius*.24]],
                          [[.21*radius,.10*radius,.10*radius]],[1.35])


def build(variant,frame,density,ids,positions,life,synchronous=False):
    if variant!="black-suture" or density is not None:
        raise ValueError("The Hanging Tear requires the absolute-count Black Suture take.")
    art=Frame()
    t=frame-1
    if t==0 or t>=479: return art
    fields,ownership=parcel_fields(ids,positions,life)
    if t<463:
        membrane(art,t,synchronous,fields)
        stitches(art,t,synchronous,fields)
    pour(art,t,synchronous,fields)
    puddle(art,t,fields)
    drops(art,t,synchronous,fields)
    # These IDs are mass contributions to reconstructed surfaces/beads, not
    # one independently drawn mesh per ID. Exclude cohorts once their domain is gone.
    enabled={"sheet":13<t<393,"inner":2<t<393,"lip":1<t<463,"pool":50<t<479,"drops":38<t<=412}
    art["surface_ids"]={k:v for k,v in ownership.items() if enabled[k]}
    art["layer_opacity"]={"ground":1-ease(432,479,t),"rear":1-ease(406,463,t)}
    return art


def arrival_frame(variant,frame,density,ids,positions,life):
    return build(variant,frame,density,ids,positions,life)
