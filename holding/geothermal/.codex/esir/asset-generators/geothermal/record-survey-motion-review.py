"""Bind the completed r1 survey review to exact raw inputs and scoped exceptions.

This records an already performed main/independent review; it does not infer
acceptance for new revisions. Changed manifest hashes require a fresh review.
"""
import hashlib
import json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[4]
SOURCE=ROOT/".factorio-qc/managed/44b5e9abb5d943028b6b861b65579f85/machinery-motion-r1/survey-station"
REVIEW=ROOT/"output/meshy/geothermal/survey-station/motion-r1-review"
REVIEW.mkdir(parents=True,exist_ok=True)
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
expected={"base":"f68d45a0eb8121b26f88d7f5cd787bf719b723528e94ce38bc1ea95d368362f5",
    "motion":"ae29a672c66d404d6fcc3253ac887349162fe7c7463bc7940516c2b1cb9d62cd"}
for role,count,passes in (("base",4,("Object","Shadow")),("motion",128,("Object","Shadow","Light A"))):
    manifest=SOURCE/role/"factorio-preset-render-manifest.json"
    assert digest(manifest)==expected[role],"Unreviewed revision"
    visibility={"render_manifest_sha256":expected[role],"passes":{}}
    for render_pass in passes:
        visibility["passes"][render_pass]={}
        for index in range(1,count+1):
            direction=(index-1)//32 if role=="motion" else index-1
            shadow_hidden=role=="motion" and render_pass=="Shadow" and direction in (1,2)
            lamp_hidden=role=="motion" and render_pass=="Light A" and direction in (2,3)
            entry={"state":"visible","reason":"Main and independent complete inventory/pose review"}
            if shadow_hidden or lamp_hidden:
                reason=("Moving drum/probe ground shadows remain inside the fixed platform/body coverage throughout the stroke"
                    if shadow_hidden else "Fixed cabinet occludes the status lamp; retained black additive alpha is not visible emission")
                view=SOURCE/"base/Object"/f"{direction+1:04d}.png"
                support=SOURCE/"motion/Object"/f"{index:04d}.png"
                proof={"render_manifest_sha256":expected[role],"pass":render_pass,"frame":index,
                    "component":"recording drum and ground probe" if shadow_hidden else "geo_glow_status",
                    "verdict":"pass","reviewer":"main and /root/gui_handoff_review","reason":reason,
                    "visibility_view":{"path":str(view),"sha256":digest(view)},
                    "support_views":[{"path":str(support),"sha256":digest(support)}],
                    "scope":"Only this direction and exact reviewed revision; native appearance remains pending"}
                path=REVIEW/(render_pass.replace(" ","-")+f"-{index:04d}.json")
                path.write_text(json.dumps(proof,indent=2)+"\n")
                entry={"state":"occluded","reason":reason,"evidence":{"path":str(path),"sha256":digest(path)}}
            visibility["passes"][render_pass][f"{index:04d}"]=entry
    (REVIEW/(role+"-visibility.json")).write_text(json.dumps(visibility,indent=2)+"\n")
card={"asset":"survey-station","revision":"machinery-motion-r1","reviewed_manifest_sha256":expected,
    "model":"pass for retained machinery and role-preserving derivative; pipe refinement deferred",
    "sprite_composition":"pass","animation":"pass, four directions and all32poses",
    "native_connectivity":"unchanged source; fresh integrated check pending","native_appearance":"pending",
    "exceptions":"East/south ground shadows and south/west lamp emission only; individually bound records",
    "before":"output/meshy/geothermal/survey-station/native-overlay-r4/layout/Object/0001.png"}
(REVIEW/"review-card.json").write_text(json.dumps(card,indent=2)+"\n")
print(json.dumps({"review":str(REVIEW),"revision_locked":True}))
