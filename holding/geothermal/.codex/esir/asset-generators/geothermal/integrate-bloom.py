"""Pack reviewed raw Bloom frames, verify color fidelity, and promote declared files.

Native acceptance remains separate. Default is staging only; --execute performs
the user's authorized narrow Graphics 7 and generated catalogue integration.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from PIL import Image,ImageChops

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
STAGING=ROOT/"output/meshy/geothermal/bloom-integration"
GRAPHICS=ROOT/"exotic-space-industries-remembrance-graphics-7/graphics"
CATALOGUE=ROOT/"exotic-space-industries-remembrance/prototypes/mantle-bloom-assets.lua"

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def command(arguments):
    result=subprocess.run([sys.executable,"-B",*map(str,arguments)],capture_output=True,text=True)
    if result.returncode: raise RuntimeError(result.stdout+result.stderr)

def pack_unit(name,action,source,receipt):
    output=STAGING/name/action;output.mkdir(parents=True,exist_ok=True)
    manifest=source/"factorio-preset-render-manifest.json"
    render=json.loads(manifest.read_text())
    assert render["animation_frames"]==16 and render["directions"]==16
    passes=["Object","Shadow"]+(["Light A"] if "light-alpha" in render["passes"] else [])
    visibility={"render_manifest_sha256":digest(manifest),"passes":{
        role:{f"{frame:04d}":{"state":"visible","reason":"Reviewed full directional unit cycle"}
            for frame in range(1,257)} for role in passes}}
    visible=output/"visibility.json";visible.write_text(json.dumps(visibility,indent=2))
    command([HERE/"pack-render.py","--source",source,"--output",output,"--columns","16","--visibility",visible])
    crop=json.loads((output/"crop-manifest.json").read_text())
    for role,entry in crop["passes"].items():
        with Image.open(entry["path"]) as sheet:
            for index in range(256):
                with Image.open(source/role/f"{index+1:04d}.png") as raw:original=raw.crop(crop["crop"])
                x=index%16*crop["frame_width"];y=index//16*crop["frame_height"]
                packed=sheet.crop((x,y,x+original.width,y+original.height))
                assert ImageChops.difference(original,packed).getbbox(alpha_only=False) is None
    command([ROOT/".codex/skills/esir-factorio-asset-export/scripts/export_factorio_asset.py","render-bundle",
        "--asset-name","mantle-bloom-"+name+"-"+action,"--bundle",output/".Sheets","--output-dir",output/"export",
        "--target-prototype-name","ei-mantle-bloom-"+name,"--frame-width",crop["frame_width"],
        "--frame-height",crop["frame_height"],"--frame-count","16","--direction-count","16",
        "--line-length","16","--scale",crop["scale"],f"--shift={crop['shift'][0]},{crop['shift'][1]}"])
    for role,suffix in (("Object",""),("Shadow","_shadow"),("Light A","_light_additive")):
        if role not in crop["passes"]:continue
        entry=crop["passes"][role]
        target=GRAPHICS/"entities/mantle-bloom"/name/("mantle-bloom-"+name+"-"+action+suffix+".png")
        receipt["files"].append({"source":entry["path"],"target":str(target.relative_to(ROOT)),"sha256":entry["sha256"]})
    receipt["assets"].append({"name":name,"action":action,"source_manifest_sha256":digest(manifest),
        "crop_sha256":digest(output/"crop-manifest.json"),"raw_pixel_equality":True,
        "review":"Main and independent full-direction review; native pending"})
    return ('{width=%d,height=%d,scale=%.17g,shift={%.17g,%.17g},glow=%s}'%
        (crop["frame_width"],crop["frame_height"],crop["scale"],*crop["shift"],str("Light A" in passes).lower()))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute",action="store_true")
    args=parser.parse_args()
    declaration=json.loads((HERE/"bloom-assets.json").read_text())
    receipt={"assets":[],"files":[],"native_acceptance":False}
    entries=[];units=[]
    for asset in declaration["organs"]:
        name=asset["name"];source=ROOT/asset["render"];output=STAGING/name
        output.mkdir(parents=True,exist_ok=True)
        manifest=source/"factorio-preset-render-manifest.json"
        render=json.loads(manifest.read_text())
        assert render["animation_frames"]==32 and render["directions"]==1
        passes=["Object","Shadow"]+(["Light A"] if "light-alpha" in render["passes"] else [])
        visibility={"render_manifest_sha256":digest(manifest),"passes":{
            role:{f"{frame:04d}":{"state":"visible","reason":"Reviewed complete organ cycle; continuous body, shadow and declared surface seams"}
                for frame in range(1,33)} for role in passes}}
        visible=output/"visibility.json";visible.write_text(json.dumps(visibility,indent=2))
        command([HERE/"pack-render.py","--source",source,"--output",output,"--columns","8","--visibility",visible])
        crop=json.loads((output/"crop-manifest.json").read_text())
        for role,entry in crop["passes"].items():
            with Image.open(entry["path"]) as sheet:
                for index in range(32):
                    with Image.open(source/role/f"{index+1:04d}.png") as raw:
                        original=raw.crop(crop["crop"])
                    x=index%8*crop["frame_width"];y=index//8*crop["frame_height"]
                    packed=sheet.crop((x,y,x+original.width,y+original.height))
                    assert ImageChops.difference(original,packed).getbbox(alpha_only=False) is None, "Packed pixels differ from raw render"
        command([ROOT/".codex/skills/esir-factorio-asset-export/scripts/export_factorio_asset.py","render-bundle",
            "--asset-name","mantle-bloom-"+name,"--bundle",output/".Sheets","--output-dir",output/"export",
            "--target-prototype-name","ei-mantle-bloom-"+name,"--frame-width",crop["frame_width"],
            "--frame-height",crop["frame_height"],"--frame-count","32","--direction-count","1",
            "--line-length","8","--scale",crop["scale"],f"--shift={crop['shift'][0]},{crop['shift'][1]}"])
        for role,suffix in (("Object",""),("Shadow","_shadow"),("Light A","_light_additive")):
            if role not in crop["passes"]: continue
            entry=crop["passes"][role]
            target=GRAPHICS/"entities/mantle-bloom"/name/("mantle-bloom-"+name+suffix+".png")
            receipt["files"].append({"source":entry["path"],"target":str(target.relative_to(ROOT)),"sha256":entry["sha256"]})
        icon=output/("mantle-bloom-"+name+".png")
        command([ROOT/".codex/skills/esir-item-icon-prep/scripts/build_factorio_item_icon.py","--source",source/"Object/0001.png","--output",icon])
        receipt["files"].append({"source":str(icon),"target":str((GRAPHICS/"items"/icon.name).relative_to(ROOT)),"sha256":digest(icon)})
        values=(name,crop["frame_width"],crop["frame_height"],crop["scale"],*crop["shift"],asset["animation_speed"],str("Light A" in passes).lower())
        entries.append('    {name="%s",width=%d,height=%d,scale=%.17g,shift={%.17g,%.17g},speed=%.17g,glow=%s},'%values)
        receipt["assets"].append({"name":name,"revision":asset["revision"],"source_manifest_sha256":digest(manifest),
            "crop_sha256":digest(output/"crop-manifest.json"),"raw_pixel_equality":True,"review":"Main and independent raw-frame review; native pending"})
    for asset in declaration.get("units",[]):
        name=asset["name"]
        fields={action:pack_unit(name,action,ROOT/asset[action],receipt) for action in ("move","attack")}
        units.append('    {name="'+name+'",move='+fields["move"]+',attack='+fields["attack"]+'},')
        icon=STAGING/name/("mantle-bloom-"+name+".png")
        command([ROOT/".codex/skills/esir-item-icon-prep/scripts/build_factorio_item_icon.py",
            "--source",ROOT/asset["move"]/"Object/0129.png","--output",icon])
        receipt["files"].append({"source":str(icon),"target":str((GRAPHICS/"items"/icon.name).relative_to(ROOT)),"sha256":digest(icon)})
    header='''--==============================================================================
-- ESIR FILE MAP
-- owns: generated Mantle Bloom atlas dimensions and presentation roles
-- loaded_by: prototypes/mantle-bloom-graphics.lua
-- cadence: data stage
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: integrate-bloom.py with bloom-assets.json
--==============================================================================
-- blueprint: .codex/esir/blueprints/mantle-bloom.md#contract
return {organs={
'''
    staged=STAGING/CATALOGUE.name;staged.write_text(header+'\n'.join(entries)+'\n},units={\n'+'\n'.join(units)+'\n}}\n',encoding="utf-8")
    receipt["files"].append({"source":str(staged),"target":str(CATALOGUE.relative_to(ROOT)),"sha256":digest(staged)})
    if args.execute:
        for entry in receipt["files"]:
            target=ROOT/entry["target"];target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(entry["source"],target)
            assert digest(target)==entry["sha256"]
    receipt["executed"]=args.execute
    (STAGING/"integration-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps({"assets":len(entries)+len(units),"files":len(receipt["files"]),"executed":args.execute}))

if __name__=="__main__": main()
