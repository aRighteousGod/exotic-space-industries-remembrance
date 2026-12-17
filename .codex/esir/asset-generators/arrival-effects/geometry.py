"""Editable, frame-exact ritual geometry. No Blender or NeXus dependency here.

Coordinates: X across the camera, Y away, Z up. Layers share one world origin.
All three masters are evaluated at (frame-1)/60; discontinuities are authored.
"""
from __future__ import annotations
from math import sin, cos, pi, sqrt
import numpy as np

TAU=2*pi
LAYERS=('ground','rear','front','luminous')


def ease(a,b,t):
    u=max(0,min(1,(t-a)/(b-a)))
    return u*u*(3-2*u)


def window(a,b,c,d,t): return ease(a,b,t)*(1-ease(c,d,t))


class Geometry:
    def __init__(self):
        self.parts={name:{'vertices':[],'faces':[],'materials':[]} for name in LAYERS}

    def mesh(self, layer, vertices, faces, material=0):
        p=self.parts[layer]; start=len(p['vertices'])
        p['vertices'].extend(vertices)
        p['faces'].extend(tuple(start+i for i in f) for f in faces)
        p['materials'].extend([material]*len(faces))

    def tube(self, layer, points, radius, material=1, sides=5):
        if len(points)<2 or radius<.0005: return
        pts=np.asarray(points,dtype=float); vs=[]; fs=[]
        for i,p in enumerate(pts):
            direction=pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]
            direction/=max(np.linalg.norm(direction),1e-8)
            axis=np.cross(direction,(0,1,0))
            if np.linalg.norm(axis)<.01: axis=np.cross(direction,(1,0,0))
            axis/=max(np.linalg.norm(axis),1e-8); other=np.cross(direction,axis)
            for j in range(sides):
                a=TAU*j/sides
                vs.append(tuple(p+radius*(axis*cos(a)+other*sin(a))))
            if i:
                for j in range(sides):
                    q=i*sides+j; nxt=i*sides+(j+1)%sides
                    fs.append((q,nxt,nxt-sides,q-sides))
        fs.extend((tuple(range(sides-1,-1,-1)),tuple(range((len(pts)-1)*sides,len(pts)*sides))))
        self.mesh(layer,vs,fs,material)

    def shard(self, layer, center, size, angle=0, material=0):
        x,y,z=center; sx,sy,sz=size; vs=[]
        for dx,dy,dz in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-.6,-.6,1),(.6,-.6,1),(.6,.6,1),(-.6,.6,1)):
            vs.append((x+sx*dx*cos(angle)-sy*dy*sin(angle),y+sx*dx*sin(angle)+sy*dy*cos(angle),z+sz*dz))
        self.mesh(layer,vs,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],material)

    def arc(self, layer, center, radius, a0, a1, thickness=.02, material=1, vertical=False, squash=1, steps=24):
        x,y,z=center
        points=[]
        for a in np.linspace(a0,a1,steps):
            points.append((x+radius*cos(a),y if vertical else y+radius*sin(a)*squash,z+radius*sin(a)*squash if vertical else z))
        self.tube(layer,points,thickness,material)

    def plate_arc(self,layer,r,a0,a1,z,width,depth,tilt,material=0,offset=(0,0,0)):
        vs=[]; steps=5
        for a in np.linspace(a0,a1,steps):
            for rr,dy in ((r-width,-depth),(r+width,-depth),(r+width,depth),(r-width,depth)):
                xx=rr*cos(a); zz=rr*sin(a)
                vs.append((xx+offset[0],dy*cos(tilt)+zz*sin(tilt)+offset[1],z+zz*cos(tilt)-dy*sin(tilt)+offset[2]))
        faces=[(0,3,2,1),tuple(range((steps-1)*4,steps*4))]
        for k in range(steps-1):
            for j in range(4): faces.append((k*4+j,k*4+(j+1)%4,(k+1)*4+(j+1)%4,(k+1)*4+j))
        self.mesh(layer,vs,faces,material)


