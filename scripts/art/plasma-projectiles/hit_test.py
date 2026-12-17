"""Exercise the real splash table and staged animation factories in Factorio."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess

from batch import HERE, REPO
from hit_glow import place
from hit_motion import FAMILIES


def area_source():
    src=(REPO/"exotic-space-industries-remembrance/prototypes/quantum-age/plasma-turret.lua").read_text()
    start=src.index('name = "ei-plasma-bullet",\n        type = "projectile"')
    first=src.index("action = {",src.index('type = "damage"',start))+len("action = ")
    assert src[first]=="{"
    depth=0
    for end,char in enumerate(src[first:],first):
        depth+=(char=="{")-(char=="}")
        if depth==0: break
    area=src[first:end+1]
    assert 'type = "area"' in area and "radius = plasma_splash_radius" in area
    radius=re.search(r"local plasma_splash_radius = ([\d.]+)",src)[1]
    return f"local plasma_splash_radius = {radius}\nreturn "+area+"\n"


def fixture(root,layered):
    profile=json.loads((REPO/".codex/esir/factorio-development.json").read_text())
    engine=REPO/profile["engine_path"]
    name="plasma-hit-fixture"
    work=root/("native-layered" if layered else "native-hit")
    mod=work/"mods"/(name+"_0.1.0")
    scenario=mod/"scenarios/impact"
    scenario.mkdir(parents=True,exist_ok=True)
    (scenario/"control.lua").write_text("-- The fixture mod owns the tests.\n")
    (mod/"info.json").write_text(json.dumps(dict(name=name,version="0.1.0",title="Plasma target hit fixture",
        factorio_version="2.1",author="ESIR",dependencies=["base >= 2.1.25"])))
    (work/"mods/mod-list.json").write_text(json.dumps({"mods":[{"name":x,"enabled":True} for x in ("base",name)]}))
    (mod/"area.lua").write_text(area_source())
    shutil.copyfile(HERE/"hit_fixture.lua",mod/"control.lua")
    for filename in ("hit_playback.lua","hit_effects.lua"):
        shutil.copyfile(HERE/filename,mod/filename)
    lines=['local hit = require("hit_effects")','local area = require("area")',
           'local chest = table.deepcopy(data.raw.container["steel-chest"])',
           'chest.name = "hit-test-chest"; chest.max_health = 8000',
           'local character = table.deepcopy(data.raw.character.character)',
           'character.name = "hit-test-character"; character.max_health = 8000',
           'data:extend({chest, character, {type="damage-type", name="ei-plasma"}})']
    for family in FAMILIES:
        folder=root/family
        target=mod/family
        target.mkdir(exist_ok=True)
        for file in folder.glob("*.png"):
            if layered or "-hit-" in file.name:
                place(file,target/file.name)
        lines+=['do',f'local f = "{family}"',f'local base = "__{name}__/" .. f .. "/"',
                'data:extend(hit.animations(f, base))','local splash = table.deepcopy(area)',
                'hit.apply_to_area(splash, f)','hit.apply_to_area(splash, f)',
                'local payload = {type="nested-result", action=splash}',
                'local p = table.deepcopy(data.raw.projectile.grenade)',
                'p.name = "hit-test-" .. f; p.final_action = nil; p.piercing_damage = nil',
                'local results = {payload}']
        if layered:
            shutil.copyfile(folder/"layers.lua",target/"layers.lua")
            lines += [f'local art = require("{family}.layers")(base)',
                      'p.animation=art.flight',
                      'local ex={type="explosion",name="hit-test-burst-"..f,flags={"not-on-map"}}',
                      'for k,v in pairs(art.explosion) do ex[k]=v end',
                      'data:extend({ex})','results[2]={type="create-entity",entity_name=ex.name}']
        lines+=['p.action={type="direct",action_delivery={type="instant",target_effects=results}}',
                'data:extend({p})','end']
    (mod/"data.lua").write_text("\n".join(lines)+"\n")
    write=work/"write"
    write.mkdir(exist_ok=True)
    config=work/"config.ini"
    config.write_text("[path]\nread-data="+(engine.parents[2]/"data").as_posix()+"\nwrite-data="+
                      write.as_posix()+"\n[graphics]\nfull-screen=false\n")
    receipt=write/"script-output/hit-acceptance.json"
    if receipt.exists():receipt.unlink()
    command=[str(engine),"--config",str(config),"--mod-directory",str(work/"mods"),"--disable-audio",
             "--disable-migration-window","--test-scenario",name+"/impact","--test-ticks","125"]
    log=work/"engine.log"
    with log.open("w",encoding="utf8") as stream:
        result=subprocess.run(command,stdout=stream,stderr=subprocess.STDOUT)
    transcript=log.read_text(encoding="utf8",errors="replace")
    if result.returncode or not receipt.is_file() or "Factorio "+profile["engine_version"] not in transcript:
        raise RuntimeError(transcript[-3400:])
    record=json.loads(receipt.read_text())
    assert set(record)==set(FAMILIES)
    print(json.dumps(record,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("--layered",action="store_true")
    args=parser.parse_args()
    fixture(args.root.resolve(),args.layered)
