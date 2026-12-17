"""A wet capillary sheet and the vapor stripped from its active edges."""
from math import pi
import numpy as np

X,Y = np.meshgrid(np.linspace(-1.02,1.02,81),np.linspace(-.83,.83,65))
INK = np.array((.006,.013,.012))
TAU = 2*pi

def wet_sheet(g, particles, phase, colors):
    dark,mid,light,hot = np.asarray(colors)
    # All six lobes and their narrow bridges share one fluid boundary and one
    # reflection. The same subtraction cuts the albedo, highlights and matte.
    x=X+.018*np.sin(13*Y+phase)*np.cos(5*X-2*phase)
    y=Y+.021*np.sin(10*X-2*phase)+.008*np.cos(17*Y+phase)
    knots=particles[:6].copy()
    # A broad asymmetric wing and a narrow return tail share one continuous
    # meniscus. Interpolate the radius along the spine to avoid round bead caps.
    knots[:,2]*=np.array((.74,1.25,1.02,.81,.73,.78))
    distance=np.full_like(X,4.)
    for i in range(5):
        a,b,c,d=knots[max(0,i-1)],knots[i],knots[i+1],knots[min(5,i+2)]
        ax,ay,ar=b
        for u in (.25,.5,.75,1.):
            cx,cy,cr=.5*((2*b)+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u**3)
            dx,dy=cx-ax,cy-ay
            q=np.clip(((x-ax)*dx+(y-ay)*dy)/max(.0001,dx*dx+dy*dy),0,1)
            segment=np.hypot(x-ax-q*dx,y-ay-q*dy)-(ar+q*(cr-ar))
            distance=np.minimum(distance,segment)
            ax,ay,ar=cx,cy,cr
    opening=max(0.,np.cos(phase-2.62))
    if opening>0:
        cx=.006+.055*np.sin(phase); cy=.108+.038*np.sin(2*phase)
        hole=.205*opening**2-np.hypot((x-cx)*.96,(y-cy)*1.16)
        distance=np.maximum(distance,hole)
    # As a tip necks it opens a slit between the drop and the surviving bank.
    for event in range(4):
        age=particles[6+event,2]
        width=.07*max(0.,1.-abs(age-.28)/.17)
        if width:
            tip,bank=(0,1) if event%2==0 else (5,4)
            cx,cy=.73*knots[tip,:2]+.27*knots[bank,:2]
            distance=np.maximum(distance,width-np.hypot(x-cx,y-cy))

    alpha=np.clip(.5-distance/.025,0.,1.)*.96
    dy,dx=np.gradient(distance)
    facing=np.clip((-.56*dx+.83*dy)/np.maximum(.0001,np.hypot(dx,dy)),0.,1.)
    rim=np.exp(-((distance+.032)/.035)**2)*(.055+.94*facing**1.6)
    polish=np.exp(-((distance+.063)/.022)**2)*facing**3
    polish*=.5+.5*np.sin(9*x+6*y-1.7*np.sin(phase))
    depth=np.clip(-distance/.20,0.,1.)
    grain=.5+.5*np.sin(6*x+3*y+2*phase)
    tones=INK+(dark-INK)*((1.-depth)*.60+.18*grain)[:,:,None]
    tones+=(mid-INK)*(.18*grain*(1.-depth))[:,:,None]
    tones+=(light-INK)*(.80*rim)[:,:,None]+(hot-light*.25)*(.79*polish)[:,:,None]
    glint=np.exp(-((y-.07-.13*np.sin(3.5*x-phase))/.034)**2)*np.clip(-distance/.08,0,1)
    tones+=(light-INK)*(.22*glint*(.4+.6*grain))[:,:,None]
    origin=len(g.xyz); g.depth+=.00002
    g.xyz.extend(zip((X+g.offset[0]).ravel(),(Y+g.offset[1]).ravel(),np.full(X.size,g.depth)))
    g.colors.extend(zip(*[tones[:,:,i].ravel() for i in range(3)],alpha.ravel()))
    active=(alpha[:-1,:-1]+alpha[1:,:-1]+alpha[:-1,1:]+alpha[1:,1:])>0
    rows,cols=np.nonzero(active)
    a=origin+rows*X.shape[1]+cols
    g.faces.extend(zip(a,a+1,a+X.shape[1]+1,a+X.shape[1]))

