"""Compare matched native smoke captures and retain a six-family midnight flight plate."""
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw

from hit_glow import digest
from night_range import RANGE_HOME as ROOT
from trail_pack import FILE as PACK_FILE, OUTPUT as TRAIL_OUTPUT
from spectral_motion import TITLES
from stage import font


def main():
    files=ROOT/"trail-player/script-output"
    shots=files/"range-review/trails"
    ready=json.loads((files/"night-range-open.json").read_text())
    assert ready["asset_pack"]=="0.1.1" and ready["fire_all_ready"] and ready["shots"]==[1]*6
    manifest=json.loads((TRAIL_OUTPUT/"pack.json").read_text())
    assert digest(ROOT/"trail-mods"/PACK_FILE)==manifest["sha256"]
    grid=Image.new("RGB",(3*300,2*637),(18,18,23))
    draw=ImageDraw.Draw(grid)
    coverage={}
    for i,(key,title) in enumerate(TITLES.items()):
        def rgb(phase):
            with Image.open(shots/f"{key}-{phase}.png") as im:
                return im.convert("RGB")
        control=np.asarray(rgb("color-only"),dtype=np.int16)
        lit=np.asarray(rgb("with-glow"),dtype=np.int16)
        delta=np.max(lit-control,axis=2)
        assert delta.max()>8 and np.count_nonzero(delta>3)>20,(key,delta.max(),np.count_nonzero(delta>3))
        coverage[key]={"glow_max_gain":int(delta.max()),"pixels_brighter_by_over_3":int(np.count_nonzero(delta>3))}
        flight=rgb("flight")
        assert flight.size==(600,600) and rgb("after").size==flight.size
        x,y=i%3*300,i//3*637
        grid.paste(flight.crop((150,0,450,600)),(x,y+37))
        draw.text((x+12,y+6),title,font=font(19),fill=(237,235,242))
    grid.save(TRAIL_OUTPUT/"night-range-trails.png")
    report={"native":"Factorio 2.1.25","sha256":manifest["sha256"],"night":ready["night"],"ready":True,"accent_glow_comparison":coverage}
    (TRAIL_OUTPUT/"native-trails.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report))


if __name__=="__main__":
    main()
