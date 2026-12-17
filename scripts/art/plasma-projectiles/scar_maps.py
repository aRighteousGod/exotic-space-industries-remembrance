"""Turn ID-matched NeXus contacts into animated glass, ash and heat fields."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image

from spectral_motion import IMPACTS

FAMILIES=list(IMPACTS)
N=704
WIDTH=27.5
FRAMES=121  # Every fourth gameplay tick, including a matching cold pose at 480.
YY,XX=np.indices((N,N),dtype="f")
X=(XX+.5-N/2)*(WIDTH/N)
Y=(N/2-YY-.5)*(WIDTH/N)
RAD=np.hypot(X,Y)
THETA=np.arctan2(Y,X)
COLORS=[(1,.41,.075),(.98,.22,.63),(1,.57,.055),(.99,.19,.135),(.08,.57,1),(.49,.92,.13)]


def clamp(x):
    return np.clip(x,0,1)


def smooth(x):
    x=clamp(x)
    return x*x*(3-2*x)


def soft(a, radius):
    """Separable box filter with a constant-zero boundary."""
    out=a
    for axis in (0,1):
        pads=[(0,0),(0,0)]
        pads[axis]=(radius+1,radius)
        total=np.pad(out,pads).cumsum(axis=axis,dtype=np.float32)
        hi=[slice(None),slice(None)]
        lo=hi.copy()
        hi[axis]=slice(2*radius+1,None)
        lo[axis]=slice(None,-2*radius-1)
        out=(total[tuple(hi)]-total[tuple(lo)])/(2*radius+1)
    return out


def noise(rng, spacing):
    side=max(2,round(N/spacing))
    values=rng.random((side,side),dtype=np.float32)
    return np.asarray(Image.fromarray(values).resize((N,N),Image.Resampling.BICUBIC))


def cracks(rng, coarse, middle):
    # Unequal, skewed cells with interrupted edges and smaller branch fractures.
    u=(XX+14*(coarse-.5)+3*np.sin(Y*1.35))/21
    v=(YY+11*(middle-.5)+2*np.cos(X*.9))/17
    cx,cy=np.floor(u).astype(int),np.floor(v).astype(int)
    n=64
    seeds=rng.uniform(.07,.93,(n,n,2)).astype("f")
    nearest=np.full((N,N),10,dtype="f")
    second=nearest.copy()
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            jitter=seeds[(cy+dy)%n,(cx+dx)%n]
            d=np.hypot(cx+dx+jitter[:,:,0]-u,cy+dy+jitter[:,:,1]-v)
            second=np.minimum(second,np.maximum(nearest,d))
            nearest=np.minimum(nearest,d)
    return np.exp(-((second-nearest)*19/.92)**2).astype("f")


def release_ticks(ids,family,pilot):
    s=np.asarray(ids,dtype=np.uint32)
    channel=[]
    for _ in range(5):
        s=s*np.uint32(747796405)+np.uint32(2891336453)
        word=((s >> ((s>>28)+4))^s)*np.uint32(277803737)
        channel.append((((word>>22)^word)>>8).astype("f")/16777216.)
    h,_,k,_,l=channel
    birth=37+np.floor(33*h) if family in (2,3,5) else 57+np.floor(45*h)
    if not pilot:
        birth+=np.where(l>.8,np.floor(30+16*k),0)
    return birth.astype("f")


class Surface:
    def __init__(self,root,family,pilot=False,registration=None):
        self.family=family
        self.idx=FAMILIES.index(family)
        folder=root/(family+"-impact")
        ids=np.load(folder/"ids.npy")
        self.ids=np.arange(len(ids))
        self.n=len(ids)
        self.birth=release_ticks(ids,self.idx,pilot)
        self.offset=None
        self.landing_tick=None
        if registration is not None:
            with np.load(registration) as registered:
                assert np.array_equal(ids,registered["ids"])
                self.offset=registered["offset"]
                self.landing_tick=registered["contact_tick"].astype("f")
        self.touch=np.load(folder/"contact.npy")
        self.active=self.touch>=0
        self.poses=np.stack([np.load(p)[:,:2] for p in sorted(folder.glob("pose-*.npy"))])
        self.last=2*(len(self.poses)-1)
        self.rest=np.zeros(self.n,dtype=np.int16)
        for index,pose in enumerate(self.poses[:-1]):
            displacement=pose.astype("f")-self.poses[-1].astype("f")
            mobile=(displacement[:,0]**2+displacement[:,1]**2)>(.009**2)
            self.rest[mobile]=2*(index+1)
        release=np.load(folder/"release.npy")
        self.weight=np.maximum(0,release[:,6]*80-.41)**1.55
        self.weight*= (.72+.55*release[:,7:10].max(1))
        self.contact=self.points(np.maximum(self.touch,0))
        self.low=128 if pilot else 440
        final=self.points(np.full(self.n,self.last))
        raw=self.mass(final,self.weight*self.active)
        core=raw[(RAD>2)&(RAD<11)]
        self.ref=max(.01,float(np.percentile(core,94)))
        rng=np.random.default_rng(8041+self.idx*333)
        self.coarse=noise(rng,43)
        self.middle=noise(rng,12)
        self.fine=noise(rng,2)
        self.cracks=cracks(rng,self.coarse,self.middle)
        # Anchor the last settling feature in a high-density, actually deposited
        # cluster. Pick direction and radius in keeping with the family's lobe.
        preference=[(-2,-6),(5,1),(-5,5),(3,3),(0,-5),(2,-3)][self.idx]
        sample_x=np.clip((final[:,0]*N/WIDTH+N/2).astype(int),0,N-1)
        sample_y=np.clip((-final[:,1]*N/WIDTH+N/2).astype(int),0,N-1)
        score=np.minimum(2.2,raw[sample_y,sample_x]/self.ref)*np.exp(
            -((final[:,0]-preference[0])**2+(final[:,1]-preference[1])**2)/15)
        score*=self.active*(self.weight>.12)
        score*=.12+.88*smooth((self.rest-48)/23)
        self.hero=int(np.argmax(score))
        self.origin=np.asarray(final[self.hero],dtype=float)
        vector=final[self.hero]-self.contact[self.hero]
        length=np.linalg.norm(vector)
        self.vector=vector/length if length>.02 else np.array([.8,.6])
        self.feather=smooth((13.64-RAD)/.25)

    def points(self,step):
        sample=np.clip(step*.5,0,len(self.poses)-1)
        a=sample.astype(np.intp)
        b=np.minimum(a+1,len(self.poses)-1)
        part=(sample-a).astype("f")[:,None]
        xy=self.poses[a,self.ids].astype("f")*(1-part)+self.poses[b,self.ids].astype("f")*part
        return xy if self.offset is None else xy+self.offset

    def mass(self,xy,weight):
        n=self.low
        u=np.clip((xy[:,0]/WIDTH+.5)*n-.5,0,n-1.001)
        v=np.clip((.5-xy[:,1]/WIDTH)*n-.5,0,n-1.001)
        ix=u.astype(np.intp); iy=v.astype(np.intp)
        fx=u-ix; fy=v-iy
        loc=iy*n+ix
        raw=np.zeros(n*n,dtype="f")
        for off,share in ((0,(1-fx)*(1-fy)),(1,fx*(1-fy)),(n,(1-fx)*fy),(n+1,fx*fy)):
            raw+=np.bincount(loc+off,weights=weight*share,minlength=n*n).astype("f")
        raw=raw.reshape(n,n)
        raw=.37*raw+.63*soft(raw,1)
        return np.asarray(Image.fromarray(raw).resize((N,N),Image.Resampling.BICUBIC)).clip(min=0)

    def sample(self,tick):
        if self.landing_tick is None:
            relative=np.maximum(0,tick-self.birth)/(480-self.birth)
            step=np.interp(relative,[0,.13,.32,.58,.83,1],[0,27,42,56,68,self.last]).astype("f")
            landed=smooth((step-self.touch+.4)/2.3)*self.active
        else:
            relative=clamp((tick-self.landing_tick)/(480-self.landing_tick))
            drift=np.interp(relative,[0,.14,.38,.72,1],[0,.22,.51,.78,1]).astype("f")
            step=self.touch+(self.last-self.touch)*drift
            landed=smooth((tick-self.landing_tick+1)/7)*self.active
        pos=self.points(step)
        w=self.weight*landed
        slip=self.mass(pos,w)/self.ref
        moving=self.mass(pos,w*smooth((self.rest+.5-step)/5))/self.ref
        touch=self.mass(self.contact,w)/self.ref
        mid=self.mass(.40*self.contact+.60*pos,w)/self.ref
        d=(.63*slip+.19*touch+.18*mid)
        age=clamp(relative[self.hero])
        centre=pos[self.hero]
        dx=X-centre[0]; dy=Y-centre[1]
        u=dx*self.vector[0]+dy*self.vector[1]
        v=-dx*self.vector[1]+dy*self.vector[0]
        # Local deformation of the last contact. A slowing bead flattens, a
        # ridge folds over, or a pool retracts according to its impact family.
        lengths=[1.00,1.48,1.32,1.06,1.52,1.20]
        widths=[.42,.32,.34,.46,.72,.40]
        settle=smooth(age)
        extend=lengths[self.idx]*(.70+.30*settle)
        width=widths[self.idx]*(.66+.34*settle)
        bent=v+.18*np.sin(2.2*u+self.idx+1.3*settle)
        feature=np.exp(-((u/extend)**2+(bent/width)**2)*1.4)*landed[self.hero]
        warp=(1-settle)*(.09+.11*self.middle)
        ridges=.5+.5*np.sin((X*.86+Y*.46)*8+9*self.coarse+4*self.middle
                              +(.8+2*self.idx)*np.sin(THETA*2.0+RAD*.6)+warp*8)
        glass=smooth((d-.135+.15*(self.coarse-.5))/.82)*smooth(d/.21)
        glass=np.maximum(glass,.92*feature)
        gaps=self.cracks*(.55+.45*self.middle)
        height=glass*(.34+.23*self.coarse+.12*self.middle+.13*ridges+.065*self.fine-.25*gaps)
        height+=feature*(.21+.22*(1-settle))
        ash=(1-np.exp(-1.55*d))*(.47+.30*self.fine)
        alpha=clamp((ash+(1-ash)*glass*.96)*self.feather)
        rough=clamp(.88-.64*glass+.24*gaps+.10*(self.middle-.5))
        surf=np.stack((clamp(height),glass,rough,alpha),axis=2)
        # Thin sheets cool earlier. The localized feature is fed until its
        # final motion; no uniform overlay is applied to the cold ground.
        phase=tick/480
        life=.48+.31*glass+.16*self.coarse
        thermal=smooth((life-phase)/.29)
        seam=glass*(gaps*.86+.14*ridges**8)*(.55+.65*self.middle)
        motion_heat=clamp(moving/np.maximum(.06,slip))*smooth(slip/.27)
        hot=(seam*np.maximum(thermal,.53*motion_heat)+.12*glass*np.maximum(thermal**2,.33*motion_heat))
        tip=np.exp(-((u/(extend*.75))**2+(bent/(width*.52))**2)*1.65)*landed[self.hero]
        # Keep the last small knot discernible on pale terrain while its
        # footprint contracts. The surrounding fissures use their own cooling.
        terminal=clamp((480-tick)/58)**.78
        hot+=terminal*(.82*tip+.53*feature*gaps)
        hot=clamp(hot)*self.feather
        if tick>=480:
            hot.fill(0)
        return np.uint8(np.rint(clamp(surf)*255)),np.uint8(np.rint(hot*255)),{
            "hero_xy":centre.tolist(),"settled_fraction":float(landed.mean()),
            "hero_lit":int(hot[(abs(dx)<.55)&(abs(dy)<.55)].max(initial=0)*255)}


def make(root,family,pilot=False,native_root=None):
    folder=root/("pilot-maps" if pilot else "maps")/family
    folder.mkdir(parents=True,exist_ok=True)
    native=native_root or root/("pilot" if pilot else "native")
    registration=root/"registration"/(family+".npz")
    field=Surface(native,family,pilot,registration if registration.exists() else None)
    records=[]
    for frame in range(FRAMES):
        if pilot and frame not in (0,38,65,105,119,120):
            continue
        body,heat,record=field.sample(frame*4)
        Image.fromarray(body).save(folder/f"glass-{frame:03}.png",compress_level=1)
        Image.fromarray(heat).save(folder/f"heat-{frame:03}.png",compress_level=1)
        records.append(dict(record,frame=frame))
    (folder/"maps.json").write_text(json.dumps({"frames":records,"hero_id":int(
        np.load(native/(family+"-impact")/"ids.npy")[field.hero]),"hero_final":field.origin.tolist(),
        "density_reference":field.ref,"pitch":WIDTH,"map_size":N,"pilot":pilot,
        "registered_to_blast":field.offset is not None},indent=2))


if __name__=="__main__":
    from concurrent.futures import ThreadPoolExecutor
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("--family",action="append",choices=FAMILIES)
    ap.add_argument("--pilot",action="store_true")
    args=ap.parse_args()
    root=args.root.resolve()
    assert (root/("pilot" if args.pilot else "native")/"complete.json").exists()
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda f:make(root,f,args.pilot),args.family or FAMILIES))
