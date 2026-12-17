"""Compare the old and registered scar footprints against the packed explosion."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scar_publish import Atlas,BLAST,SIZE,dump
from blast_publish import terrain
from spectral_motion import IMPACTS
from stage import font,write_video


def compare(root,previous,family):
    blast=BLAST/family
    qa=json.loads((blast/"qa.json").read_text())
    atlas=Atlas(blast,[r["filename"] for r in qa["sheets"]],(SIZE,SIZE))
    size=384
    ticks=(128,144,156,168)
    board=Image.new("RGB",(size*4,(size+32)*2),(18,22,24))
    draw=ImageDraw.Draw(board)
    numbers=[]
    for row,source in enumerate((previous,root)):
        masks=source/"maps"/family
        with Image.open(masks/"glass-120.png") as im:
            alpha=np.asarray(im.getchannel("A").resize((size,size),Image.Resampling.LANCZOS),dtype=float)/255
        values=[]
        for col,tick in enumerate(ticks):
            effect=atlas.get(tick).resize((size,size),Image.Resampling.LANCZOS)
            pix=np.asarray(effect,dtype=float)/255
            # For red Rain, isolate the hot falling leaders from the yellow
            # outer spray. Other families use alpha-weighted luminous pixels.
            if family=="captive-sun":
                w=np.maximum(0,pix[:,:,0]-1.35*pix[:,:,1])*pix[:,:,3]
            else:
                w=pix[:,:,:3].max(2)*pix[:,:,3]**2
            values.append(float((w*(alpha>=.28)).sum()/max(w.sum(),1e-6)))
            stage=Image.new("RGBA",(size,size),(36,36,35,255))
            cold=Image.new("RGBA",(size,size),(92,196,219,255))
            cold.putalpha(Image.fromarray(np.uint8(205*alpha)))
            stage.alpha_composite(cold);stage.alpha_composite(effect)
            pos=(col*size,row*(size+32))
            draw.text((pos[0]+8,pos[1]+4),f"{'Earlier' if row==0 else 'Registered'} glass   ·   {tick/60:.2f} s",
                      font=font(17),fill="white")
            board.paste(stage,(pos[0],pos[1]+32))
        numbers.append(values)
    atlas.close()
    target=root/"registration"
    board.save(target/(family+"-landing-overlay.jpg"),quality=95)
    result={"family":family,"ticks":ticks,"glass_display_alpha_threshold":.28,
            "previous_overlap":numbers[0],"registered_overlap":numbers[1]}
    dump(target/(family+"-overlap.json"),result)
    print(result,flush=True)


def touchdown(root,family):
    """Play the corrected original explosion and actual glass through landing."""
    blast=BLAST/family
    qa=json.loads((blast/"qa.json").read_text())
    atlas=Atlas(blast,[r["filename"] for r in qa["sheets"]],(SIZE,SIZE))
    source=root/"render"/family
    plate=terrain()
    def sequence():
        try:
            for tick in range(192):
                if tick%4==0:
                    deposit=plate.copy()
                    for layer in ("glass","glow"):
                        with Image.open(source/f"{layer}-{tick//4:03}.png") as master:
                            deposit.alpha_composite(master.resize((880,880),Image.Resampling.LANCZOS),(40,40))
                view=deposit.copy()
                view.alpha_composite(atlas.get(tick),(40,40))
                yield view
        finally:
            atlas.close()
    out=root/"registration"/(family+"-touchdown.mp4")
    write_video(out,sequence())
    return out


def terrain_comparison(root,previous,family):
    original=BLAST/family
    qa=json.loads((original/"qa.json").read_text())
    atlas=Atlas(original,[r["filename"] for r in qa["sheets"]],(SIZE,SIZE))
    plate=terrain()
    board=Image.new("RGB",(1440,1020),(18,22,24))
    draw=ImageDraw.Draw(board)
    for row,source in enumerate((previous,root)):
        for col,tick in enumerate((144,156,260)):
            canvas=plate.copy()
            for layer in ("glass","glow"):
                with Image.open(source/"render"/family/f"{layer}-{tick//4:03}.png") as im:
                    canvas.alpha_composite(im.resize((880,880),Image.Resampling.LANCZOS),(40,40))
            if tick<192:canvas.alpha_composite(atlas.get(tick),(40,40))
            board.paste(canvas.convert("RGB").resize((480,480),Image.Resampling.LANCZOS),(col*480,row*510+30))
            draw.text((col*480+7,row*510+4),f"{'Earlier' if row==0 else 'Corrected'}   ·   {tick/60:.2f} s",
                font=font(18),fill="white")
    atlas.close()
    board.save(root/"registration"/(family+"-terrain-comparison.jpg"),quality=95)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("root",type=Path);ap.add_argument("previous",type=Path)
    ap.add_argument("--family",action="append",choices=IMPACTS)
    ap.add_argument("--touchdown",action="store_true")
    ap.add_argument("--terrain-comparison",action="store_true")
    args=ap.parse_args()
    for family in args.family or IMPACTS:
        if args.terrain_comparison:terrain_comparison(args.root,args.previous,family)
        elif args.touchdown:print(touchdown(args.root,family),flush=True)
        else:compare(args.root,args.previous,family)
