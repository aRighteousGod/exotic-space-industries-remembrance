"""Promote the exact user-accepted Collapse R2; default is a non-mutating plan."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
DOSSIER=ROOT/"output/geothermal-completion-r1"
ACCEPTED="305ebf74da6055b3ec6252f6215639374cf218e2621d316274b5fd6576fbbb18"
ORIGINAL="bfbc7642398e4a799bb67c17cbdb79b89483e62a0c2b81003aa5c25cfe479e47"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute",action="store_true")
    args=parser.parse_args()
    source=DOSSIER/"audio-revision-r2/mantle-collapse.ogg"
    target=ROOT/"exotic-space-industries-remembrance-graphics-7/sounds/geothermal/mantle-collapse.ogg"
    folder=DOSSIER/"audio-shipping-r1"
    folder.mkdir(exist_ok=True)
    approval=DOSSIER/"audio-native-r2/human-acceptance.json"
    accepted=read(approval)
    assert accepted["verdict"]=="accepted-in-game" and accepted["clips"]["mantle-collapse-r2"]==ACCEPTED
    for attempt in ("audio-native-r2","audio-native-r3"):
        closed=read(DOSSIER/attempt/"close-result.json")
        assert closed["exit_code"]==0,attempt+" is not closed"
    assert sha(source)==ACCEPTED and source.read_bytes().startswith(b"OggS")
    assert sha(target)==ORIGINAL,"Shipping clip changed; do not overwrite a different revision"
    analysis=read(DOSSIER/"audio-revision-r2/review/sound-analysis.json")
    numerical=next(row for row in analysis["sounds"] if row["name"]=="mantle-collapse")
    assert numerical["sha256"]==ACCEPTED and numerical["passed"]
    retained={name:sha(target.with_name(name+".ogg")) for name in ("geological-rumble","mantle-pulse")}
    plan={"source":str(source.relative_to(ROOT)),"target":str(target.relative_to(ROOT)),
        "source_sha256":ACCEPTED,"target_before_sha256":ORIGINAL,"acceptance":str(approval.relative_to(ROOT)),
        "acceptance_sha256":sha(approval),"retained_sounds":retained,"decoded_measurements":numerical,
        "scope":"Replace one canonical Ogg with accepted R2. Preserve authored volume/category, pulse and deferred rumble; no version change."}
    plan_path=folder/"promotion-plan.json"
    if plan_path.exists(): assert read(plan_path)==plan,"Promotion plan inputs changed"
    else: plan_path.write_text(json.dumps(plan,indent=2)+"\n",encoding="utf-8")
    if not args.execute:
        print(json.dumps({"planned_files":1,"source_sha256":ACCEPTED,"executed":False}));return
    receipt=folder/"promotion-executed.json"
    assert not receipt.exists(),"Preserve the completed promotion receipt"
    original=folder/"original-mantle-collapse.ogg"
    with original.open("xb") as stream: stream.write(target.read_bytes())
    assert sha(original)==ORIGINAL
    target.write_bytes(source.read_bytes())
    assert sha(target)==ACCEPTED
    assert retained=={name:sha(target.with_name(name+".ogg")) for name in retained}
    assert read(ROOT/"exotic-space-industries-remembrance/info.json")["version"]=="1.4.04"
    receipt.write_text(json.dumps({"verdict":"promoted-byte-exact","plan":str(plan_path.relative_to(ROOT)),
        "plan_sha256":sha(plan_path),"target":plan["target"],"target_sha256":sha(target),
        "original_retained":str(original.relative_to(ROOT)),"original_sha256":sha(original),
        "retained_sounds":retained,"native_shipping_checks":"pending"},indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"promoted_files":1,"sha256":sha(target),"native_shipping_checks":"pending"}))


if __name__=="__main__": main()
