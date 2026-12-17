"""Freeze the inputs for one geothermal preparation/render revision."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
GEN=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--preparation",required=True,type=Path)
parser.add_argument("--output",required=True,type=Path)
args=parser.parse_args()
paths=[("preparation",args.preparation.resolve()),
    ("shared-preparation",GEN/"geometry_review.py"),
    ("shared-preparation",GEN/"model_parts.py"),
    ("renderer",GEN/"render-geothermal.py"),
    ("shared-renderer",ROOT/".codex/skills/meshy-blender-spritesheet/scripts/render_factorio_preset.py"),
    ("render-template",ROOT/"factorioRenderingPreset_v4.blend")]
rows=[{"role":role,"path":path.relative_to(ROOT).as_posix(),
    "sha256":hashlib.sha256(path.read_bytes()).hexdigest()} for role,path in paths]
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps({"files":rows},indent=2),encoding="utf-8")
print(json.dumps({"dependencies":len(rows),"manifest":str(args.output),
    "sha256":hashlib.sha256(args.output.read_bytes()).hexdigest()}))
