"""Render the chosen NeXus fields at Regular Final unless Ultra is requested."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from render import configure, GpuLock, gpu_memory
from particle_shader import material, page
from selected_art import PERIOD, RELEASE, selected_marks
import reaction_art
import discharge_art
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/".codex/skills/meshy-blender-spritesheet/scripts"))
from render_quality import configure_quality, PROFILES

def main(root,detail=False,quality="final",reactions=False,kinetic=False,teal=False,discharge=False,
         families=(),output=None):
    cache="native" if reactions or kinetic or teal or discharge else "native-detail" if detail else "native-selected"
    periods=reaction_art.KINETIC_PERIOD if kinetic else reaction_art.PERIOD if reactions else PERIOD
    if teal: periods=reaction_art.TEAL_PERIOD
    releases=reaction_art.RELEASE if reactions else RELEASE
    shade=reaction_art.reaction_marks if reactions or kinetic or teal else selected_marks
    if discharge:
        periods, shade = discharge_art.PERIOD, discharge_art.marks
    revised={"arc","oxyfluoride","compound"}
    available=set(periods)
    if detail: available &= revised
    elif (root/"native-detail/periods.json").exists(): available -= revised
    if set(families)-available:
        raise ValueError("Family has no selected native field in this study: "+", ".join(sorted(set(families)-available)))
    output=output or root/("pages-detail" if detail else "pages")
    output.mkdir(parents=True,exist_ok=True)
    lock=GpuLock()
    try:
        scene,_,gpu=configure()
        # The atlas packer reduces each supersampled cell independently. The
        # transparent depth budget keeps overlapping particle kernels visible.
        tile=128*PROFILES[quality]["supersampling"]
        configure_quality(argparse.Namespace(quality=quality,supersampling=1,transparent_bounces=128),scene,tile,tile)
        mat=material()
        for key,period in periods.items():
            if key not in available or (families and key not in families): continue
            source=root/cache/(key+".npy")
            poses=np.load(source)
            count_ids=reaction_art.KINETIC_ALLOCATION[key] if kinetic else reaction_art.ALLOCATION[key] if reactions else 1024
            if teal: count_ids=reaction_art.TEAL_ALLOCATION[key]
            if discharge: count_ids=discharge_art.ALLOCATION[key]
            manifest=output/(key+".json")
            if discharge and manifest.is_file():
                previous=json.loads(manifest.read_text())
                if previous.get("release_size")!=192 or previous["native_sha256"]!=hashlib.sha256(source.read_bytes()).hexdigest():
                    raise ValueError("Use a fresh study directory for the changed Compound render.")
            assert poses.shape==(max(periods.values())+1,count_ids,3) and np.isfinite(poses).all()
            assert abs(poses[0,:640]-poses[period,:640]).max()<.002,key
            if teal:
                # Interleave the selected teal eddies beneath the new moving lip.
                # Both fields use the same orthographic origin and 60 Hz clock.
                original=root.parent/"native-selected/hexafluoride.npy"
                base_hash=hashlib.sha256(original.read_bytes()).hexdigest()
                baseline=json.loads((root.parent/"pages/hexafluoride.json").read_text())
                assert base_hash==baseline["native_sha256"]
                eddies=np.load(original)
                mist_ids=np.flatnonzero(np.arange(768)%4<2)
                samples=np.linspace(0,639,len(mist_ids)).round().astype(int)
                old_time=(np.arange(period+1)%84)*96/84
                lower=np.floor(old_time).astype(int)
                weight=(old_time-lower)[:,None,None]
                poses[:,mist_ids]=((1.-weight)*eddies[lower[:,None],samples]+
                                   weight*eddies[(lower+1)[:,None],samples])
            runs={"attached":period}
            if kinetic or teal or discharge:
                packets=reaction_art.TEAL_RELEASES if teal else reaction_art.KINETIC_RELEASES
                if discharge: packets=discharge_art.RELEASES
                for i,(_,life,_) in enumerate(packets.get(key,[]),1):
                    runs["free" if i==1 else f"free{i}"]=life
            elif key in releases: runs["free"]=releases[key][1]
            for role,count in runs.items():
                cell_size = 192 if discharge and role.startswith("free") else 128
                for start in range(0,count,32):
                    path=output/f"{key}-{quality}-{role}-{start}.png"
                    if path.exists(): continue
                    while min(g["free"] for g in gpu_memory())<1280*1024**2: time.sleep(3)
                    page(scene,mat,path,key,"teal-folds" if teal else "kinetic" if kinetic else "selected",role,list(range(start,min(count,start+32))),
                         poses,shade=shade,center=(0.,0.),tile=cell_size*PROFILES[quality]["supersampling"],span=2.65*cell_size/128)
            (output/(key+".json")).write_text(json.dumps(dict(gpu=gpu,samples=scene.cycles.samples,
                min_samples=scene.cycles.adaptive_min_samples,threshold=scene.cycles.adaptive_threshold,
                native_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),native_cache=cache,roles=runs,
                quality=quality,tile=tile,particles=count_ids,**({"release_size":192} if discharge else {}),
                **({"underlying_eddy_sha256":base_hash,"retained_eddy_particles":len(mist_ids)} if teal else {})),indent=2))
    finally:
        lock.close()

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("root",type=Path)
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument("--detail",action="store_true")
    mode.add_argument("--reactions",action="store_true")
    mode.add_argument("--kinetic",action="store_true")
    mode.add_argument("--teal-folds",action="store_true")
    mode.add_argument("--compound-discharge",action="store_true")
    cli.add_argument("--quality",choices=("final","ultra"),default="final")
    cli.add_argument("--families",nargs="+",default=(),help="Render only these families from the selected study")
    cli.add_argument("--output",type=Path,help="Separate render pages and receipts from a prior quality tier")
    args=cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    main(args.root.resolve(),args.detail,args.quality,args.reactions,args.kinetic,args.teal_folds,args.compound_discharge,
         args.families,args.output)
