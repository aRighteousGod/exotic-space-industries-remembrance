"""Pack Ultra review candidates and embed all artwork in one file-openable page."""
import argparse
import base64
import hashlib
import io
import json
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image

from pack import read_frame, reduce_cell, sha
from review import BASE, cell, load, paint, scale
from variant_art import EVENT, PERIOD, STATUS, SURFACE, SLOTS, NATIVE_DIR, PAGE_DIR, brush, camera_center, counts

HERE=Path(__file__).resolve().parent
FAMILIES={
    "hexafluoride": {
        "color":"#a2ddc8","summary":"One vent, two ways to show the pressure leaving it.",
        "a":["Released fold","Pale gas wells up between two patches of mineral grit. A curl rolls out of the vent and widens as the darker teal wisps fall behind.",
             "Jump to release on sand. Follow the rolling gas as the shell moves away from it."],
        "b":["Folding vent","Small overlapping wisps turn back into the mineral bed. Each wisp thins as another rises through the opening.",
             "Hold the target still to see the circulation. Switch to three hits to judge how much of the shell the vent covers."],
    },
    "compound": {
        "color":"#b1d8e7","summary":"Steel filings shear along two opposed cuts and flash silver as they turn.",
        "a":["Sheared tip","A sliver of aligned filings tears loose. The leading grains tumble together for a moment, then smaller glints spread around them.",
             "Step through tick 14 and watch the silver grains turn through dark steel as they leave the shell."],
        "b":["Scissoring beds","Two narrow beds of steel filings slide past each other. A traveling glint picks out their changing grain direction.",
             "Watch the gap between the two beds on sand. The individual glints keep moving when the target stops."],
    },
    "neutron": {
        "color":"#a8c8ee","summary":"A pinprick, a straight recoil and two successive points of light.",
        "a":["Anchored recoil","Three sites take turns. Each root stretches into a thin dash, retracts, and blinks two small points outward along its line.",
             "The pinprick, dash and dots should stay aligned through a reversal. On a held target you can see the order in which they light."],
        "b":["Released track","A tight cluster leaves two more flashes on a straight departure line. The recoil sites keep traveling with the shell.",
             "After tick 12, compare the position of the two new dots against the terrain. Their straight spacing distinguishes them from a turning steel chip."],
    },
    "oxyfluoride": {
        "color":"#f4b574","summary":"A white-hot edge traveling along a forked, blackened seam.",
        "a":["Burning fissure","A hot front travels along a broken fork of soot grains. Orange embers lift briefly from the glowing section.",
             "On pale ground, check that you can still trace the black fork from end to end. The white front should occupy only part of it."],
        "b":["Lifted char","A cluster of loose carbon grains peels from the seam. Hot flecks show through as it turns, then the cooler ash spreads.",
             "Jump to tick 20. Follow the dark flecks after the orange glints have passed."],
    },
    "morphium": {
        "color":"#d4a5e5","summary":"Two uneven violet folds stretch around a dark opening.",
        "a":["Rooted membrane","Violet fibres draw two uneven lips around a changing opening. The short bank tightens before the long one, with stray motes at the fringe.",
             "Hold the target and watch the two lips take turns. The asymmetry should read as tension in a membrane."],
        "b":["Torn crescent","The short lip sheds a crescent of violet fibres. It rolls inward while the outside strands pull apart into individual motes.",
             "Pause at the tear. Follow the dark opening inside the curl as it travels away from its roots."],
    },
    "arc": {
        "color":"#b4b5ff","summary":"A single electrical leader hands the charge from contact to contact.",
        "a":["Surface relay","Each arrival becomes the next departure. The previous edge goes dark while the charged point stays on the moving target.",
             "At quarter speed, follow one arriving tip into the next hop. A clear dark beat makes the order of the contacts readable."],
        "b":["Terminal afterimage","The same relay leaves a bent afterimage at the final landing. It briefly holds its world position and erases inward from both ends.",
             "Jump to tick 44, then step forward. The elbow lasts three visible ticks and clears before the next cycle; a still target makes this a subtle difference."],
    },
}

def inline(picture):
    buffer=io.BytesIO()
    picture.save(buffer,format="PNG")
    return "data:image/png;base64,"+base64.b64encode(buffer.getvalue()).decode("ascii")

