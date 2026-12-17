"""Keep original staged entry points paired with their glow and publish the gallery."""
import argparse
import html
import json
from pathlib import Path
import shutil
import subprocess

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

from batch import HERE,REPO
from hit_glow import FFMPEG,layers,place,standalone_blast,standalone_single
from hit_motion import FAMILIES
from scar_publish import Atlas
from spectral_motion import IMPACTS, NEW, TITLES
from spectral_preview import frames,path_for_flight
from spectral_stage import write_animation
from stage import font


def canonical(root,original):
    spectral=REPO/"output/plasma-projectiles/spectral"
    for family in FAMILIES:
        folder=root/family
        record=json.loads((folder/"emission.json").read_text())
        first=record["flight"]
        flight=path_for_flight(spectral,family)
        for entry,source in [(first,flight)]+[(item,original/family/item["source"]) for item in record["explosion"]]:
            assert source.is_file() and source.stat().st_size==(folder/entry["source"]).stat().st_size
            destination=source.parent/entry["file"]
            place(folder/entry["file"],destination)
            place((folder/entry["file"]).with_suffix(".json"),destination.with_suffix(".json"))
        standalone_single(flight.with_suffix(".lua") if family in NEW else flight.parent/"animation.lua",first,True)
        standalone_blast(original/family/"explosion.lua",family)
        layers(folder,family,first)
        # Older small-format candidates have their own filenames and Lua consumers.
        write_animation(spectral/"final"/family,family+"-impact",256)
    for file in ("hit_effects.lua","hit_playback.lua"):
        shutil.copyfile(HERE/file,root/file)


def maps_film(folder,family):
    record=json.loads((folder/"emission.json").read_text())
    flight=record["flight"]
    ball=frames(folder/flight["file"],128,flight["frames"],flight["columns"])
    # Check the decoded emissive playback across the loop boundary.
    samples=[]
    for frame in ball:
        a=np.asarray(frame,dtype=np.float32)/255
        samples.append(a[:,:,:3]*a[:,:,3:])
    delta=[float(np.abs(samples[i]-samples[(i+1)%len(samples)]).mean()) for i in range(len(samples))]
    assert 0<delta[-1]<2.2*np.percentile(delta[:-1],95),(family,delta[-1],np.percentile(delta[:-1],95))
    blast=Atlas(folder,[a["file"] for a in record["explosion"]],(1760,1760),.125)
    attached=frames(folder/(family+"-hit-surface-glow.png"),160,48,8)
    free=frames(folder/(family+"-hit-sparks-glow.png"),160,48,8)
    tile=Image.new("RGBA",(368,268),(15,18,21,255))
    draw=ImageDraw.Draw(tile)
    draw.text((10,5),IMPACTS[family],font=font(17),fill="#e7e4d9")
    for pos,label in (((15,31),"Projectile"),((15,151),"Hit"),((143,31),"Explosion")):
        draw.text(pos,label,font=font(12),fill="#99a9b0")
    path=folder/"glow.mp4"
    cmd=[FFMPEG,"-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","368x268","-r","30","-i","pipe:0",
         "-an","-c:v","libx264","-threads","2","-crf","15","-pix_fmt","yuv420p","-movflags","+faststart",str(path)]
    try:
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
            for t in range(108):
                tick=min(t*2,191)
                im=tile.copy()
                im.alpha_composite(ball[tick%len(ball)].resize((92,92),Image.Resampling.LANCZOS),(13,48))
                if t<48:
                    loc=(11,168)
                    for src in (attached,free):
                        im.alpha_composite(src[t].resize((94,94),Image.Resampling.LANCZOS),loc)
                im.alpha_composite(blast.get(tick),(140,46))
                if t==24:im.convert("RGB").save(folder/"glow.jpg",quality=92)
                process.stdin.write(im.convert("RGB").tobytes())
            process.stdin.close()
            assert process.wait()==0
    finally:
        blast.close()
    assert imageio_ffmpeg.count_frames_and_secs(str(path))==(108,3.6)
    return {"family":family,"flight_glow_wrap":delta[-1],"flight_p95":float(np.percentile(delta[:-1],95)),
            "flight_frames":len(ball),"blast_frames":192,"hit_frames_per_layer":48,
            "hit_webp_bytes":(folder/(family+"-target-hits.webp")).stat().st_size}


def gallery(root):
    args=[FFMPEG,"-v","error","-y"]
    for f in FAMILIES:args+=["-i",str(root/f/"glow.mp4")]
    layout="0_0|368_0|736_0|0_268|368_268|736_268"
    path=root/"six-glow-maps.mp4"
    subprocess.run(args+["-filter_complex_threads","1","-filter_complex","xstack=inputs=6:layout="+layout,
                         "-an","-c:v","libx264","-threads","4","-crf","15","-pix_fmt","yuv420p",
                         "-movflags","+faststart",str(path)],check=True)
    assert imageio_ffmpeg.count_frames_and_secs(str(path))==(108,3.6)
    articles=[]
    for f in FAMILIES:
        demo=f+"/"+f+"-target-hits.webp"
        size=(root/demo).stat().st_size/1e6
        articles.append(f'<article><h2>{html.escape(IMPACTS[f])}</h2><p>{html.escape(TITLES[f])}</p>'
            f'<a href="{demo}"><img src="{f}/preview.jpg" alt="{IMPACTS[f]} striking targets on terrain"></a>'
            f'<p><a href="{demo}">Play target hits · {size:.2f} MB</a> · <a href="{f}/glow.mp4">Isolated glow maps</a></p>'
            f'<p><a href="{f}/layers.lua">Projectile and explosion layers</a> · <a href="{f}/">Sprite sheets</a></p></article>')
    (root/"index.html").write_text('''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Plasma target hits</title>
<style>body{margin:3vw auto;max-width:1400px;padding:0 3vw;background:#15191c;color:#e2e5df;font:16px/1.45 system-ui}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(455px,100%),1fr));gap:2em}
img{width:100%;height:auto}a{color:#b6d9e8}h2,p{margin:.35em 0}</style><h1>Plasma target hits</h1>
<p>Each WebP shows the area blast, a moving biter, a stationary structure at night, and the isolated hit glow.
The previews composite the exported sprites over game terrain.</p>
<p><a href="six-glow-maps.mp4">Compare all six sets of glow maps</a> · <a href="hit_effects.lua">Area trigger</a>
 · <a href="hit_playback.lua">Target playback</a></p><main>'''+''.join(articles)+"</main></html>",encoding="utf8")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("--original",type=Path,default=Path("D:/ESIR/plasma-turret-27t-64px/final"))
    parser.add_argument("--mode",choices=("canonical","gallery"),required=True)
    args=parser.parse_args()
    if args.mode=="canonical":canonical(args.root,args.original)
    else:
        summary=[maps_film(args.root/f,f) for f in FAMILIES]
        gallery(args.root)
        (args.root/"review.json").write_text(json.dumps(summary,indent=2))
