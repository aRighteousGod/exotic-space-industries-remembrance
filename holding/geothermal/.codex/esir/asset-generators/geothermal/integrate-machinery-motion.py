"""Promote explicitly reviewed, packed motion parts and their native catalogue."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from machinery_export import digest, merge_catalogue, require, validate_role

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
GRAPHICS=ROOT/"exotic-space-industries-remembrance-graphics-7/graphics/entities/geothermal"
CATALOGUE=ROOT/"exotic-space-industries-remembrance/prototypes/geothermal-motion-assets.lua"
def command(args):subprocess.run([sys.executable,"-B",*map(str,args)],check=True,capture_output=True,text=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--execute",action="store_true")
    parser.add_argument("--declaration",type=Path,required=True)
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args();staging=args.output_dir.resolve()
    require(staging.is_relative_to((ROOT/"output").resolve()) and staging!=(ROOT/"output").resolve(),
            "Use a fresh revision under repository output/")
    require(not staging.exists(),"Retain existing staging; choose a fresh revision")
    declaration=json.loads(args.declaration.read_text(encoding="utf-8-sig"))
    names=[asset["name"] for asset in declaration["machines"]]
    require(names and len(set(names))==len(names),"Empty or duplicate candidate selection")
    original=CATALOGUE.read_bytes().decode("utf8");catalogue_hash=digest(CATALOGUE)
    receipt={"files":[],"assets":[],"executed":False,"native_acceptance":False,
        "appearance_acceptance":False,"declaration_sha256":digest(args.declaration),
        "prior_catalogue_sha256":catalogue_hash,
        "registration_boundary":"Source and recorded projection/quality/lighting match. Complete camera transforms are not recorded; native composition still requires review."}
    rows={};exports=[]
    for asset in declaration["machines"]:
        require(re.fullmatch(r"[a-z][a-z0-9-]*",asset["name"])
                and asset["mode"] in {"native","native-full","worker","ambient","generator"}
                and asset["kind"] in {"assembling-machine","generator","heat-pipe","wall"},"Invalid candidate identity")
        parts=[];registration=None
        for role in (("full",) if asset["mode"]=="native-full" else ("base","motion")):
            source=(ROOT/asset[role]).resolve()
            crop,current,witness=validate_role(asset,role)
            require(registration is None or registration==current,"Base/motion source, projection, lighting or quality differs")
            registration=current
            exports.append((asset,role,crop,source))
            for index,direction in enumerate(("north","east","south","west")):
                for render_pass,suffix in (("Object",""),("Shadow","_shadow"),("Light A","_light_additive")):
                    if render_pass not in crop["passes"]:continue
                    entry=crop["passes"][render_pass][index];path=(ROOT/entry["path"]).resolve()
                    target=GRAPHICS/asset["name"]/f"geothermal-{asset['name']}-{role}-{direction}{suffix}.png"
                    receipt["files"].append({"source":str(path),"target":str(target.relative_to(ROOT)),"sha256":entry["sha256"]})
            parts.append(role+'={width=%d,height=%d,scale=%.17g,shift={%.17g,%.17g},glow=%s}'%
                (crop["frame_width"],crop["frame_height"],crop["scale"],*crop["shift"],str("Light A" in crop["passes"]).lower()))
            receipt["assets"].append({"name":asset["name"],"role":role,**witness})
        rows[asset["name"]]='    {name="'+asset["name"]+'",kind="'+asset["kind"]+'",mode="'+asset["mode"]+'",'+','.join(parts)+'},'
    merged=merge_catalogue(original,rows)
    staging.mkdir(parents=True,exist_ok=False)
    for asset,role,crop,source in exports:
        for index,direction in enumerate(("north","east","south","west")):
            command([ROOT/".codex/skills/esir-factorio-asset-export/scripts/export_factorio_asset.py","render-bundle",
                "--asset-name",f"geothermal-{asset['name']}-{role}-{direction}","--bundle",source/f"direction-{index}/.Sheets",
                "--output-dir",staging/asset["name"]/role/direction,"--target-prototype-name","ei-geothermal-"+asset["name"],
                "--frame-width",crop["frame_width"],"--frame-height",crop["frame_height"],"--frame-count",crop["animation_frames"],
                "--direction-count","1","--line-length",crop["columns"],"--scale",crop["scale"],
                f"--shift={crop['shift'][0]},{crop['shift'][1]}"])
    staged=staging/CATALOGUE.name;staged.write_bytes(merged.encode("utf8"))
    receipt["files"].append({"source":str(staged),"target":str(CATALOGUE.relative_to(ROOT)),"sha256":digest(staged)})
    require(digest(CATALOGUE)==catalogue_hash,"Installed catalogue changed during staging")
    require(digest(args.declaration)==receipt["declaration_sha256"],"Candidate declaration changed during staging")
    require(all(digest(path)==expected for asset in receipt["assets"] for path,expected in asset["bindings"].items()),
            "Candidate input changed during staging")
    require(all(digest(entry["source"])==entry["sha256"] for entry in receipt["files"]),"Staged source changed")
    if args.execute:
        for entry in receipt["files"]:
            target=ROOT/entry["target"];target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(entry["source"],target);assert digest(target)==entry["sha256"]
        receipt["executed"]=True
    (staging/"integration-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")
    print(json.dumps({"machines":len(rows),"files":len(receipt["files"]),"executed":args.execute}))

if __name__=="__main__":main()
