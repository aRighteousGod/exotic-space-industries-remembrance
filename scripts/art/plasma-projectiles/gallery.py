"""Write the portable four-candidate comparison beside the staged atlases."""
import json
import os
from pathlib import Path

from PIL import Image, ImageDraw

from stage import KINDS, font


def animated_comparison(root):
    atlases=[]
    for key in KINDS:
        with Image.open(root/key/(key+".png")) as image:
            atlases.append(image.convert("RGBA"))
    layout=Image.new("RGB",(520,440),(27,24,31))
    draw=ImageDraw.Draw(layout)
    for j,title in enumerate(KINDS.values()):
        x,y=j%2*260,j//2*220
        draw.text((x+130,y+192),title,font=font(17),fill=(246,230,216),anchor="mt")
    animation=[]
    for i in range(96):
        image=layout.copy()
        x,y=i%12*128,i//12*128
        for j,atlas in enumerate(atlases):
            cell=atlas.crop((x,y,x+128,y+128)).resize((190,190),Image.Resampling.LANCZOS)
            image.paste(cell,(j%2*260+35,j//2*220+2),cell)
        animation.append(image)
    durations=[round((i+1)*1000/60)-round(i*1000/60) for i in range(96)]
    animation[0].save(root/"comparison.webp",save_all=True,append_images=animation[1:],
                      duration=durations,loop=0,quality=91,method=4)


def gallery(root):
    cards = []
    receipts = []
    for key,title in KINDS.items():
        qa = json.loads((root/key/"qa.json").read_text())
        render = json.loads((root/key/"render.json").read_text())
        source_dir = Path(render["native"])
        relative_source = Path(os.path.relpath(source_dir,root)).as_posix()
        assert qa["distinct"]==96
        video=json.loads((root/key/"preview-verification.json").read_text())
        project=json.loads((source_dir/"presentation-reopen.json").read_text())
        assert video["atlas_sha256"]==qa["atlas_sha256"] and len(video["three_core_checks"])==18
        assert project["verified_frames"]==96 and project["clean_reopen"]
        receipts.append({"design":title,"atlas":f"{key}/{key}.png","sha256":qa["atlas_sha256"],
                         "native_scene":f"{relative_source}/native.blend",
                         "animated_scene":f"{relative_source}/presentation.blend",
                         "qa":f"{key}/qa.json","preview_verification":f"{key}/preview-verification.json"})
        for asset in ("loop.mp4","volley.mp4",key+".png","animation.lua"):
            if not (root/key/asset).is_file():
                raise FileNotFoundError(root/key/asset)
        cards.append(f'''<section><h2>{title}</h2><video data-folder="{key}" controls muted
            playsinline loop preload="auto" src="{key}/loop.mp4"></video>
            <p><a href="{key}/{key}.png">Sprite sheet</a>
            <a href="{key}/animation.lua">Factorio animation</a>
            <a href="{relative_source}/presentation.blend">Animated Blender scene</a>
            <a href="{relative_source}/native.blend">NeXus source</a></p></section>''')
    html = '''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ESIR · Plasma projectiles</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1380px;padding:34px clamp(16px,4vw,64px);
color:#f8eae3;background:#17151a;font:16px/1.4 "Segoe UI",sans-serif}
h1{font-size:clamp(26px,3.5vw,46px);font-weight:650;letter-spacing:-.04em;margin:0 0 16px}
nav{display:flex;flex-wrap:wrap;gap:.45rem;margin:0 0 24px}
button{font:inherit;padding:.45rem .85rem;border:1px solid #766675;border-radius:4px;
background:transparent;color:#f8eae3;cursor:pointer}
button[aria-pressed="true"]{background:#f3ceb1;color:#241923;border-color:#f3ceb1}
main{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:22px}
section{min-width:0;border-top:1px solid #665663}
h2{margin:12px 0;font-size:21px;font-weight:600}
video{display:block;width:100%;background:#17151a;aspect-ratio:1.95;object-fit:contain}
p{margin:8px 0}a{display:inline-block;color:#e8c7de;margin:0 15px 6px 0}
@media(max-width:780px){main{grid-template-columns:1fr}}
</style><h1>Plasma turret projectile studies</h1>
<nav aria-label="Playback"><button data-view="loop" aria-pressed="true">Flight loops</button>
<button data-view="volley" aria-pressed="false">Three-shot volleys</button>
<button id="sync">Play together from start</button></nav><main>''' + "".join(cards) + '''</main>
<script>
const videos=[...document.querySelectorAll('video')];
for(const button of document.querySelectorAll('[data-view]')){
  button.onclick=()=>{
    for(const choice of document.querySelectorAll('[data-view]')){
      choice.setAttribute('aria-pressed',String(choice===button));
    }
    for(const v of videos){v.pause();v.src=v.dataset.folder+'/'+button.dataset.view+'.mp4';v.load();}
  };
}
document.querySelector('#sync').onclick=async()=>{
  for(const v of videos){v.currentTime=0;}
  await Promise.allSettled(videos.map(v=>v.play()));
};
</script></html>'''
    (Path(root)/"index.html").write_text(html,encoding="utf-8")
    (Path(root)/"dossier.json").write_text(json.dumps({"frames_per_variant":96,"total_frames":384,
                         "quality":"Regular Final","frame_rate":60,"variants":receipts},indent=2))
    animated_comparison(root)