def vapor_curl(g, event, root, head, age, colors, accent):
    dark,mid,light,hot = np.asarray(colors)
    direction=head-root
    axis=direction/max(.001,np.linalg.norm(direction))
    side=np.array((axis[1],-axis[0]))*(1 if event%2 else -1)
    # Write the strand outward from the cut. Once it breaks free, retract
    # the root end so that the detached roll persists while the ink recedes.
    peel=np.clip((age-.25)/.72,0.,1.)
    start=.80*peel**1.12
    end=min(1.,.06+age*3.0)
    q=np.linspace(start,end,37)
    turn=np.clip((q-.34)/.66,0.,1.)
    angle=TAU*((1.09 if event%2==0 else .84)*turn+.075*age+.02*event)
    belly=np.maximum(0.,np.sin(pi*q))**.87
    radius=(.19+.15*age)*min(1.,age/.30)
    if accent:
        radius*=1.16
        angle+=.18
    # Rise to the outside of the roll, follow its lip, then wind inward.
    # Preserve a clear aperture instead of laying both faces on top of the stem.
    center=root+1.14*direction
    outer=radius*(1.-.62*turn)
    scroll=center+outer[:,None]*(.94*np.sin(angle)[:,None]*side-np.cos(angle)[:,None]*axis)
    entry=TAU*(.075*age+.02*event)+(.18 if accent else 0.)
    heel=center+radius*(.94*np.sin(entry)*side-np.cos(entry)*axis)
    s=np.clip(q/.34,0.,1.)[:,None]
    stem=root+(heel-root)*s-(.33*radius)*np.sin(pi*s)*side
    centers=np.where((q<.34)[:,None],stem,scroll)
    normals=np.gradient(centers,axis=0)
    normals=np.stack((-normals[:,1],normals[:,0]),axis=1)
    normals/=np.maximum(.0001,np.linalg.norm(normals,axis=1))[:,None]
    along=np.linspace(0.,1.,len(q))
    width=(.048+.10*belly)*(.85+.25*np.cos(angle+.6))*(.18+.82*np.sin(pi*along)**.64)
    if accent:
        width*=.59
    # Give the detached end room to billow without sampling its neighbor's tile.
    reach=centers-root
    positive=np.maximum(.001,np.max(reach+width[:,None],axis=0))
    negative=np.maximum(.001,np.max(-reach+width[:,None],axis=0))
    fit=min(1.,np.min((1.24-root)/positive),np.min((1.24+root)/negative))
    centers=root+reach*fit
    width*=fit
    opacity=min(1.,age/.075,(1.-age)/.19)*(.70 if accent else 1.)
    # One creased, feathered band carries a dark reverse face and a short hot rim.
    offsets=(-1.,-.49,-.09,.31,.65,1.)
    strength=(0.,.71,.90,.76,.34,0.)
    prev=None
    for j,center in enumerate(centers):
        lit=.50+.50*np.cos(angle[j]-.60)
        body=dark+(mid-dark)*(.23+.49*lit)
        crest=body+(hot-body)*(.36+.63*lit)*(1.-.19*q[j])
        if accent:
            crest=crest*.71+hot*.29
        shades=(dark,body,crest,crest*.75+body*.25,mid,dark)
        rim=[center+normals[j]*(k*width[j]) for k in offsets]
        transparency=[opacity*s*(.98-.14*q[j]) for s in strength]
        if prev:
            last,tones,alphas=prev
            for k in range(len(offsets)-1):
                g.polygon([last[k],rim[k],rim[k+1],last[k+1]],
                          [tones[k],shades[k],shades[k+1],tones[k+1]],
                          [alphas[k],transparency[k],transparency[k+1],alphas[k+1]])
        prev=rim,shades,transparency

def corrosive_ink(g, role, tick, count, particles, colors, releases):
    accent=role=="accent"
    if not accent:
        wet_sheet(g,particles,TAU*tick/count,colors)
    for event,(first,period,lifetime) in enumerate(releases):
        if (tick-first)%period < lifetime:
            continue
        x,y,age=particles[6+event]
        if 0.<age<1.:
            vapor_curl(g,event,np.array((x,y)),particles[10+event,:2],age,colors,accent)
