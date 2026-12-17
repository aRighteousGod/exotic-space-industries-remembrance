import json,sys
from collections import defaultdict
import numpy as np
from PIL import Image
from build import WORK,OUT,BASE,NAME
from particle_benchmark import digest
from spectral_motion import TITLES

def read(v,mode):return WORK/(v+"-"+mode)/"write/script-output/study"
def traces(mode):
    r,c=[json.loads((read(v,mode)/"traces.json").read_text()) for v in ("reference","candidate")]
    # Surfaces update independently; preserve the entire ordered stream within each surface and tick.
    def groups(rows):
        g=defaultdict(list)
        for row in rows:g[row[3],row[0]].append(row)
        return g
    ref,cur=groups(r),groups(c)
    diff=[k for k in sorted(set(ref)|set(cur)) if ref[k]!=cur[k]]
    if diff:
        k=diff[0];print("First difference",k,len(ref[k]),len(cur[k]),ref[k][:1],cur[k][:1],flush=True)
    result=dict(reference_particles=len(r),candidate_particles=len(c),different_surface_ticks=len(diff),
        families={key:sum(x[2]==key for x in r) for key in TITLES},
        reference=json.loads((read("reference",mode)/"done.json").read_text()),
        candidate=json.loads((read("candidate",mode)/"done.json").read_text()))
    return result

def optics(mode):
    roots=[read(v,mode) for v in ("reference","candidate")]
    def im(p):
        with Image.open(p) as f:return np.array(f.convert("RGB"),dtype=np.int16)
    floor=im(roots[0]/"light/000.png")
    assert np.array_equal(floor,im(roots[1]/"light/000.png")),"Backgrounds differ"
    results={}
    for phase in ("light","full"):
        a,b=[r/phase for r in roots];names=sorted(p.name for p in a.glob("*.png"))
        assert names==sorted(p.name for p in b.glob("*.png"))
        frames=[]
        family_rows={k:[] for k in TITLES}
        for n in names:
            ref,can=im(a/n),im(b/n)
            d=abs(ref-can).max(2)
            mask=abs(ref-floor).max(2)>=5
            frames.append([int(n[:-4])-1,int(d.max()),int(d.sum()),int(abs(ref-floor).sum()),int(abs(can-floor).sum())])
            for i,key in enumerate(TITLES):
                y,x=divmod(i,3);patch=d[y*300:y*300+300,x*300:x*300+300]
                area=mask[y*300:y*300+300,x*300:x*300+300]
                family_rows[key].append([int(patch.max()),int((patch>2).sum()),int(patch[area].sum()),int(area.sum())])
        results[phase]={"frames":len(frames),"max_rgb":max(f[1] for f in frames),"identical":sum(f[1]==0 for f in frames),
            "families":{k:dict(max_rgb=max(x[0] for x in a),num_above_2=sum(x[1] for x in a),
                         visible_mean=sum(x[2] for x in a)/max(1,sum(x[3] for x in a))) for k,a in family_rows.items()},
            "by_age":frames}
        print(phase,results[phase]["max_rgb"],results[phase]["identical"],"early",frames[:8],"late",frames[-4:])
    return results

if __name__=="__main__":
    r={"reference_sha256":digest(BASE),"candidate_sha256":digest(OUT/(NAME+".zip"))}
    for m in ("trace","terrain-edit"):
        r[m]=traces(m);print(m,r[m],flush=True)
    if "--optics" in sys.argv:
        for m in ("optics","optics-engine"):r[m]=optics(m)
    if "--fractional" in sys.argv:r["optics-fractional"]=optics("optics-fractional")
    (OUT/"verification.json").write_text(json.dumps(r,indent=2))
    fixed=r["trace"]
    assert fixed["different_surface_ticks"]==0 and all(fixed["families"].values()),"Fixed-terrain particle replay differs"
    for mode in ("optics","optics-engine","optics-fractional"):
        if mode in r:
            light=r[mode]["light"]
            assert light["frames"]==140 and light["identical"]==140,(mode,"night light mismatch")