def ground(g,t,variant):
    v=window(0,.25,3.5,4.78,t)
    if variant=='palimpsest':
        # Afterimages, ash and registration marks; no Witness ground fractures.
        for k in range(90):
            a=k*2.399963; r=(.5+(k%17)*.23)*(1-.62*ease(.6,1.5,t))
            r*=1-.5*ease(3.1,4.7,t)
            p=(r*cos(a),r*sin(a),.02)
            g.shard('ground',p,(.035*v,.075*v,.007*v),a,1 if k%13 else 4)
        for ring in range(5):
            for k in range(6):
                a=k*TAU/6+ring*.2
                g.arc('ground',(.2*ring*(1-ease(2.8,3.2,t)),0,.015),(.7+ring*.45)*v,a,a+.48,.008*v,2 if ring%2 else 1,steps=16)
        return
    if variant=='black-suture':
        # Low capillary tributaries converge under the vertical seam.
        for k in range(24):
            a=k*2.399963; outer=2.3+(k%8)*.27
            pts=[((.4+(outer-.4)*u)*cos(a+.09*sin(u*9+k)),(.4+(outer-.4)*u)*sin(a+.09*sin(u*9+k)),.02) for u in np.linspace(0,1,21)]
            g.tube('ground',pts,.023*v,0)
            if k%4==0: g.tube('ground',[(x,y,z+.01) for x,y,z in pts[:12]],.006*v,4)
        return
    # Concentric fractures are interrupted and branch toward the central wound.
    for k in range(38):
        a=k*2.399963; outer=2.4+(k%9)*.27
        end=outer*(1-.8*ease(0,1.5,t))
        pts=[]
        for j in range(9):
            u=j/8; r=end+(outer-end)*u
            aa=a+.065*sin(j*3.1+k)
            pts.append((r*cos(aa),r*sin(aa),.012+.025*sin(j*pi/8)))
        g.tube('ground',pts,.022*v*(1-(outer/5)**3),0)
        g.tube('ground',[(x,y,z+.017) for x,y,z in pts[:6]],.007*v,3 if k%7 else 4)
        if k%3==0:
            p=pts[4]; g.tube('ground',[p,(p[0]+.3*cos(a+.5),p[1]+.3*sin(a+.5),.02)],.012*v,1)
    for ring in range(3):
        r=(1.05+.8*ring)*(1-.24*ease(3.4,4.6,t))
        for k in range(7):
            a=TAU*k/7+.1*ring
            g.arc('ground',(0,0,.018),r,a,a+.53,.009*v,2 if variant=='palimpsest' else 3,steps=12)
    # Authored displaced shadow: geometry, never a change to world lighting.
    if v>.001:
        dx=.35*(1-ease(2.8,3.8,t)); dy=.22*sin(t*2)
        vs=[(dx,dy,.009)]+[(dx+1.7*v*cos(a),dy+.8*v*sin(a),.009) for a in np.linspace(0,TAU,49)]
        g.mesh('ground',vs,[(0,k,k+1) for k in range(1,49)],5)


