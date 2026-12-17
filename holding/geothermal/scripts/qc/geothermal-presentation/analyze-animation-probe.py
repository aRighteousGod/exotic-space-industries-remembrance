"""Compare actual native frames and recorded state, not crafting progress alone."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile
from PIL import Image

ROOT=Path(__file__).resolve().parents[3]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--run-id",required=True)
args=parser.parse_args()
archive=ROOT/".factorio-qc/managed"/args.run_id/"evidence.zip"
with zipfile.ZipFile(archive) as evidence:
    report=json.loads(evidence.read("scratch/client/script-output/geothermal-visual.json"))
assert report["run_id"]==args.run_id and report["engine"]=="2.1.24"
images=ROOT/"output/meshy/geothermal/native-review"/args.run_id
checks=[];groups=[]
for constant in (False,True):
    for phase in ("crafting","no-recipe","disabled"):
        rows=[row for row in report["frames"] if row["constant_speed"]==constant and row["phase"]==phase]
        assert len(rows)==3
        hashes=[]
        for row in rows:
            path=images/Path(row["path"]).name
            with Image.open(path) as bitmap:
                assert bitmap.size==(160,160)
                # Entire interior is the synthetic sprite, not the surrounding
                # pavement. The unchanging control rejects ambient screen drift.
                hashes.append(hashlib.sha256(bitmap.crop((32,32,128,128)).tobytes()).hexdigest())
            checks.append({"name":path.stem+"-state","passed":
                row["disabled_by_script"]==(phase=="disabled") and
                bool(row.get("recipe"))==(phase!="no-recipe") and
                (row["crafting_progress"]>0 if phase=="crafting" else row["crafting_progress"]==0)})
        changes=len(set(hashes))
        checks.append({"name":f"constant-{constant}-{phase}-native-clock","passed":changes==(3 if constant or phase=="crafting" else 1)})
        groups.append({"constant_speed":constant,"phase":phase,"unique_frames":changes,"crop_sha256":hashes})
result={"run_id":args.run_id,"engine":"2.1.24","input_hash":report["input_hash"],
    "evidence_archive_sha256":hashlib.sha256(archive.read_bytes()).hexdigest(),
    "checks":checks,"groups":groups,"passed":all(check["passed"] for check in checks),
    "conclusion":"constant_speed plus always_draw advances in both no-recipe and disabled-by-script states; it is ambient motion, not an operating witness"}
(images/"animation-clock-analysis.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"passed":result["passed"],"checks":len(checks),"groups":groups}))
raise SystemExit(0 if result["passed"] else 1)
