"""Replay alpha atlas/icon packing and narrowly promote the declared sprite set.

User-authorized placeholder art; never a strict visual-acceptance receipt.
The default stages only. --execute copies PNGs and the generated Lua catalogue.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
STAGING=ROOT/"output/meshy/geothermal/alpha-integration"
GRAPHICS=ROOT/"exotic-space-industries-remembrance-graphics-7/graphics"
CATALOGUE=ROOT/"exotic-space-industries-remembrance/prototypes/geothermal-alpha-assets.lua"
MOTION_CATALOGUE=ROOT/"exotic-space-industries-remembrance/prototypes/geothermal-motion-assets.lua"

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def command(args):
    result=subprocess.run([sys.executable,"-B",*map(str,args)],capture_output=True,text=True)
    if result.returncode: raise RuntimeError(result.stdout+result.stderr)

def installed_motion_names(path):
    """Read only the maintained generated grammar; unknown rows must fail closed."""
    number=r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?'
    part=(r'(?:base|motion|full)=\{width=\d+,height=\d+,scale='+number
        +r',shift=\{'+number+','+number+r'\},glow=(?:true|false)\}')
    row_pattern=r'\{name="([a-z0-9-]+)",kind="[^"]+",mode="[^"]+",'+part+'(?:,'+part+r')*\},'
    names=set();opened=False;closed=False
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line=line.strip()
        if not line or line.startswith("--"):continue
        if not opened:
            assert line=="return {", "Unsupported generated motion catalogue wrapper"
            opened=True;continue
        assert not closed, "Unexpected content after generated motion catalogue"
        if line=="}":closed=True;continue
        match=re.fullmatch(row_pattern,line)
        assert match, "Unsupported generated motion catalogue row"
        assert match[1] not in names, "Duplicate installed motion family"
        names.add(match[1])
    assert opened and closed, "Incomplete generated motion catalogue"
    return names

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute",action="store_true")
    args=parser.parse_args()
    declaration=json.loads((HERE/"alpha-assets.json").read_text())
    STAGING.mkdir(parents=True,exist_ok=True)
    rows=list(declaration["machines"])
    rows += [("sterile-barrier","wall",variant+"/review") for variant in declaration["wall"]]
    # Read the installed generated catalogue, not an unpromoted motion declaration.
    # Alpha replay still owns matching icons and catalogue metadata, but cannot
    # reintroduce static body files already superseded by shipping motion.
    motion_names=installed_motion_names(MOTION_CATALOGUE)
    receipt={"alpha_placeholder":True,"visual_acceptance":False,"assets":[],"files":[],
        "retained_motion_bodies":sorted(motion_names),"motion_catalogue_sha256":digest(MOTION_CATALOGUE)}
    machines=[];wall=[];rigs=[]
    for name,kind,revision in rows:
        source=ROOT/"output/meshy/geothermal"/name/revision
        variant=revision.split("/")[0] if kind=="wall" else None
        output=STAGING/name/(variant or "body")
        command([HERE/"pack-render.py","--source",source,"--output",output,"--columns","1","--alpha"])
        crop=json.loads((output/"crop-manifest.json").read_text())
        assert crop["animation_frames"]==1 and crop["directions"]==(1 if kind=="wall" else 4)
        stem="geothermal-"+name+("-"+variant if variant else "")
        suffixes={"Object":"","Shadow":"_shadow","Light A":"_light_additive"}
        for role,entry in crop["passes"].items():
            if role not in suffixes: continue # Unclassified ownership masks remain staged.
            if kind!="wall" and name in motion_names: continue
            target=GRAPHICS/"entities/geothermal"/name/(stem+suffixes[role]+".png")
            receipt["files"].append({"source":entry["path"],"target":str(target.relative_to(ROOT)),"sha256":entry["sha256"]})
        values=(crop["frame_width"],crop["frame_height"],crop["scale"],*crop["shift"])
        fields='width=%d,height=%d,scale=%.17g,shift={%.17g,%.17g}' % values
        fields+=',glow='+str("Light A" in crop["passes"]).lower()
        if kind=="wall": wall.append('    ["%s"]={stem="%s",%s},' % (variant.replace("-","_"),stem,fields))
        else: machines.append('    {name="%s",kind="%s",stem="%s",%s},' % (name,kind,stem,fields))
        if kind!="wall" or variant=="single":
            icon=output/("geothermal-"+name+".png")
            command([ROOT/".codex/skills/esir-item-icon-prep/scripts/build_factorio_item_icon.py",
                "--source",source/"Object/0001.png","--output",icon])
            receipt["files"].append({"source":str(icon),"target":str((GRAPHICS/"items"/icon.name).relative_to(ROOT)),"sha256":digest(icon)})
        receipt["assets"].append({"name":name,"kind":kind,"revision":revision,"crop":str(output/"crop-manifest.json"),"sha256":digest(output/"crop-manifest.json")})
        print(name,variant or revision,flush=True)
    for asset in declaration.get("animations",[]):
        name=asset["name"];fields=[]
        for role in ("body","motion"):
            source=ROOT/"output/meshy/geothermal"/name/asset[role]
            crop=json.loads((source/"crop-manifest.json").read_text())
            assert crop["directions"]==4 and crop["split_directions"]
            assert crop["animation_frames"]==(1 if role=="body" else 32)
            values=(crop["frame_width"],crop["frame_height"],crop["scale"],*crop["shift"])
            fields.append(role+'={width=%d,height=%d,scale=%.17g,shift={%.17g,%.17g}}' % values)
            for pass_name,suffix in (("Object",""),("Shadow" if role=="body" else "Light A","_shadow" if role=="body" else "_light_additive")):
                entries=crop["passes"][pass_name];assert len(entries)==4
                for direction,entry in zip(("north","east","south","west"),entries):
                    source_file=Path(entry["path"]);assert digest(source_file)==entry["sha256"]
                    target=GRAPHICS/"entities/geothermal"/name/("geothermal-"+name+"-"+("base" if role=="body" else "motion")+"-"+direction+suffix+".png")
                    receipt["files"].append({"source":str(source_file),"target":str(target.relative_to(ROOT)),"sha256":entry["sha256"]})
            receipt["assets"].append({"name":name,"kind":"animated-rig-"+role,"crop":str(source/"crop-manifest.json"),"sha256":digest(source/"crop-manifest.json")})
        rigs.append('    {name="'+name+'",'+','.join(fields)+'},')
        icon=STAGING/name/("geothermal-"+name+".png")
        command([ROOT/".codex/skills/esir-item-icon-prep/scripts/build_factorio_item_icon.py","--source",
            ROOT/"output/meshy/geothermal"/name/asset["icon_source"],"--output",icon])
        receipt["files"].append({"source":str(icon),"target":str((GRAPHICS/"items"/icon.name).relative_to(ROOT)),"sha256":digest(icon)})
    lua='''--==============================================================================
-- ESIR FILE MAP
-- owns: generated alpha geothermal atlas dimensions and source roles
-- loaded_by: prototypes/geothermal-graphics.lua
-- cadence: data-final-fixes
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: integrate-alpha.py with alpha-assets.json
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
-- Generated alpha placeholders. Strict geometry/pipe/animation approval is deferred.
return {machines={
'''+"\n".join(machines)+'\n},wall={\n'+"\n".join(wall)+'\n},rigs={\n'+"\n".join(rigs)+'\n}}\n'
    staged=STAGING/CATALOGUE.name;staged.write_text(lua,encoding="utf-8")
    receipt["files"].append({"source":str(staged),"target":str(CATALOGUE.relative_to(ROOT)),"sha256":digest(staged)})
    receipt["executed"]=args.execute
    if args.execute:
        for entry in receipt["files"]:
            target=ROOT/entry["target"];target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(entry["source"],target)
            assert digest(target)==entry["sha256"]
    (STAGING/"integration-receipt.json").write_text(json.dumps(receipt,indent=2),encoding="utf-8")
    print(json.dumps({"assets":len(rows),"files":len(receipt["files"]),"executed":args.execute}))

if __name__=="__main__": main()