def witness(g,t):
    formed=ease(.6,1.5,t); collapse=window(.6,.85,3.7,4.65,t)
    zcenter=.18+1.47*formed*(1-ease(3.7,4.65,t))
    for ring in range(3):
        phase=ring*.18; r=(1.03+.37*ring)*collapse
        tilt=(-.22, .36, -.5)[ring]
        movement=round(min(t,2.8)*9)/9 if t<1.5 else t*.24
        for k in range(24):
            a=TAU*k/24+(1 if ring%2 else -1)*movement*.26
            local=ease(.37+phase+(k%4)*.045,1.28+phase,t)
            offset=((1-local)*.6*cos(a),(1-local)*.32*sin(a),(1-local)*(.45*sin(k*2)))
            rr=r+(.9*(1-local))
            layer='front' if sin(a)*sin(tilt)<-.08 else 'rear'
            if collapse>.001:
                g.plate_arc(layer,rr,a,a+TAU/24*.84,zcenter,.10*collapse,.12*collapse,tilt,0,offset)
                # Raised index blocks catch the preset light independently of the glow.
                mid=a+TAU/48
                g.shard(layer,((rr+.025)*cos(mid)+offset[0],(rr+.025)*sin(mid)*sin(tilt)-.13+offset[1],zcenter+(rr+.025)*sin(mid)*cos(tilt)+offset[2]),(.035*collapse,.032*collapse,.07*collapse),mid,1)
                # Ivory edge and individual bracket index marks.
                points=[]
                for aa in np.linspace(a+.035,a+TAU/24*.67,5):
                    points.append(((rr+.10)*cos(aa)+offset[0],(rr+.10)*sin(aa)*sin(tilt)-.13+offset[1],zcenter+(rr+.10)*sin(aa)*cos(tilt)+offset[2]))
                g.tube('luminous',points,.009*collapse,2 if (k+ring)%5 else 4)
        if ring<2:
            for k in range(12):
                a=TAU*k/12+movement*.3
                g.tube('rear',[(r*cos(a),.1,zcenter+r*sin(a)),((r+.34)*cos(a+.06),.2,zcenter+(r+.34)*sin(a+.06))],.018*formed*collapse,1)
    opening=window(.65,1.65,2.82,3.75,t)
    # Mechanical iris: overlapping shutter blades around an abstract black slit.
    for k in range(12):
        a=TAU*k/12+.45*(1-opening)
        r=.28+.57*opening
        if collapse>.001: g.plate_arc('rear',r*collapse,a,a+.64,zcenter,.22*collapse,.075*collapse,.02,0)
    if formed*collapse>.001:
        slit=(.10+.27*opening)*collapse
        g.mesh('rear',[(-slit,.045,zcenter-1.05*collapse),(slit,.045,zcenter-1.05*collapse),(slit,.045,zcenter+1.05*collapse),(-slit,.045,zcenter+1.05*collapse)],[(0,1,2,3)],5)
        g.tube('luminous',[(.02,-.1,zcenter-.9*collapse),(.02,-.1,zcenter+.9*collapse)],.012*opening*collapse,2)
    for k in range(64):
        a=k*2.399963; r=(1.4+.5*sin(k))*collapse
        points=[(r*cos(a+j*.035),.25*cos(j*.13+k),zcenter+r*sin(a+j*.035)) for j in range(14)]
        g.tube('rear',points,.0045*formed*collapse,3 if k%3 else 1,4)
    for k in range(32):
        a=k*2.399963; r=(2.3+.5*sin(k))*max(.02,1-ease(2.8,4.6,t))
        z=.10+.7*window(.1,.7,3.2,4.5,t)*(1+sin(k))
        fragments=window(0,.3,3.7,4.65,t)
        g.shard('front' if sin(a)<0 else 'rear',(r*cos(a),r*sin(a),z),(.06*fragments,.10*fragments,.035*fragments),a+t*.2,0)
    ember=window(3.8,4,4.55,4.79,t)
    g.arc('luminous',(0,-.05,.18),.33*(1-ease(4,4.78,t)),0,TAU,.018*ember,4,vertical=True)


def cavity(g,x,y,t,scale,material):
    opening=window(.55,1.55,2.8,4,t)*scale
    if opening<.001: return
    # Abstract body-sized apertures, without any player/armor meshes.
    w=.43*opening; bottom=.16; top=2.6*opening
    contour=[(x+w*cos(a),y,bottom+(top-bottom)*(.5+.5*sin(a))) for a in np.linspace(0,TAU,49)]
    g.mesh('rear',[(x,y,(bottom+top)/2)]+contour,[(0,i,i+1) for i in range(1,49)],5)
    g.tube('rear',[(px,y+.06,pz) for px,_,pz in contour],.045,1)
    g.tube('luminous',contour,.015,material)
    for k in range(7):
        z=.25+k*.32*opening
        g.tube('rear',[(x-w-.13,y,z),(x-w,y,z+.04)],.014,1)
        g.tube('rear',[(x+w+.05,y,z+.05),(x+w+.15,y,z+.05)],.01,1)


