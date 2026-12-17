"""Locate each landing in the approved blast's own rendered particle tracks."""
import argparse
import json
from pathlib import Path

import numpy as np

from scar_maps import FAMILIES,release_ticks


def channels(ids):
    state=ids.astype(np.uint32)
    result=[]
    for _ in range(6):
        state=state*np.uint32(747796405)+np.uint32(2891336453)
        word=((state>>((state>>28)+4))^state)*np.uint32(277803737)
        result.append((((word>>22)^word)>>8).astype(np.float32)/16777216.)
    return result


def intensity(data):
    rgb=data[:,4:7].astype(np.float32)
    luminance=rgb[:,0]*.2126+rgb[:,1]*.7152+rgb[:,2]*.0722
    return np.square(data[:,3].astype(np.float32))*luminance


def register(root,blast,native,family):
    folder=root/"registration"
    folder.mkdir(parents=True,exist_ok=True)
    original=blast/(family+"-impact")
    collision=native/(family+"-impact")
    ids=np.load(collision/"ids.npy")
    assert np.array_equal(ids,np.load(original/"ids.npy"))
    h,j,k,m,l,threshold_sample=channels(ids)
    ix=np.flatnonzero(l>=(.025 if family=="eclipse-engine" else .15))
    fast=family in ("fractured-helios","shear-star","viridian-thorn")
    reference=78 if fast else 110
    birth=release_ticks(ids,FAMILIES.index(family),False)
    release=np.load(collision/"release.npy")
    touch=np.load(collision/"contact.npy")
    assert touch.min()>=0
    poses=np.stack([np.load(p)[:,:2] for p in sorted(collision.glob("pose-*.npy"))])
    rows=np.arange(len(ids))
    initial=(poses[touch//2,rows].astype("f")+poses[(touch+1)//2,rows].astype("f"))*.5
    # The original impact export stores visible particles in native ID order.
    # Prove the row identity on the plume bodies as well as the outer grains.
    # Early frames can contain the whole population, later frames omit only
    # the central flash. Intermediate membership is deliberately skipped.
    mismatches=[]
    checked_body=0
    all_ix=np.arange(len(ids))
    for tick in range(47,reference+16,3):
        src=np.load(original/f"{tick:03}.npy",mmap_mode="r")
        if len(src)==len(ids):
            order=all_ix
        elif len(src)==len(ix):
            order=ix
        else:
            continue
        selected=birth[order]==tick
        if selected.any():
            rows=order[selected]
            mismatches.extend(np.linalg.norm(src[selected,:2].astype("f")-release[rows,:2],axis=1))
            checked_body+=int(np.count_nonzero((l[rows]>=.15)&(l[rows]<=.8)))
    assert checked_body>1000 and np.percentile(mismatches,99)<.015,(family,checked_body,np.percentile(mismatches,99))
    ref=np.load(original/f"{reference:03}.npy")
    peak=intensity(ref)
    # A single plume sheds hot material over its descent. Each ID deposits
    # during its own visible fade. The independent sixth hash prevents a
    # correlation between landing time and plume number.
    threshold=.045+.60*threshold_sample[ix]**1.5
    landed=np.zeros(len(ix),dtype=bool)
    target=initial.copy()
    ticks=np.rint(birth+touch).astype(np.int16)
    last=177
    for tick in range(reference+1,last+1):
        data=np.load(original/f"{tick:03}.npy",mmap_mode="r")
        assert len(data)==len(ix),(family,tick,len(data),len(ix))
        now=(intensity(data)<=peak*threshold)&~landed
        if tick==last: now=~landed
        target[ix[now]]=data[now,:2]
        ticks[ix[now]]=tick
        landed|=now
    assert landed.all()
    offset=target-initial
    # Only the decaying plume material is transported. The central flash
    # retains its early native contact. Record the original contact for audit.
    np.savez_compressed(folder/(family+".npz"),ids=ids,offset=offset,contact_tick=ticks)
    body=(l>=.15)&(l<=.8)
    shifts=np.linalg.norm(offset[body],axis=1)
    receipt={"family":family,"matched_particle_ids":int(len(ix)),"source_tick":reference,
             "checked_count":len(mismatches),"checked_plume_body_count":checked_body,
             "row_match_p99_tiles":float(np.percentile(mismatches,99)),
             "touchdown_ticks_p05_p50_p95":np.percentile(ticks[body],[5,50,95]).tolist(),
             "old_to_new_distance_tiles_p05_p50_p95":np.percentile(shifts,[5,50,95]).tolist()}
    (folder/(family+".json")).write_text(json.dumps(receipt,indent=2))
    print(receipt,flush=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    ap.add_argument("--native",type=Path,required=True)
    ap.add_argument("--blast",type=Path,default=Path("D:/ESIR/plasma-turret-27t-64px/native"))
    ap.add_argument("--family",choices=FAMILIES,action="append")
    a=ap.parse_args()
    for f in a.family or FAMILIES:register(a.root,a.blast,a.native,f)
