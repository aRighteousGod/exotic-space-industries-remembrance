"""Join the unchanged Moth Eye solve with a separately baked, lid-only NeXus emitter."""
import argparse
import hashlib
import json
from pathlib import Path
from contextlib import ExitStack
import shutil
import uuid
import zipfile

import numpy as np

LID_ID_OFFSET = 1 << 30


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def source(folder, peak, lifespan):
    info=json.loads((folder/"receipt.json").read_bytes())
    archive=folder/"particles.npz"
    if (info["state"]!="complete" or info["peak"]!=peak or info["frames"]!=336
            or info["lifespan_ticks"]!=lifespan or digest(archive)!=info["sha256"]):
        raise ValueError(f"Incompatible native particle source: {folder}")
    return info


def join(base, lids, destination):
    parent=source(base,128000,80)
    extra=source(lids,15720,40)
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True,exist_ok=True)
    # A normal sibling acquires the repository ACL on Windows. Python private
    # temporary directories would retain their restrictive ACL after rename.
    with ExitStack() as cleanup:
        stage=destination.with_name(destination.name+"-building-"+uuid.uuid4().hex)
        stage.mkdir()
        cleanup.callback(shutil.rmtree,stage,ignore_errors=True)
        output=stage/"particles.npz"
        with np.load(base/"particles.npz") as body, np.load(lids/"particles.npz") as lid:
            steps=body["offsets"]
            lid_steps=lid["offsets"]
            offsets=steps+lid_steps
            counts=np.diff(offsets)
            if len(counts)!=336 or counts.max()!=143720:
                raise ValueError("Unexpected native population")
            if set(body.files)!=set(lid.files):
                raise ValueError("Native channels differ")
            with zipfile.ZipFile(output,"w",zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as archive:
                for name in body.files:
                    joined=offsets
                    if name!="offsets":
                        a,b=body[name],lid[name]
                        if name=="ids":
                            if a.max()>=LID_ID_OFFSET or b.max()>=LID_ID_OFFSET or min(a.min(),b.min())<0:
                                raise ValueError("Native ID namespaces overlap")
                            b=b+np.int32(LID_ID_OFFSET)
                        joined=np.empty((int(offsets[-1]),*a.shape[1:]),a.dtype)
                        for f in range(336):
                            start,stop=offsets[f:f+2]
                            body_end=start+steps[f+1]-steps[f]
                            joined[start:body_end]=a[steps[f]:steps[f+1]]
                            joined[body_end:stop]=b[lid_steps[f]:lid_steps[f+1]]
                    with archive.open(name+".npy","w",force_zip64=True) as member:
                        np.lib.format.write_array(member,joined,allow_pickle=False)
                    if name!="offsets":
                        del a,b,joined
        receipt=dict(state="complete",frames=336,fps=60,peak=int(counts.max()),counts=counts.tolist(),
                     new_ids=(np.array(parent["new_ids"])+extra["new_ids"]).tolist(),
                     unique_native_ids=parent["unique_native_ids"]+extra["unique_native_ids"],
                     lid_id_offset=LID_ID_OFFSET,plateau_first_frame=81,solver="PBD",
                     source_emitters=[dict(name="original",peak=128000,lifespan_ticks=80,sha256=parent["sha256"]),
                                      dict(name="additional-lids",peak=15720,lifespan_ticks=40,sha256=extra["sha256"])],
                     sha256=digest(output))
        (stage/"receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
        stage.rename(destination)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("base","lids","destination"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    join(args.base,args.lids,args.destination)
