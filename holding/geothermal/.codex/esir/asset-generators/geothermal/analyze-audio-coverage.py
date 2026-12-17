"""Bind final native sound graphs and minability to the retained listening scope."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
DOSSIER=ROOT/"output/geothermal-completion-r1"
REFS={"entity_name","particle_name","particle","smoke_name","sticker","projectile","stream"}
SHIPPING="__exotic-space-industries-remembrance-graphics-7__/sounds/geothermal/mantle-collapse.ogg"
PRIVATE="__esir-qc-native-tests__/sounds/mantle-collapse.ogg"
ACCEPTED="305ebf74da6055b3ec6252f6215639374cf218e2621d316274b5fd6576fbbb18"


def read(path): return json.loads(path.read_text(encoding="utf-8-sig"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def normalized(value):
    if isinstance(value,dict): return {key:normalized(child) for key,child in value.items()}
    if isinstance(value,list): return [normalized(child) for child in value]
    return SHIPPING if value==PRIVATE else value


def walk(value,path=""):
    if isinstance(value,dict):
        yield path,value
        for key,child in value.items(): yield from walk(child,path+"/"+str(key))
    elif isinstance(value,list):
        for index,child in enumerate(value,1): yield from walk(child,path+"/"+str(index))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    assert not args.output.exists(),"Preserve completed coverage receipts"
    context=read(args.context);evidence=Path(context["evidence"])
    verified=read(evidence/"audio-native-verified.json")
    assert verified["passed"] and verified["input_hash"]==context["input_hash"]
    assert len(verified["results"])==13 and all(row["passed"] for row in verified["results"])
    audit_path=Path(context["write_data"])/"script-output/geothermal-audio-prototypes.json"
    audit=read(audit_path)
    current=read(evidence/"audio-family-coverage.json")
    assert len(current["families"])==36
    old_path=ROOT/".factorio-qc/managed/84d41006f1964b7e81a3a4d07b14763f/audio-family-coverage.json"
    old=read(old_path)
    assert normalized(old["families"])==current["families"],"Previously accepted sound definitions changed"
    assert sha(ROOT/"exotic-space-industries-remembrance-graphics-7/sounds/geothermal/mantle-collapse.ogg")==ACCEPTED
    acceptance=read(DOSSIER/"audio-native-r3/human-acceptance.json")
    assert acceptance["verdict"]=="accepted-for-alpha-placeholder-quality"
    assert acceptance["family_definitions_sha256"]==sha(old_path)
    graph=audit["hit_graph"]
    assert not graph["unresolved"]
    names={row["name"]:key for key,row in graph["nodes"].items()}
    assert len(names)==len(graph["nodes"])
    per_node={}
    for key,row in graph["nodes"].items():
        refs=[];sounds=[]
        for path,value in walk(row["prototype"]):
            assert value.get("type") not in {"script","damage"},"Unresolved runtime effect"
            for field,child in value.items():
                if field in REFS and isinstance(child,str):
                    assert child in names,(key,path,child)
                    refs.append({"path":path+"/"+field,"name":child})
                if "sound" in field:
                    sounds.append({"path":path+"/"+field,"definition":child,
                        "condition":"particle-lands-in-water" if "/ended_in_water_trigger_effect/" in path+"/" else "ordinary"})
        assert sorted(refs,key=lambda r:(r["path"],r["name"]))==sorted(row["references"],key=lambda r:(r["path"],r["name"]))
        per_node[key]={"references":refs,"sounds":sounds}
    roots={}
    for root in graph["roots"]:
        seen=set();queue=[names[root]];sounds=[]
        while queue:
            key=queue.pop()
            if key in seen: continue
            seen.add(key)
            sounds.extend(dict(owner=key,**row) for row in per_node[key]["sounds"])
            queue.extend(names[row["name"]] for row in per_node[key]["references"])
        roots[root]={"reachable_nodes":sorted(seen),"sounds":sounds,
            "classification":"no-sound-in-complete-native-graph" if not sounds else
                "water-landing-only" if all(row["condition"]=="particle-lands-in-water" for row in sounds) else "audible-review-required"}
    organs=[row for row in audit["scenes"] if row["name"].startswith("ei-mantle-bloom-") and row["kind"]!="unit"]
    assert len(organs)==7 and all(row["minable"] is False for row in organs)
    interaction=verified["results"][-1]
    assert interaction["scene"]=="ei-geothermal-sterile-barrier"
    metrics=interaction["scene_metrics"]
    assert metrics["repair_events"]>0 and metrics["mined_events"]==1 and metrics["water_hits"]==1
    report={"status":"native-coverage-resolved-listening-pending","run_id":context["run_id"],
        "input_hash":context["input_hash"],"engine":"2.1.24",
        "inputs":{str(path.relative_to(ROOT)):sha(path) for path in
            (args.context.resolve(),audit_path,evidence/"audio-native-verified.json",old_path,DOSSIER/"audio-native-r3/human-acceptance.json")},
        "previous_family_definitions_verified":36,"normalization":"Only accepted Collapse R2 private filename to byte-identical shipping filename",
        "hit_effects":roots,"graph_nodes":len(names),"nonminable_organs":[row["name"] for row in organs],
        "excluded_inherited_mining_groups":2,"native_interaction_metrics":metrics,
        "remaining_listening":["Sterile Barrier repair and mining","Water landing sounds for any audible hit-effect families above"],
        "retained_qualification":"Other inherited sounds accepted for alpha, generally placeholder quality; rumble and combined-ambient mixing deferred."}
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":report["status"],"nodes":len(names),"roots":{k:v["classification"] for k,v in roots.items()},"nonminable_organs":7}))


if __name__=="__main__": main()
