"""Prepare film-only, 64 px/tile HELIOS media from the registered final masters."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image

from night_range import HITS, SCARS, REPO
from spectral_motion import TITLES
from hit_glow import read_rows, digest
from trail_pack import sheets

HOME = Path("D:/ESIR/renders/helios-youtube-hq64-r1")
ART = HOME/"masters"
CELL = 1760


def link(source, target):
    if not target.exists():
        os.link(source, target)
    if not source.samefile(target):
        raise ValueError(f"Source mismatch for {target}")


def tween(a, b, part):
    # Weight by coverage before interpolating so transparent colour cannot bleed into the glow.
    return Image.blend(a, b, part).convert("RGBA")


def scar_page(job):
    family, role, page = job
    out = ART/family/f"{family}-scar-{role}-{page+1:02}.png"
    if out.is_file():
        return
    folder = SCARS.parent/"render"/family
    first = page*2
    with Image.new("RGBA", (CELL*4, CELL*2)) as atlas:
        for row in range(2):
            with Image.open(folder/f"{role}-{first+row:03}.png") as a, Image.open(
                    folder/f"{role}-{first+row+1:03}.png") as b:
                assert a.size == b.size == (CELL, CELL)
                atlas.paste(a, (0,row*CELL))
                premul_a, premul_b = a.convert("RGBa"), b.convert("RGBa")
                for column in (1,2,3):
                    atlas.paste(tween(premul_a,premul_b,column/4), (column*CELL,row*CELL))
        tmp = out.with_suffix(".pending")
        atlas.save(tmp, "PNG", compress_level=1)
        tmp.replace(out)


def prepare(family):
    dest = ART/family
    dest.mkdir(parents=True, exist_ok=True)
    q = json.loads((SCARS/family/"qa.json").read_bytes())
    assert q["world_px_per_tile"] == 64 and q["bounds"] == [0,0,CELL,CELL]
    assert q["frames"] == 120 and q["cold_at_tick"] == 480
    link(SCARS/family/q["cold_file"],dest/q["cold_file"])
    e = json.loads((HITS/family/"emission.json").read_bytes())
    assert len(e["explosion"]) == 24 and all(r["cell"] == CELL for r in e["explosion"])
    for row in [e["flight"],*e["explosion"]]:
        for field in ("source","file"):
            src = HITS/family/row[field]
            with Image.open(src) as im:
                assert list(im.size) == row["dimensions"]
            link(src,dest/src.name)
    h = json.loads((HITS/family/"hit.json").read_bytes())
    assert (h["source_px_per_tile"],h["frames"],h["ticks_per_frame"]) == (64,48,2)
    for layer in h["layers"].values():
        name = layer["file"]
        with Image.open(HITS/family/name) as src, Image.new("RGBA",(8*160,12*160)) as atlas:
            assert src.size == (8*160,6*160)
            cells = [src.crop((i%8*160,i//8*160,(i%8+1)*160,(i//8+1)*160)) for i in range(48)]
            for i,a in enumerate(cells):
                b = cells[i+1] if i<47 else Image.new("RGBA",(160,160))
                for j,pose in enumerate((a,tween(a.convert("RGBa"),b.convert("RGBa"),.5))):
                    n = i*2+j
                    atlas.paste(pose,(n%8*160,n//8*160))
            atlas.save(dest/name,compress_level=3)
    raw = REPO/"output/plasma-projectiles/trail-build-r1/render"/family/"atlas.png"
    if not (dest/f"{family}-accent-glow.png").is_file():
        pixels = np.concatenate([a for _,a in read_rows(raw,6*320,768)])
        for name,payload in sheets(pixels,family,full_filament=True).items():
            (dest/Path(name).name).write_bytes(payload)
    jobs = [(family,role,i) for i in range(60) for role in ("glass","glow")]
    with ThreadPoolExecutor(3) as pool:
        for i,_ in enumerate(pool.map(scar_page,jobs),1):
            if i%20==0:
                print(f"{family} scar pages {i}/120",flush=True)
    meta = dict(family=family,px_per_tile=64,flight_frames=e["flight"]["frames"],explosion_frames=192,
                hit_frames=96,scar_frames=480,trail_frames=24,lighting="separate colour and light maps",
                temporal="Native 60 Hz flight, trail and blast. Coverage-weighted inbetweens from 48 hit poses and 121 scar poses including cold.",
                source_sha256={p.name:digest(p) for p in (raw,SCARS/family/"qa.json",HITS/family/"emission.json",HITS/family/"hit.json")})
    (dest/"film-masters.json").write_text(json.dumps(meta,indent=2))
    print("Ready:",family,flush=True)


if __name__ == "__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("families",nargs="*")
    args=ap.parse_args()
    for family in args.families or TITLES:
        if family not in TITLES:raise ValueError(family)
        prepare(family)
