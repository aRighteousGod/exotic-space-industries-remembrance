"""Finish one staged density selection after its serialized GPU renders complete."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

from pack_final import REPO, SPEC, pack
from native_clips import walkout_qualifies


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def record(path, obj):
    partial=path.with_suffix(".partial")
    partial.write_text(json.dumps(obj,indent=2)+"\n",encoding="utf-8")
    partial.replace(path)


def await_sources(root, choices, wait):
    sources=[root/"final"/f"{d}x"/name/"render-manifest.json" for d,name in zip(choices,SPEC["variants"])]
    progress=root/"finishing-progress.json"
    while True:
        states=[]
        for name,path in zip(SPEC["variants"],sources):
            try:
                info=load(path)
            except (FileNotFoundError,PermissionError,json.JSONDecodeError):
                info={}
            states.append({"name":name,"state":info.get("state","waiting"),"frames":len(info.get("frames",{}))})
        record(progress,dict(stage="ultra-renders",variants=states,updated=time.time()))
        if all(s["state"]=="complete" and s["frames"]==288 for s in states):
            return sources
        if any(s["state"]=="failed" for s in states) or not wait:
            raise RuntimeError("Selected renders need attention: "+str(states))
        time.sleep(45)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--root",type=Path,default=REPO/"output/arrival-effects/spectral-v2")
    ap.add_argument("--selection",required=True,nargs=3,type=int,choices=(1,4,8,16))
    ap.add_argument("--wait",action="store_true")
    ap.add_argument("--packed",type=Path,help="Selected pack destination for this qualification.")
    ap.add_argument("--scratch",type=Path,help="Registered temporary directory used when packing.")
    args=ap.parse_args()
    root=args.root.resolve()
    paths=await_sources(root,args.selection,args.wait)
    reviewed=load(root/"review/decision.json")["reviews"]
    if [reviewed[k]["selected_density"] for k in SPEC["variants"]]!=args.selection:
        raise ValueError("Final density selection and the review record differ")
    stage=root/"finishing-progress.json"
    output=args.packed.resolve() if args.packed else root/"packed-detail"
    record(stage,dict(stage="packing",updated=time.time()))
    if not output.exists():
        from host_resources import cpu_policy
        cpu_policy()
        pack(root,output,args.selection,args.scratch or root/"detail-packing-scratch")
    manifest=output/"manifest.json"
    data=load(manifest)
    for var,source in zip(data["variants"],paths):
        if var["ultra_manifest_sha256"]!=sha(source):
            raise ValueError("Existing pack was created from different renders: "+var["name"])
    if not load(output/"roundtrip-verification.json")["passed"]:
        raise ValueError("Incomplete verified pack")
    record(stage,dict(stage="native-capture",updated=time.time(),packed_manifest=sha(manifest)))
    # A prior failed native attempt remains available for diagnosis.
    completed=None
    attempts=sorted(p for p in root.glob("native-final-r[0-9][0-9]") if p.is_dir())
    for attempt in attempts:
        summary=attempt/"result.json"
        if summary.is_file():
            r=load(summary)
            if (r.get("status")=="ok" and r.get("staged_manifest_sha256")==sha(manifest)
                    and walkout_qualifies(r.get("native_clips",{}).get("walking_witness",[]))):
                completed=attempt
                break
    if completed is None:
        next_attempt=max((int(p.name.rsplit("r",1)[1]) for p in attempts),default=0)+1
        completed=root/f"native-final-r{next_attempt:02d}"
        command=[sys.executable,"-B",str(REPO/".codex/esir/asset-generators/arrival-effects/native_review.py"),
                 "--packed",str(output),"--output",str(completed)]
        with (root/(completed.name+".log")).open("w",encoding="utf-8") as stream:
            subprocess.run(command,check=True,cwd=REPO,stdout=stream,stderr=subprocess.STDOUT)
    record(stage,dict(stage="native-capture-complete",updated=time.time(),packed_manifest=sha(manifest),
                      native_report=str((completed/"result.json").relative_to(root))))


if __name__=="__main__":
    main()
