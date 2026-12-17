"""Close the 36-family audio matrix only after native coverage and human review."""
import argparse
import collections
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
DOSSIER=ROOT/"output/geothermal-completion-r1"


def read(path): return json.loads(path.read_text(encoding="utf-8-sig"))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review",type=Path,required=True,help="Final native interaction human-acceptance.json")
    args=parser.parse_args()
    review=read(args.review);folder=args.review.parent
    coverage=read(folder/"coverage-resolution.json")
    assert review["verdict"]=="accepted-for-alpha"
    assert review["run_id"]==coverage["run_id"] and review["input_hash"]==coverage["input_hash"]
    assert review["coverage_sha256"]==sha(folder/"coverage-resolution.json")
    assert set(review["accepted_scope"])=={"barrier-repair","barrier-mining","wall-water-hit","rock-water-hit"}
    for path,digest in coverage["inputs"].items():
        assert sha(ROOT/path)==digest,path
    # The context is updated by managed closeout; run this binding audit before
    # closing the private client run, then retain the exact verified inputs.
    first=read(DOSSIER/"audio-native-r2/human-acceptance.json")
    second=read(DOSSIER/"audio-native-r3/human-acceptance.json")
    assert first["verdict"]=="accepted-in-game" and second["verdict"]=="accepted-for-alpha-placeholder-quality"
    native=read(DOSSIER/"audio-shipping-r1/qc-targeted-audit.json")
    assert native["verdict"]=="pass" and not native["omitted_requirements"]
    matrix=read(DOSSIER/"audio-native-r2/family-listening-map.json")
    roots={4:"spark-explosion",17:"wall-damaged-explosion",23:"rock-damaged-explosion",30:"enemy-damaged-explosion"}
    families=[]
    for original in matrix["families"]:
        row={key:original[key] for key in ("index","field","bodies","representative","definition_sha256")}
        state=original["state"]
        if state=="listening-required":
            row["status"]="accepted-in-game" if row["index"]==22 else "accepted-for-alpha-placeholder-quality"
        elif state=="review-with-layered-death": row["status"]="accepted-for-alpha-with-native-death-mix"
        elif state=="native-interaction-review-gap": row["status"]="accepted-for-alpha-native-player-interaction"
        elif state=="source-nonminable-needs-final-attestation":
            assert set(row["bodies"])<=set(coverage["nonminable_organs"])
            row["status"]="not-applicable-final-prototype-nonminable"
        elif state=="indirect-effect-unresolved":
            result=coverage["hit_effects"][roots[row["index"]]]["classification"]
            assert result in {"no-sound-in-complete-native-graph","water-landing-only"}
            row["status"]="no-sound-in-complete-native-graph" if result.startswith("no-sound") else "accepted-for-alpha-water-landing"
        elif state in {"no-native-entity-gui","metadata"}: row["status"]=state
        else: raise AssertionError("Unclassified family: "+state)
        families.append(row)
    assert len(families)==36 and len({row["index"] for row in families})==36
    target=ROOT/"exotic-space-industries-remembrance-graphics-7/sounds/geothermal/mantle-collapse.ogg"
    assert sha(target)==first["clips"]["mantle-collapse-r2"]
    inputs=[args.review,folder/"coverage-resolution.json",DOSSIER/"audio-native-r2/human-acceptance.json",
        DOSSIER/"audio-native-r3/human-acceptance.json",DOSSIER/"audio-shipping-r1/promotion-executed.json",
        DOSSIER/"audio-shipping-r1/qc-targeted-audit.json",target]
    report={"status":"accepted-for-alpha-with-deferred-rumble","families":families,
        "counts":dict(collections.Counter(row["status"] for row in families)),
        "inputs":{str(path.resolve().relative_to(ROOT)):sha(path) for path in inputs},
        "custom_sounds":{"mantle-pulse":"accepted-in-game-byte-unchanged","mantle-collapse-r2":"accepted-in-game-shipping-byte-exact",
            "geological-rumble":"user-deferred-unaccepted-no-new-reminder"},
        "qualification":"Inherited machine and creature sounds remain placeholder quality, accepted for alpha only. Combined rumble/pulse mixing is deferred with rumble.",
        "evidence_boundary":"Native definitions, real actions, explicit human listening and one-file shipping gates. No broad factory or physical GUI input certification."}
    output=DOSSIER/"audio-closeout.json"
    assert not output.exists(),"Preserve completed closeout"
    output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"status":report["status"],"families":36,"counts":report["counts"]}))


if __name__=="__main__": main()
