"""Blender entry point for the A/B review, using completed NeXus particle caches."""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from render import configure, GpuLock, gpu_memory
from variant_art import PERIOD, SURFACE, SLOTS, NATIVE_DIR, PAGE_DIR, counts
from particle_shader import material, page

def main(root,refresh_material=None,refresh_family=(),refresh_free=()):
    cache=root/NATIVE_DIR
    output=root/"variant-review"/PAGE_DIR
    output.mkdir(parents=True,exist_ok=True)
    lock=GpuLock()
    try:
        scene,_,gpu=configure()
        scene.cycles.transparent_max_bounces=128
        mat=material()
        for key,period in PERIOD.items():
            selected=bool(refresh_material or refresh_family or refresh_free)
            if selected and key!=refresh_material and key not in refresh_family and key not in refresh_free: continue
            hashes={}
            for v in ("a","b"):
                source=cache/f"{key}-{v}.npy"
                poses=np.load(source)
                assert poses.shape==(97,SLOTS,3)
                assert np.max(abs(poses[0,:SURFACE]-poses[period,:SURFACE]))<.002,key
                hashes[v]=hashlib.sha256(source.read_bytes()).hexdigest()
                for role,count in counts(key,v).items():
                    if key==refresh_material and role=="attached": continue
                    if key in refresh_free and role!="free": continue
                    if key=="arc" and role=="attached" and v=="b":
                        reference=np.load(cache/"arc-a.npy")
                        assert np.max(abs(reference[:,:SURFACE]-poses[:,:SURFACE]))<.002
                        continue
                    for start in range(0,count,32):
                        part=output/f"{key}-{v}-{role}-{start}.png"
                        if part.exists() and not selected: continue
                        while min(it["free"] for it in gpu_memory())<1280*1024**2: time.sleep(3)
                        ticks=list(range(start,min(start+32,count)))
                        page(scene,mat,part,key,v,role,ticks,poses)
            (output/(key+".json")).write_text(json.dumps(dict(gpu=gpu,samples=scene.cycles.samples,
                min_samples=scene.cycles.adaptive_min_samples,threshold=scene.cycles.adaptive_threshold,
                tile=256,native_sha256=hashes,native_particles_per_variant=SLOTS,
                attached_slots=SURFACE,secondary_slots=SLOTS-SURFACE,
                native_source=NATIVE_DIR,render_method="One analytically shaded footprint per visible native particle ID.")))
    finally:
        lock.close()

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("root",type=Path)
    cli.add_argument("--refresh-material",choices=PERIOD)
    cli.add_argument("--refresh-family",nargs="+",choices=PERIOD,default=[])
    cli.add_argument("--refresh-free",nargs="+",choices=PERIOD,default=[])
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    main(args.root.resolve(),args.refresh_material,args.refresh_family,args.refresh_free)
