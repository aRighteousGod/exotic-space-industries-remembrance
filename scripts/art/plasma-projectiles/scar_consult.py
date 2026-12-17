"""Run and retain the six two-turn, technique-only Quill studies."""
import argparse
import json
import os
from pathlib import Path
import shutil

from batch import HERE, blender_job

QUESTIONS = {
    "captive-sun": ("How can a falling droplet flatten on contact, drag a tail and leave a pooled glass bead?",
                    "How can the final rolling bead carry a light through rest without making the whole tail slide?"),
    "eclipse-engine": ("How can a grazing spray lay an open crescent of buckling glass on a plane?",
                       "How can the leading lip curl and remain luminous while the crescent opening stays empty?"),
    "shear-star": ("How can tangential contacts leave hooked skid ridges with a visible leading chip?",
                   "How can the final chip retain directional momentum and light until its skid ends?"),
    "fractured-helios": ("How can separate debris fans seed branching cracks and slightly lifted plates?",
                         "How can the last fork settle with a luminous root while the earlier chips are still?"),
    "cobalt-undertow": ("How can a shallow spreading sheet deposit a broken rim and then draw inward into a little pool?",
                        "How can an asymmetric rim retain its shape while the last pooling material carries the glow?"),
    "viridian-thorn": ("How can a branching melt flow feed widening fans with thin tips that set first?",
                       "How can one root visibly feed its last branch and cool smoothly as it settles?"),
}

if __name__ == "__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path)
    args=ap.parse_args()
    args.root.mkdir(parents=True,exist_ok=True)
    blender="C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"
    cli=shutil.which("codex.exe")
    assert cli
    for family,(prompt,challenge) in QUESTIONS.items():
        base=args.root/family
        receipt=base.with_suffix(".status.json")
        if receipt.exists() and json.loads(receipt.read_text()).get("turn")==2:
            continue
        prompt+=" Give the general particle technique as a small nxQuestion graph with a short rationale."
        challenge+=" Revise the graph; expose heat as a particle color for a separate emissive material."
        blender_job([blender,"--disable-autoexec","--threads","2","--python",str(HERE/"consult.py"),"--",
                     str(base.resolve()),cli,prompt,challenge],base.with_suffix(".log"),dict(os.environ))
        status=json.loads(receipt.read_text())
        print(family,status,flush=True)
        if status.get("turn")!=2 or not (base/"turn-2-response.json").is_file():
            raise RuntimeError(str(status))
