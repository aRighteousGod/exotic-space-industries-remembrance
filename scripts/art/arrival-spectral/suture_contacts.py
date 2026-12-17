"""Measure a real NeXus obstacle control and locate the closing cohort's floor impact."""
import argparse
import json
from pathlib import Path
import numpy as np


class Source:
    def __init__(self,root):
        receipt=json.loads((root/"receipt.json").read_bytes())
        self.origin=np.array(receipt["emitter_origin_world"],np.float32)
        self.receipt=receipt
        self.terrain=[item for item in json.loads((root/receipt["run"]/"recipe.json").read_bytes())["objects"]
                      if item.get("name") in ("Receiving paving","Sloped receiving apron","Raised paving joint")]
        with np.load(root/"particles.npz") as z:
            self.ids,self.xyz,self.vel,self.offsets=[z[n] for n in ("ids","positions","velocity","offsets")]

    def frame(self,f):
        lo,hi=self.offsets[f-1:f+1]
        return self.ids[lo:hi],self.xyz[lo:hi]+self.origin,self.vel[lo:hi]


def touches_terrain(points,surfaces):
    touched=np.zeros(len(points),bool)
    for surface in surfaces:
        x,y,z=surface["rotation_euler"]
        cx,cy,cz=np.cos([x,y,z]);sx,sy,sz=np.sin([x,y,z])
        rotation=np.array([[cz*cy,cz*sy*sx-sz*cx,cz*sy*cx+sz*sx],
                           [sz*cy,sz*sy*sx+cz*cx,sz*sy*cx-cz*sx],[-sy,cy*sx,cy*cx]])
        local=(points-np.array(surface["location"]))@rotation
        size=np.array(surface["scale"])
        if surface["type"]=="CUBE":
            touched|=np.all(abs(local[:,:2])<size[:2]+.025,axis=1)&(abs(local[:,2]-size[2])<.065)
        else:
            touched|=np.linalg.norm(local/(size+.05),axis=1)<1
    return touched


def terminal(take):
    last=max(i for i,n in enumerate(take.receipt["new_ids"],1) if n)
    previous=take.frame(last-1)[0]
    cohort=np.setdiff1d(take.frame(last)[0],previous,assume_unique=True)
    hits={}
    for f in range(last,take.receipt["frames"]+1):
        ids,p,v=take.frame(f)
        keep=np.isin(ids,cohort,assume_unique=True)
        near=touches_terrain(p[keep],take.terrain)&(v[keep,2]<.15)
        for particle in ids[keep][near]:
            hits.setdefault(int(particle),f)
    return dict(last_birth_frame=last,cohort=len(cohort),hits=len(hits),
                floor_contact_frames=[int(np.percentile(list(hits.values()),q)) for q in (0,25,50,100)] if hits else [])


def control(on,off,matrices=None):
    a=on.frame(16);b=off.frame(16)
    if not np.array_equal(a[0],b[0]):
        raise ValueError("The two birth ID sets differ")
    seed_delta=float(np.max(np.linalg.norm(a[1]-b[1],axis=1)))
    if seed_delta>.0001:
        raise ValueError(f"Unmatched source positions at first emission: {seed_delta}")
    crown=np.array([-.30,-.055,1.38])
    radii=np.array([.10,.155,.155])
    rows=[]; near_ids=set(); cross_ids=set()
    for f in range(16,121):
        ids,p,v=on.frame(f); other,q,w=off.frame(f)
        if not np.array_equal(ids,other):
            raise ValueError(f"Particle cohorts differ at frame {f}")
        if matrices:
            transform=np.array(matrices[str(f)])
            crown=transform[:3,3]
            local=(q-crown)@np.linalg.inv(transform[:3,:3]).T
            off_distance=np.linalg.norm(local,axis=1)
        else:
            off_distance=np.linalg.norm((q-crown)/radii,axis=1)
        near=(off_distance<1.35)
        if near.any():
            displacement=np.linalg.norm(p[near]-q[near],axis=1)
            near_ids.update(map(int,ids[near]))
            cross_ids.update(map(int,ids[off_distance<.85]))
            rows.append(dict(frame=f,near=int(near.sum()),mean_displacement=float(displacement.mean()),
                mean_velocity_difference=float(np.linalg.norm(v[near]-w[near],axis=1).mean()),
                on_left=int((p[near,0]<crown[0]).sum()),on_right=int((p[near,0]>=crown[0]).sum())))
    if not cross_ids or not rows:
        raise ValueError("The matched control did not pass through the crown")
    return dict(first_birth_max_position_delta=seed_delta,unique_near_control_ids=len(near_ids),
                unique_control_ids_inside_crown=len(cross_ids),poses=rows)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path);cli.add_argument("--control",type=Path);cli.add_argument("--output",type=Path,required=True)
    cli.add_argument("--guide-frames",type=Path,help="Original Blender object matrix for each moving crown pose")
    args=cli.parse_args()
    take=Source(args.source); report={"terminal":terminal(take)}
    if args.control:
        matrices=json.loads(args.guide_frames.read_bytes()) if args.guide_frames else None
        report["crown"]=control(take,Source(args.control),matrices)
    args.output.write_text(json.dumps(report,indent=2))
    print(report["terminal"])
    if "crown" in report: print({k:v for k,v in report["crown"].items() if k!="poses"})