def palimpsest(g,t):
    alive=window(0,.18,4.3,4.8,t)
    converge=ease(2.8,3.22,t)
    # Three histories hold briefly at named discontinuities, while ash continues.
    authored=t
    for a,b in ((.72,.80),(1.34,1.43),(2.16,2.23)):
        if a<=t<b: authored=a
    for i in range(3):
        delay=(-.28,.16,.52)[i]
        xx=(i-1)*1.0*(1-converge)
        yy=(i-1)*.35*(1-converge)
        cavity(g,xx,yy,authored+delay,1,2 if i!=1 else 3)
        for j in range(4):
            g.arc('rear',(xx,yy,.03+j*.08),(.65+j*.10)*alive,0,TAU,.008*alive,1,steps=40)
    for k in range(82):
        a=k*2.399963; r=(.6+(k%13)*.23)*(1-.6*ease(.6,1.5,t))
        wrong=t if k%3 else max(0,4.8-t)
        z=(.07+(k%8)*.13)*alive+.12*sin(wrong*3+k)
        c=(r*cos(a+wrong*.12),r*sin(a+wrong*.12),max(.015,z))
        g.shard('front' if c[1]<-.25 else 'rear',c,(.025*alive,.08*alive,.012*alive),a,1 if k%9 else 4)
    # Sparse calibration marks, never full-screen random jitter.
    for k in range(18):
        a=TAU*k/18; r=2.2-.7*converge
        x,y=r*cos(a),r*sin(a)
        g.tube('luminous',[(x,y,.05),(x+.06*cos(a),y+.06*sin(a),.05)],.010*alive,4)
    delayed=window(3.8,4.05,4.45,4.79,t)
    for k in range(3):
        g.arc('luminous',(.15*k,0,1.2),(.72+.08*k)*delayed,0,TAU,.008*delayed,2,True,1.5)


def suture(g,t):
    alive=window(0,.2,4.5,4.79,t)
    split=window(.55,1.5,2.8,4.2,t)
    for side in (-1,1):
        vs=[]; fs=[]; rows=45; cols=13
        for j in range(rows):
            z=.08+3.1*j/(rows-1)
            wave=ease(2.8+j/(rows-1)*.8,3.2+j/(rows-1)*.8,t)
            opening=split*(.65+.32*sin(pi*j/(rows-1)))
            for k in range(cols):
                u=k/(cols-1)
                x=side*(.025+opening+u*.48*split*(1-wave))*alive
                y=.12*sin(j*.44+t*2+u*5)*u+.10*(1-u)
                vs.append((x,y,z*alive))
                if j and k: fs.append((j*cols+k,j*cols+k-1,(j-1)*cols+k-1,(j-1)*cols+k))
        g.mesh('rear',vs,fs,0)
        # Copper seam edges and tension braces articulate independently.
        edge=[vs[j*cols] for j in range(rows)]
        g.tube('luminous',edge,.009*alive,3)
        for j in range(8):
            z=.2+j*.4; local=window(.6+j*.03,1.4,3.2+j*.06,4.4+j*.035,t)
            x=side*(.15+split*(.7+.3*sin(z)))
            g.tube('front' if j%3==0 else 'rear',[(x,0,z),(x+side*.45*local,-.20,z+.16),(x+side*.6*local,.10,z+.42)],.035*local,1)
    for k in range(42):
        a=TAU*k/42; phase=k*.15
        release=ease(2.8+(k%9)*.08,3.4+(k%9)*.08,t)
        pts=[]
        for j in range(24):
            u=j/23; z=.1+2.9*u
            r=(.55+.55*sin(pi*u))*(1+.65*release)
            aa=a+.38*sin(u*5+t+phase)
            pts.append((r*cos(aa)*split,r*sin(aa)*split,z))
        g.tube('front' if sin(a)<-.2 else 'rear',pts,.008*split*(1-release),1 if k%4 else 4)
    for j in range(20):
        z=.12+j*.15
        stitch=window(3.7+j*.025,3.85+j*.025,4.35+j*.015,4.65+j*.006,t)
        w=(.08+.4*split)*stitch
        g.tube('luminous',[(-w,-.13,z),(0,-.18,z+.06),(w,-.13,z+.12)],.012*stitch,2 if j%4==0 else 1)
    if alive>.001:
        w=(.02+.58*split)*alive
        g.mesh('rear',[(-w,.15,.05),(w,.15,.05),(w,.15,3.2*alive),(-w,.15,3.2*alive)],[(0,1,2,3)],5)


def build(variant,frame):
    if variant not in ('witness-engine','palimpsest','black-suture'): raise ValueError(variant)
    if not 1<=frame<=288: raise ValueError(frame)
    g=Geometry(); t=(frame-1)/60
    if frame in (1,288): return g
    ground(g,t,variant)
    {'witness-engine':witness,'palimpsest':palimpsest,'black-suture':suture}[variant](g,t)
    return g