def biter_sheet():
    sheet=Image.new("RGBA",(16*116,4*94))
    for row,direction in enumerate((0,4,8,12)):
        for name,color in (("run",(1,1,1,1)),("run-mask1",(.60,.58,.51,1)),("run-mask2",(.62,.55,.20,.70))):
            path=BASE/"graphics/entity/biter"/("biter-"+name)
            meta=path.with_suffix(".lua").read_text()
            w,h=[int(re.search(key+r"\s*=\s*(\d+)",meta)[1]) for key in ("width","height")]
            dx,dy=map(float,re.search(r"by_pixel\(\s*([-.\d]+),\s*([-.\d]+)",meta).groups())
            for frame in range(16):
                index=direction*16+frame
                tile=cell(str(path)+f"-{index//64+1}.png",w,h,8,index%64)
                tile=Image.fromarray((np.asarray(tile)*color).astype("uint8"))
                paint(sheet,scale(tile,.25),frame*116+58+dx*.5,row*94+47+dy*.5)
    return sheet

def pack_role(pages,out,key,v,role,count,intermittent=False,tile=256,cell_size=128):
    assert tile in (cell_size,2*cell_size)
    sheet=Image.new("RGBA",(12*cell_size,math.ceil(count/12)*cell_size))
    visible=[]
    unique=set()
    for start in range(0,count,32):
        part=pages/f"{key}-{v}-{role}-{start}.png"
        pixels,depth,_=read_frame(part)
        assert depth==16
        length=min(count-start,32)
        cols=min(8,length)
        raw=pixels.view(">u2").reshape(math.ceil(length/cols)*tile,cols*tile,4)
        for n in range(length):
            x,y=(n%cols)*tile,(n//cols)*tile
            block=raw[y:y+tile,x:x+tile]
            frame=reduce_cell(block) if tile==2*cell_size else Image.fromarray(((block.astype(np.uint32)+128)//257).astype(np.uint8))
            box=frame.getbbox()
            if box:
                margin=min(*box[:2],cell_size-box[2],cell_size-box[3])
                assert margin >= (4 if cell_size==192 else 1),(part,start+n,box)
                visible.append(start+n)
            unique.add(hashlib.sha256(frame.tobytes()).digest())
            tick=start+n
            sheet.paste(frame,((tick%12)*cell_size,(tick//12)*cell_size))
    assert len(unique)>1 and visible,(key,v,role)
    if role=="attached" and not intermittent: assert len(visible)==count
    if role.startswith("free"): assert visible[0]==0 and visible[-1]<count-1
    file=out/f"{key}-{v}-{role}.png"
    sheet.save(file)
    return dict(sheet=file.name,frames=count,visible=len(visible),unique=len(unique),sha256=sha(file),
                median_coverage_game_pixels=median_coverage(sheet,count))

def median_coverage(sheet,count):
    alpha=np.asarray(sheet.getchannel("A"),np.float32)
    size=sheet.width//12
    per_frame=alpha.reshape(sheet.height//size,size,12,size).sum(axis=(1,3)).ravel()[:count]
    return round(float(np.median(per_frame))*(.625**2/255),2)

def alpha_center(sheet,frame):
    with Image.open(sheet) as im:
        x,y=(frame%12)*128,(frame//12)*128
        alpha=np.asarray(im.crop((x,y,x+128,y+128)).getchannel("A"),dtype=float)
    yy,xx=np.indices(alpha.shape)
    assert alpha.sum()>0
    return np.array([(alpha*xx).sum(),(alpha*yy).sum()])/alpha.sum()

def point_track(path,key,expected_hash):
    assert sha(path)==expected_hash
    native=np.load(path)
    record=np.empty(native.shape,dtype=np.uint8)
    xy=native[:,:,:2]/2.65+.5
    opacity=np.concatenate([brush(key,secondary)[5] for secondary in (False,True)])
    alpha=np.clip(native[:,:,2],0,1)*opacity
    visible=xy[alpha>.016]
    assert visible.min()>0 and visible.max()<1,key
    record[:,:,:2]=np.rint(np.clip(xy,0,1)*255)
    record[:,:,2]=np.rint(np.where(alpha>.016,alpha,0)*255)
    assert record.shape==(97,SLOTS,3)
    return base64.b64encode(record.tobytes()).decode("ascii")

def build(root):
    pages=root/"variant-review"/PAGE_DIR
    out=pages.parent/"dense-atlases"
    previous=pages.parent/"atlases"
    baseline=json.loads((previous/"manifest.json").read_text()) if (previous/"manifest.json").exists() else {}
    compare=bool(baseline) and all(baseline["renders"][k]["native_particles_per_variant"]==256 for k in FAMILIES)
    native=root/NATIVE_DIR
    out.mkdir(parents=True,exist_ok=True)
    model={"families":{},"textures":{},"points":{},"particleCount":SLOTS,"surfaceCount":SURFACE,"hasBaseline":compare}
    sheets={}
    receipts={}
    for key,direction in FAMILIES.items():
        receipts[key]=json.loads((pages/(key+".json")).read_text())
        model["points"][key]={v:point_track(native/f"{key}-{v}.npy",
            key,receipts[key]["native_sha256"][v]) for v in ("a","b")}
        assert receipts[key]["samples"]==4096 and receipts[key]["min_samples"]==128
        assert receipts[key]["native_particles_per_variant"]==SLOTS
        item=dict(direction,period=PERIOD[key],duration=STATUS[key],variants={})
        for v in ("a","b"):
            cloud=np.load(native/f"{key}-{v}.npy")
            roles={}
            for role,count in counts(key,v).items():
                if key=="arc" and v=="b" and role=="attached":
                    roles[role]=item["variants"]["a"]["roles"]["attached"]
                    continue
                spec=pack_role(pages,out,key,v,role,count)
                dx,dy=camera_center(key,role)
                spec["draw_offset_game_pixels"]=[dx*80/2.65,-dy*80/2.65]
                secondary=role!="attached"
                start=EVENT[key,v][0] if role=="free" else 0
                indices,_,_,_,_,opacity,_=brush(key,secondary)
                alpha=cloud[start:start+count,indices,2]*opacity
                spec["median_visible_particle_ids"]=int(round(float(np.median((alpha>.016).sum(axis=1)))))
                roles[role]=spec
                sheets[spec["sheet"]]="data:image/png;base64,"+base64.b64encode((out/spec["sheet"]).read_bytes()).decode()
                if compare:
                    old=baseline["families"][key]["variants"][v]["roles"][role]
                    assert old["frames"]==spec["frames"] and sha(previous/old["sheet"])==old["sha256"]
                    with Image.open(previous/old["sheet"]) as prior:
                        spec["baseline_median_coverage_game_pixels"]=median_coverage(prior,count)
                    sheets["baseline-"+spec["sheet"]]="data:image/png;base64,"+base64.b64encode((previous/old["sheet"]).read_bytes()).decode()
            item["variants"][v]=dict(title=direction[v][0],description=direction[v][1],watch=direction[v][2],
                                     event=EVENT.get((key,v)),roles=roles)
            if "launch" in roles:
                last=alpha_center(out/roles["launch"]["sheet"],roles["launch"]["frames"]-1)
                first=alpha_center(out/roles["free"]["sheet"],0)
                offset=np.asarray(roles["free"]["draw_offset_game_pixels"])
                delta=float(np.linalg.norm((first-last)*.625+offset))
                assert delta<3,(key,v,delta)
                item["variants"][v]["handoff_centroid_step_game_pixels"]=round(delta,3)
                handoff=EVENT[key,v][0]
                pre,post=cloud[handoff-1,SURFACE:],cloud[handoff,SURFACE:]
                seen=(pre[:,2]>.03)&(post[:,2]>.03)
                steps=np.linalg.norm(post[seen,:2]-pre[seen,:2],axis=1)*80/2.65
                assert len(steps) and np.max(steps)<3,(key,v,steps)
                item["variants"][v]["handoff_tracked_particles"]=len(steps)
                item["variants"][v]["largest_particle_step_game_pixels"]=round(float(steps.max()),3)
            del item[v]
        model["families"][key]=item
    job=json.loads((native/"simulation/job.json").read_text())
    assert job["state"]=="complete" and job["resources_restored"]
    manifest=dict(fps=60,cell=[128,128],line_length=12,scale=.625,shift_tiles=[0,-.18],
                  native_backend=job["backend"],native_field_sha256=sha(native/"field.glsl"),
                  native_receipt=f"../../{NATIVE_DIR}/simulation/job.json",
                  event_fields=["handoff_tick","free_lifetime_ticks","repeat_ticks_zero_means_once"],
                  families=model["families"],renders=receipts)
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf8")
    for name in ("sand","grass"):
        ground=load(BASE/f"graphics/terrain/{name}-1.png").crop((0,320,512,576)).resize((256,128),Image.Resampling.LANCZOS)
        model["textures"][name]=inline(ground)
    model["textures"]["biter"]=inline(biter_sheet())
    model["sheets"]=sheets
    html=(HERE/"variant_review.html").read_text(encoding="utf8")
    assert html.count("__STUDY_DATA__")==1
    path=pages.parent/"index.html"
    path.write_text(html.replace("__STUDY_DATA__",json.dumps(model,separators=(",",":"))),encoding="utf8")
    print(f"{len(model['families'])} families, {len(sheets)} distinct sheets, {path.stat().st_size} bytes: {path}")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    build(parser.parse_args().root.resolve())
