"""Pack the two Cycles passes at original depth and review the staged one-shots."""
import argparse
from contextlib import contextmanager
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image,ImageDraw,ImageEnhance

from blast_publish import terrain
from scar_maps import FAMILIES,FRAMES
from spectral_motion import IMPACTS
from stage import font,png_frames

SIZE=1760
SLOTS=8
FFMPEG=imageio_ffmpeg.get_ffmpeg_exe()
BLAST=Path("D:/ESIR/plasma-turret-27t-64px/final")


def dump(path,data):
    path.write_text(json.dumps(data,indent=2),encoding="utf8")


def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def sprite_bounds(folder):
    occupied=np.zeros((SIZE,SIZE),dtype=bool)
    for kind in ("glass","glow"):
        with Image.open(folder/f"{kind}-000.png") as first:
            assert first.size==(SIZE,SIZE)
        cmd=[FFMPEG,"-nostdin","-loglevel","error","-threads","3","-start_number","0",
             "-i",str(folder/(kind+"-%03d.png")),"-frames:v",str(FRAMES),
             "-vf","extractplanes=a","-pix_fmt","gray16be","-f","rawvideo","-threads","2","pipe:1"]
        with subprocess.Popen(cmd,stdout=subprocess.PIPE) as decoder:
            for frame in range(FRAMES):
                raw=decoder.stdout.read(SIZE*SIZE*2)
                if len(raw)!=SIZE*SIZE*2:
                    raise RuntimeError(f"Missing {kind} alpha at pose {frame} in {folder}")
                occupied|=np.frombuffer(raw,np.uint16).reshape(SIZE,SIZE)!=0
            assert not decoder.stdout.read(1) and decoder.wait()==0
    ys,xs=np.nonzero(occupied)
    a=np.maximum(0,(np.array((xs.min(),ys.min()))-12)//2*2)
    b=np.minimum(SIZE,(np.array((xs.max(),ys.max()))+14)//2*2)
    return tuple(int(x) for x in np.r_[a,b])


def pack(root,family):
    source=root/"render"/family
    dest=root/"final"/family
    dest.mkdir(parents=True,exist_ok=True)
    bounds=sprite_bounds(source)
    left,top,right,bottom=bounds
    w,h=right-left,bottom-top
    pages={};alpha={}
    for kind in ("glass","glow"):
        files=[];strength=[]
        cmd=[FFMPEG,"-nostdin","-loglevel","error","-threads","3","-start_number","0",
             "-i",str(source/(kind+"-%03d.png")),"-frames:v",str(FRAMES-1),"-f","rawvideo",
             "-pix_fmt","rgba64be","-threads","2","pipe:1"]
        with subprocess.Popen(cmd,stdout=subprocess.PIPE) as decoder:
            for page in range((FRAMES-1)//SLOTS):
                atlas=np.zeros((2*h,4*w,8),np.uint8)
                hashes=[]
                for slot in range(SLOTS):
                    raw=decoder.stdout.read(SIZE*SIZE*8)
                    pixels=np.frombuffer(raw,np.uint8).reshape(SIZE,SIZE,8)
                    for other in (pixels[:top],pixels[bottom:],pixels[top:bottom,:left],pixels[top:bottom,right:]):
                        assert not other[:,:,6:].any(),(family,kind,page,slot,"clipped")
                    cell=pixels[top:bottom,left:right]
                    strength.append(int(cell[:,:,6].max()))
                    hashes.append(hashlib.sha256(cell[:,:,::2].tobytes()).hexdigest())
                    y,x=divmod(slot,4)
                    atlas[y*h:(y+1)*h,x*w:(x+1)*w]=cell
                name=f"{family}-scar-{kind}-{page+1:02}.png"
                path=dest/name
                png_frames.write_frame(path,atlas,16,[(b"sRGB",bytes([0]))])
                del atlas
                with Image.open(path) as reread:
                    for slot,digest in enumerate(hashes):
                        y,x=divmod(slot,4)
                        cell=reread.crop((x*w,y*h,(x+1)*w,(y+1)*h))
                        assert hashlib.sha256(cell.tobytes()).hexdigest()==digest
                files.append(name)
            assert not decoder.stdout.read(1) and decoder.wait()==0
        pages[kind]=files;alpha[kind]=strength
    cold=dest/(family+"-cold.png")
    shutil.copyfile(source/"glass-120.png",cold)
    with Image.open(source/"glow-120.png") as im:
        assert im.getchannel("A").getextrema()==(0,0)
    assert alpha["glow"][-1]>0 and alpha["glass"][-1]>0
    with Image.open(cold) as im:
        assert im.getchannel("A").getextrema()[1]>128
    manifest={"family":family,"impact":IMPACTS[family],"bounds":bounds,"world_px_per_tile":64,
              "crop_shift_tiles":[(left+right-SIZE)/128,(top+bottom-SIZE)/128],
              "frame_size":[w,h],"frames":FRAMES-1,"animation_speed":.25,"source_ticks_per_pose":4,
              "cold_at_tick":480,"cold_file":cold.name,"cold_sha256":checksum(cold),
              "pages":pages,"peak_display_alpha_per_pose":alpha}
    dump(dest/"layers.json",manifest)
    return manifest


def settings(dest,q):
    family=q["family"]
    shift=q["crop_shift_tiles"]
    w,h=q["frame_size"]
    def layer(kind,glow):
        names=",\n                ".join('graphics .. "'+p+'"' for p in q["pages"][kind])
        return f'''{{
            width={w}, height={h}, scale=0.5, shift={{{shift[0]}, {shift[1]}}},
            line_length=4, lines_per_file=2, frame_count=120, animation_speed=0.25,
            run_mode="forward", repeat_count=1, draw_as_glow={glow},
            filenames={{
                {names}
            }}
        }}'''
    source=f'''-- Staged data-stage factory. Pass the containing graphics directory, including its trailing slash.
-- Extend the three returned prototypes and append on_impact to the paired explosion's effects.
return function(graphics)
    local name="ei-plasma-{family}-scar"
    local cold=table.deepcopy(data.raw.corpse["huge-scorchmark-tintable"])
    cold.name=name.."-cold"
    cold.use_tile_color_for_ground_patch_tint=false
    cold.ground_patch={{{{filename=graphics.."{q["cold_file"]}", width=1760,height=1760,scale=0.5,frame_count=1}}}}
    cold.ground_patch_higher=nil
    cold.ground_patch_decay=nil
    local handoff={{
        -- The trigger delivers on the following update. Delay 479 makes
        -- the first cold tick 480, directly after the last hot tick 479.
        type="delayed-active-trigger",name=name.."-handoff",delay=479,
        action={{type="direct",action_delivery={{type="instant",source_effects={{
            {{type="create-entity",entity_name=cold.name,check_buildability=true}}
        }}}}}}
    }}
    local hot={{
        type="explosion",name=name,flags={{"not-on-map"}},hidden=true,render_layer="ground-patch-higher2",
        -- The settled ground patch has zero elevation. Explosion prototypes default to one tile.
        height=0,
        scale=1,scale_initial=1,scale_end=1,scale_animation_speed=false,
        animations={{{{layers={{
        {layer("glass","false")},
        {layer("glow","true")}
        }}}}}},
        created_effect={{type="direct",action_delivery={{type="delayed",delayed_trigger=handoff.name}}}}
    }}
    return {{prototypes={{cold,handoff,hot}},on_impact={{type="create-entity",entity_name=name,check_buildability=true}}}}
end
'''
    (dest/"scar.lua").write_text(source,encoding="utf8")


@contextmanager
def video_output(path,size):
    temp=path.with_suffix(".writing.mp4")
    cmd=[FFMPEG,"-nostdin","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
         "-video_size",f"{size[0]}x{size[1]}","-framerate","60","-i","pipe:0","-an","-c:v","libx264",
         "-threads","4","-preset","fast","-crf","15","-pix_fmt","yuv420p","-movflags","+faststart",str(temp)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        try:
            yield lambda im:proc.stdin.write(im.convert("RGB").tobytes())
        finally:
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("Could not encode "+str(path))
    frames,duration=imageio_ffmpeg.count_frames_and_secs(str(temp))
    assert frames==540 and abs(duration-9)<.02,(frames,duration)
    temp.replace(path)


class Atlas:
    def __init__(self,folder,names,box,scale=.5):
        self.folder=folder;self.names=names;self.w,self.h=box
        self.output_size=(round(self.w*scale),round(self.h*scale))
        self.page=-1;self.image=None

    def get(self,index):
        page,slot=divmod(index,SLOTS)
        if page!=self.page:
            if self.image: self.image.close()
            self.image=Image.open(self.folder/self.names[page])
            self.page=page
        y,x=divmod(slot,4)
        return self.image.crop((x*self.w,y*self.h,(x+1)*self.w,(y+1)*self.h)).resize(
            self.output_size,Image.Resampling.LANCZOS)

    def close(self):
        if self.image:self.image.close()


def movies(root,q):
    family=q["family"];dest=root/"final"/family
    body=Atlas(dest,q["pages"]["glass"],q["frame_size"])
    glow=Atlas(dest,q["pages"]["glow"],q["frame_size"])
    original=BLAST/family
    blastqa=json.loads((original/"qa.json").read_text())
    blast=Atlas(original,[s["filename"] for s in blastqa["sheets"]],(SIZE,SIZE))
    day=terrain()
    night=ImageEnhance.Brightness(day).enhance(.24)
    left,top,right,bottom=q["bounds"]
    anchor=(40+left//2,40+top//2)
    cold=Image.open(dest/q["cold_file"]).resize((880,880),Image.Resampling.LANCZOS)
    solo=dest/(family+"-scar.mp4")
    checks=dest/(family+"-lighting-and-volley.mp4")
    labels=("Daylight","Night","Glass without emission","Two hits, four seconds apart")
    canvas=Image.new("RGB",(720,784),(18,22,24))
    draw=ImageDraw.Draw(canvas)
    for i,text in enumerate(labels):
        draw.text((i%2*360+9,i//2*392+4),text,font=font(17),fill="white")
    # The delayed shot reads a small rolling cache of the same decoded frames.
    # Its transparent contents preserve the first scar and its actual position.
    second={}
    with video_output(solo,(960,960)) as solo_frame,video_output(checks,canvas.size) as review_frame:
        for tick in range(540):
            if tick<480 and tick%4==0:
                b=body.get(tick//4);g=glow.get(tick//4)
                pos=anchor
                bnight=ImageEnhance.Brightness(b).enhance(.40)
            if tick==480:
                b=cold;g=None;pos=(40,40);bnight=ImageEnhance.Brightness(b).enhance(.40)
            day_view=day.copy();day_view.alpha_composite(b,pos)
            bare=day_view.copy()
            night_view=night.copy();night_view.alpha_composite(bnight,pos)
            if g is not None:
                day_view.alpha_composite(g,pos);night_view.alpha_composite(g,pos)
            fx=blast.get(tick) if tick<192 else None
            if fx:
                day_view.alpha_composite(fx,(40,40));night_view.alpha_composite(fx,(40,40))
            solo_frame(day_view)
            chips=[im.convert("RGB").resize((360,360),Image.Resampling.LANCZOS) for im in (day_view,night_view,bare)]
            dual=chips[0].convert("RGBA")
            # The second shot is offset by three tiles so both scar boundaries can be inspected.
            if tick<300:
                layer=Image.new("RGBA",(360,360))
                def stamp(img,coord):
                    if img is not None:
                        layer.alpha_composite(img.resize((round(img.width*.375),round(img.height*.375)),
                            Image.Resampling.LANCZOS),(round(coord[0]*.375),round(coord[1]*.375)))
                stamp(b,pos);stamp(g,pos);stamp(fx,(40,40))
                second[tick]=layer
            if tick>=240:
                dual.alpha_composite(second.pop(tick-240),(36,0))
            chips.append(dual)
            for i,im in enumerate(chips):
                canvas.paste(im,(i%2*360,i//2*392+32))
            review_frame(canvas)
            if tick in (255,465,495):
                day_view.convert("RGB").save(dest/f"day-{tick}.jpg",quality=94)
                if tick==465: night_view.convert("RGB").save(dest/"night-late.jpg",quality=94)
    for reader in (body,glow,blast): reader.close()
    return {"filename":solo.name,"checks":checks.name,"fps":60,"frames":540,
            "sha256":checksum(solo),"checks_sha256":checksum(checks)}


def review_poses(root,family):
    """Put actual master poses on the same ground used in the films."""
    folder=root/"render"/family
    day=terrain()
    board=Image.new("RGB",(1440,510),(18,22,24))
    draw=ImageDraw.Draw(board)
    for column,(pose,label) in enumerate(((65,"4.33 s"),(115,"7.67 s"),(120,"8.00 s"))):
        view=day.copy()
        for layer in ("glass","glow"):
            with Image.open(folder/f"{layer}-{pose:03}.png") as image:
                view.alpha_composite(image.resize((880,880),Image.Resampling.LANCZOS),(40,40))
        board.paste(view.convert("RGB").resize((480,480),Image.Resampling.LANCZOS),(column*480,30))
        draw.text((column*480+7,4),f"{IMPACTS[family]}   {label}",font=font(18),fill="white")
    board.save(folder/"settling-poses.jpg",quality=95)


def gallery(root):
    out=root/"final"
    inputs=json.loads((root/"inputs.json").read_text()) if (root/"inputs.json").exists() else {}
    native=Path(inputs.get("native",root/"native"))
    quill=Path(inputs.get("quill",root/"quill"))
    results=[json.loads((out/f/"qa.json").read_text()) for f in FAMILIES]
    cmd=[FFMPEG,"-nostdin","-loglevel","error","-y"]
    filters=[]
    for i,q in enumerate(results):
        cmd+=["-threads","2","-i",str(out/q["family"]/q["preview"]["filename"])]
        filters.append(f"[{i}:v]scale=320:320:flags=lanczos,pad=320:354:0:34:color=0x121618,"
            f"drawtext=fontfile='C\\:/Windows/Fonts/segoeui.ttf':text='{q['impact']}':fontsize=18:"
            f"fontcolor=white:x=(w-tw)/2:y=5[v{i}]")
    filters.append("".join(f"[v{i}]" for i in range(6))+
        "xstack=inputs=6:layout=0_0|320_0|640_0|0_354|320_354|640_354[v]")
    video=out/"six-settling-scars.mp4"
    cmd+=["-filter_complex_threads","3","-filter_complex",";".join(filters),"-map","[v]","-an",
          "-c:v","libx264","-threads","4","-crf","15","-pix_fmt","yuv420p","-movflags","+faststart",str(video)]
    receipt=out/"dossier.json"
    previous=json.loads(receipt.read_text()) if receipt.is_file() else {}
    def source_movies(rows):
        return [(row["family"],row["preview"]["sha256"]) for row in rows]
    if not video.is_file() or source_movies(previous.get("families",[]))!=source_movies(results):
        subprocess.run(cmd,check=True)
    assert imageio_ffmpeg.count_frames_and_secs(str(video))==(540,9.0)
    cards=[]
    for q in results:
        f=q["family"]
        cards.append(f'<article><h2>{q["impact"]}</h2><video controls preload="metadata" poster="{f}/day-255.jpg" '
            f'src="{f}/{q["preview"]["filename"]}"></video><p><a href="{f}/{q["preview"]["checks"]}">Lighting and repeated hits</a>'
            f' · <a href="{f}/{q["cold_file"]}">Cold glass</a>'
            f' · <a href="{f}/{q["pages"]["glass"][7]}">Glass sheet 8</a> · <a href="{f}/{q["pages"]["glow"][7]}">Glow sheet 8</a>'
            f' · <a href="{f}/layers.json">Full sheet layout</a>'
            f' · <a href="{f}/scar.lua">Factorio settings</a></p></article>')
    studies="".join(f' · <a href="../{name}">{label}</a>' for name,label in (
        ("six-glass-keyposes.jpg","Compare settling poses"),("field-review.mp4","Watch the ground deposits and glow maps"))
        if (root/name).is_file())
    if (out/"webp/index.html").is_file():
        studies+=' · <a href="webp/index.html">Download the six complete turret shots as WebP</a>'
    if (root/"registration/captive-sun-landing-overlay.jpg").is_file():
        studies+=' · <a href="../registration/captive-sun-landing-overlay.jpg">Coronal Rain landing comparison</a>'
    if (root/"registration/captive-sun-terrain-comparison.jpg").is_file():
        studies+=' · <a href="../registration/captive-sun-terrain-comparison.jpg">Coronal Rain on terrain</a>'
    (out/"index.html").write_text('''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Plasma impact scars</title>
<style>body{background:#121618;color:#ebe9e0;margin:3vw auto;padding:0 3vw;max-width:1400px;
font:16px/1.5 "Segoe UI",sans-serif}main{display:grid;gap:2em;grid-template-columns:repeat(auto-fit,minmax(min(355px,100%),1fr))}
a{color:#aee1ed}video{width:100%}h2{margin-bottom:.4em}</style>
<h1>Plasma impact scars</h1><p><a href="six-settling-scars.mp4">Watch all six impacts together</a>'''+studies+'''</p>
<p>Each impact leaves 120 poses of cooling glass. At eight seconds the glow goes dark and the cold ground patch takes over.
The glass and glow each occupy fifteen sheets, with four columns and two rows per sheet, at 64 source pixels per tile.</p>
<main>'''+''.join(cards)+'</main></html>',encoding="utf8")
    consultations={}
    for family in FAMILIES:
        folder=quill/family
        turns=[json.loads((folder/f"turn-{i}-response.json").read_text()) for i in (1,2)]
        consultations[family]={"turns":len(turns),"graph_per_turn":[bool(t.get("graph")) for t in turns],
                              "path":str(folder)}
    dossier={"families":results,"comparison":video.name,"quality":"Regular Final","quill":consultations,
             "native":json.loads((native/"complete.json").read_text())}
    dossier["registration"]={f:json.loads((root/"registration"/(f+"-overlap.json")).read_text())
                             for f in FAMILIES if (root/"registration"/(f+"-overlap.json")).is_file()}
    if (out/"webp/index.json").is_file():
        dossier["webp"]=json.loads((out/"webp/index.json").read_text())
    engine=root/"engine-final/write/script-output/scar-handoff.json"
    if engine.is_file():
        dossier["factorio_2_1_25_handoff"]=json.loads(engine.read_text())
    dump(out/"dossier.json",dossier)


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("root",type=Path)
    ap.add_argument("--family",action="append",choices=FAMILIES);ap.add_argument("--gallery-only",action="store_true")
    args=ap.parse_args();root=args.root.resolve()
    if not args.gallery_only:
        for f in args.family or FAMILIES:
            dest=root/"final"/f
            if (dest/"qa.json").exists(): continue
            q=pack(root,f);settings(dest,q)
            q["preview"]=movies(root,q);dump(dest/"qa.json",q)
            print(f,"export verified",flush=True)
    if all((root/"final"/f/"qa.json").is_file() for f in FAMILIES): gallery(root)
