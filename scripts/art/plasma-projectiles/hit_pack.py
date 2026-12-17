"""Pack and verify the four independent RGBA16 layers of each target hit."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from hit_glow import digest, emission, read_rows
from hit_motion import CELL, FAMILIES, FRAMES
from stage import glow, png_frames

ROLES=("surface","surface-glow","sparks","sparks-glow")


def pack(root,destination,family):
    source=root/"render"/family
    proof=json.loads((source/"render.json").read_text())
    assert proof["quality"]["profile"]=="final"
    out=destination/family
    out.mkdir(parents=True,exist_ok=True)
    sheets={role:np.empty((6*CELL,8*CELL,4),dtype=np.uint16) for role in ROLES}
    for strip in proof["strips"]:
        index=strip["first"]
        path=source/f"strip-{index:02}.png"
        assert digest(path)==strip["sha256"]
        raw=np.concatenate([v for _,v in read_rows(path,8*CELL,2*CELL)])
        for col in range(8):
            target=np.s_[index//8*CELL:(index//8+1)*CELL,col*CELL:(col+1)*CELL]
            for row,role in enumerate(("surface","sparks")):
                cell=raw[row*CELL:(row+1)*CELL,col*CELL:(col+1)*CELL]
                optical=glow(cell.astype(np.float32)/65535)
                sheets[role][target]=optical
                sheets[role+"-glow"][target]=emission(optical)
    report={}
    for role,atlas in sheets.items():
        filename=f"{family}-hit-{role}.png"
        path=out/filename
        png_frames.write_frame(path,atlas.astype(">u2").view(np.uint8).reshape(6*CELL,8*CELL,8),16,[(b"sRGB",bytes(1))])
        decoded=hashlib.sha256()
        for _,region in read_rows(path,8*CELL,6*CELL):
            decoded.update(region.tobytes())
        assert decoded.digest()==hashlib.sha256(atlas.tobytes()).digest()
        cells=atlas.reshape(6,CELL,8,CELL,4).transpose(0,2,1,3,4).reshape(FRAMES,CELL,CELL,4)
        alpha=cells[:,:,:,3]
        masses=alpha.sum(axis=(1,2))
        assert masses.max()>65535*5 and masses[-1]==0,(role,masses.tolist())
        assert not (alpha[:,:2].any() or alpha[:,-2:].any() or alpha[:,:,:2].any() or alpha[:,:,-2:].any()),role
        report[role]={"file":filename,"sha256":digest(path),"rgba16":decoded.hexdigest(),
                      "emission_or_coverage":masses.tolist()}
    (out/"hit.json").write_text(json.dumps({"family":family,"frames":FRAMES,"ticks_per_frame":2,
        "source_px_per_tile":64,"cell":CELL,"gpu_quality":proof["quality"]["profile"],"layers":report},indent=2))
    print(family,"four verified 16-bit hit layers",flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("destination",type=Path)
    args=parser.parse_args()
    for family in FAMILIES:
        pack(args.root,args.destination,family)
