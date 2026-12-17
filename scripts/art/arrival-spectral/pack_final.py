"""Pack three selected Ultra masters and independently decode every 16-bit atlas cell."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import time
import uuid

import imageio_ffmpeg
import numpy as np
from PIL import Image
from suture_registration import opening_registration

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO/".codex/esir/asset-generators/arrival-effects"))
sys.path.insert(0, str(REPO/".codex/skills/meshy-blender-spritesheet/scripts"))
from pack import COLORS, LAYERS, SPEC, temporal_segments, write_prototypes
from png_frames import COLOR_CHUNKS, SIGNATURE, read_frame, write_frame

MASTER_SIZE = 672
SIZE = 336
MAXVAL = 65535
encoded = np.arange(65536,dtype=np.float64)/MAXVAL
TO_LINEAR = np.where(encoded<=.04045,encoded/12.92,((encoded+.055)/1.055)**2.4).astype(np.float32)
TO_DISPLAY = np.rint(np.where(encoded<=.0031308,12.92*encoded,1.055*encoded**(1/2.4)-.055)*MAXVAL).astype(np.uint16)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data,indent=2)+"\n", encoding="utf-8")


def png_info(data):
    if data[:8]!=SIGNATURE:
        raise ValueError("Bad PNG signature")
    width,height,depth,color=struct.unpack(">IIBB",data[16:26])
    if (width,height,depth,color)!=(MASTER_SIZE,MASTER_SIZE,16,6):
        raise ValueError("Expected 672-square Ultra RGBA16 master")
    metadata=[]
    pos=8
    while pos+12<=len(data):
        size=struct.unpack_from(">I",data,pos)[0]
        kind=data[pos+4:pos+8]
        if kind in COLOR_CHUNKS:
            metadata.append((kind,data[pos+8:pos+8+size]))
        pos+=size+12
    return metadata


def native_pixels(source,pixels_per_tile=32):
    """Trim at source resolution or area integrate in linear premultiplied light."""
    if pixels_per_tile not in (32,64):
        raise ValueError("Expected 32 or 64 source pixels per tile")
    alpha=source[:,:,3]
    mask=alpha!=0
    yy,xx=np.where(mask)
    if not len(xx):
        return (0,0,0,0),np.empty((0,0,4),dtype=">u2")
    if pixels_per_tile==64:
        x0,x1=int(xx.min()),int(xx.max())+1
        y0,y1=int(yy.min()),int(yy.max())+1
        if min(x0,y0)==0 or max(x1,y1)>=MASTER_SIZE:
            raise ValueError("Ultra source touches the camera edge")
        return (x0,y0,x1,y1),source[y0:y1,x0:x1].copy()
    x0,x1=int(xx.min())//2,(int(xx.max())+2)//2
    y0,y1=int(yy.min())//2,(int(yy.max())+2)//2
    if x0==0 or y0==0 or x1>=SIZE or y1>=SIZE:
        raise ValueError("Ultra source touches the camera edge")
    region=source[2*y0:2*y1,2*x0:2*x1]
    h,w=y1-y0,x1-x0
    box=region.reshape(h,2,w,2,4)
    samples=box[:,:,:,:,3].astype(np.float32)
    coverage=samples.sum(axis=(1,3))
    linear=(TO_LINEAR[box[:,:,:,:,:3]]*samples[...,None]).sum(axis=(1,3))
    linear/=np.maximum(coverage,1)[:,:,None]
    result=np.empty((h,w,4),dtype=">u2")
    result[:,:,:3]=TO_DISPLAY[np.clip(np.rint(linear*MAXVAL).astype(np.int32),0,MAXVAL)]
    result[:,:,3]=np.rint(coverage/4).astype(np.uint16)
    result[result[:,:,3]==0]=0
    return (x0,y0,x1,y1),result


def visible_width(directory,side=SIZE):
    """Measure the widest visible pose of the four registered sprite roles."""
    peak=0
    peak_frame=None
    bounds=[side,side,0,0]
    # Measure the registered frames actually present in this completed take.
    for filename in sorted((directory/"ground").glob("*.png")):
        frame=int(filename.stem)
        merged=Image.new("L",(side,side))
        for role in LAYERS:
            with Image.open(directory/role/f"{frame:04d}.png") as image:
                alpha=image.getchannel("A").resize((side,side),Image.Resampling.LANCZOS)
            # Porter-Duff union of alpha, independent of the layer's pigment.
            merged=Image.composite(255,merged,alpha)
        mask=np.asarray(merged)>=32
        xs=np.flatnonzero(mask.sum(axis=0)>=3)
        ys=np.flatnonzero(mask.sum(axis=1)>=3)
        if len(xs) and len(ys):
            left,top,right,bottom=int(xs[0]),int(ys[0]),int(xs[-1]+1),int(ys[-1]+1)
            bounds=[min(bounds[0],left),min(bounds[1],top),max(bounds[2],right),max(bounds[3],bottom)]
            if right-left>peak:
                peak,peak_frame=right-left,frame
    if not peak:
        raise ValueError("No visible arrival in "+str(directory))
    return dict(peak_width_px=peak,peak_frame=peak_frame,
                extents_from_origin_px=[edge-side/2 for edge in bounds],canvas_px=side)


def size_for_width(directory,target_tiles):
    authored=visible_width(directory)
    target_px=32*target_tiles
    # As wisps enlarge, columns that were below the support threshold become
    # visible. Fit again at gameplay resolution using the full take.
    side=round(SIZE*target_px/authored["peak_width_px"])
    trials={}
    while side not in trials and len(trials)<6:
        raster=visible_width(directory,side)
        trials[side]=raster
        error=target_px-raster["peak_width_px"]
        if error==0:
            break
        next_side=round(side*target_px/raster["peak_width_px"])
        side=side+(1 if error>0 else -1) if next_side==side else next_side
    # Sparse wing tips can cross the three-pixel threshold on different poses at
    # adjacent sizes. A proportional update can jump over an exact integer fit.
    side,raster=min(trials.items(),key=lambda pair:abs(pair[1]["peak_width_px"]-target_px))
    if raster["peak_width_px"] != target_px:
        under = [s for s,r in trials.items() if r["peak_width_px"] < target_px]
        over = [s for s,r in trials.items() if r["peak_width_px"] > target_px]
        if under and over:
            a,b = min(((a,b) for a in under for b in over),key=lambda pair:abs(pair[0]-pair[1]))
            candidates = range(max(1,min(a,b)-4),max(a,b)+5)
        else:
            candidates = range(max(1,side-8),side+9)
        for candidate in sorted(candidates,key=lambda s:abs(s-side)):
            if candidate in trials:
                continue
            measured = visible_width(directory,candidate)
            if abs(measured["peak_width_px"]-target_px) < abs(raster["peak_width_px"]-target_px):
                side,raster=candidate,measured
            if raster["peak_width_px"] == target_px:
                break
    if abs(raster["peak_width_px"]-target_px)>1:
        raise ValueError(f"Unable to fit {directory} to {target_px} gameplay pixels")
    scale=side/SIZE
    return dict(target_width_tiles=target_tiles,world_size_multiplier=scale,
                authored=authored,game_raster_estimate=raster,
                measurement="All poses, four layers, alpha >=32/255 and at least three supported pixels per column.")


def loaded_frames(directory,role,rendering,pixels_per_tile=32):
    frame_count=len(rendering["frames"])
    tool=imageio_ffmpeg.get_ffmpeg_exe()
    cmd=[tool,"-nostdin","-loglevel","error","-threads","1","-framerate","60",
         "-start_number","1","-i",str(directory/role/"%04d.png"),"-frames:v",str(frame_count),
         "-threads","1","-f","rawvideo","-pix_fmt","rgba64be","pipe:1"]
    worker=subprocess.Popen(cmd,stdout=subprocess.PIPE,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    metadata=None
    records=[]
    try:
        for frame in range(1,frame_count+1):
            data=(directory/role/f"{frame:04d}.png").read_bytes()
            if digest(data)!=rendering["frames"][str(frame)]["layer_sha256"][role]:
                raise ValueError(f"Source changed after Ultra render: {role}/{frame}")
            chunks=png_info(data)
            raw=worker.stdout.read(MASTER_SIZE**2*8)
            if len(raw)!=MASTER_SIZE**2*8:
                raise ValueError(f"Incomplete 16-bit decode at {role}/{frame}")
            image=np.frombuffer(raw,dtype=">u2").reshape(MASTER_SIZE,MASTER_SIZE,4)
            box,pixels=native_pixels(image,pixels_per_tile)
            if pixels.size:
                if metadata is None:
                    metadata=chunks
                if metadata!=chunks:
                    raise ValueError(f"Color metadata changed within {role}")
            records.append((box,pixels))
        if worker.stdout.read(1) or worker.wait()!=0:
            raise ValueError(f"Unexpected end of decode on {role}")
    finally:
        if worker.poll() is None:
            worker.kill()
            worker.wait()
    if records[0][1].size or records[-1][1].size:
        raise ValueError(f"Nonempty terminal frame in {role}")
    return records,metadata or []


def write_role(output,name,role,records,metadata,pixels_per_tile=32,size_multiplier=1):
    active=[i for i,(_,pixels) in enumerate(records) if pixels.size]
    if not active:
        raise ValueError(f"{name} has no {role} layer")
    boxes=[records[i][0] for i in active]
    box=(min(b[0] for b in boxes)-1,min(b[1] for b in boxes)-1,
         max(b[2] for b in boxes)+1,max(b[3] for b in boxes)+1)
    width,height=box[2]-box[0],box[3]-box[1]
    cols=min(16,2048//width)
    capacity=cols*(2048//height)
    origin=168*(pixels_per_tile/32)
    scale=size_multiplier*32/pixels_per_tile
    if scale==1:
        scale=1  # Preserve the original generated Lua representation.
    layers=[]
    for segment,(begin,end) in enumerate(temporal_segments(active[0],active[-1])):
        key=f"{role}-{segment:02d}"
        stripes=[]
        hashes=[]
        for page,start in enumerate(range(begin,end+1,capacity)):
            count=min(capacity,end-start+1)
            rows=math.ceil(count/cols)
            atlas=np.zeros((rows*height,cols*width,8),np.uint8)
            for i in range(count):
                bounds,pixels=records[start+i]
                ax,ay=(i%cols)*width,(i//cols)*height
                if pixels.size:
                    x,y=bounds[0]-box[0],bounds[1]-box[1]
                    ph,pw=pixels.shape[:2]
                    atlas[ay+y:ay+y+ph,ax+x:ax+x+pw]=pixels.view(np.uint8).reshape(ph,pw,8)
                hashes.append(digest(atlas[ay:ay+height,ax:ax+width].tobytes()))
            relative=f"{name}/{key}-{page:02d}.png"
            path=output/relative
            write_frame(path,atlas,16,metadata)
            decoded,depth,color_chunks=read_frame(path)
            if depth!=16 or color_chunks!=metadata or not np.array_equal(decoded,atlas):
                raise ValueError(f"RGBA16 stripe round trip failed: {relative}")
            # Rebuild the full native-sized frame from each decoded cell.
            for i in range(count):
                ax,ay=(i%cols)*width,(i//cols)*height
                expected=np.zeros((height,width,8),np.uint8)
                bounds,pixels=records[start+i]
                if pixels.size:
                    x,y=bounds[0]-box[0],bounds[1]-box[1]
                    ph,pw=pixels.shape[:2]
                    expected[y:y+ph,x:x+pw]=pixels.view(np.uint8).reshape(ph,pw,8)
                if not np.array_equal(decoded[ay:ay+height,ax:ax+width],expected):
                    raise ValueError(f"Packed cell failed registration at {role}/{start+i+1}")
            stripes.append(dict(file=relative,width_in_frames=cols,height_in_frames=rows,
                frames_used=count,bytes=path.stat().st_size,sha256=digest(path.read_bytes()),
                decoded_bytes=int(atlas.nbytes),rgba8_equivalent_bytes=int(atlas.nbytes//2)))
        layers.append(dict(name=key,role=role,prototype=f"ei-arrival-{name}-{key}",
            render_layer=LAYERS[role],light_mode="glow" if role=="luminous" else "occluder",
            offset=begin,frames=end-begin+1,width=width,height=height,scale=scale,
            shift=[(box[0]+width/2-origin)*size_multiplier/pixels_per_tile,
                   (box[1]+height/2-origin)*size_multiplier/pixels_per_tile],
            source_bbox=list(box),stripes=stripes,packed_cell_sha256=hashes))
    actual=[f for l in layers for f in range(l["offset"],l["offset"]+l["frames"])]
    if actual!=list(range(active[0],active[-1]+1)):
        raise ValueError(f"Noncontiguous layer clock at {name}/{role}")
    return layers


def reuse_variant(baseline,tmp,variant):
    """Retain identical sibling assets in a complete privately loadable pack."""
    for layer in variant["layers"]:
        for stripe in layer["stripes"]:
            source=(baseline/stripe["file"]).resolve(strict=True)
            target=tmp/source.relative_to(baseline)
            if digest(source.read_bytes())!=stripe["sha256"]:
                raise ValueError("Changed baseline stripe: "+str(source))
            target.parent.mkdir(exist_ok=True,parents=True)
            try:
                os.link(source,target)
            except OSError:
                shutil.copyfile(source,target)


def pack(root,output,selection=None,scratch=None,*,baseline=None,replace=None,pixels_per_tile=32,
         particle_count=None,size_multiplier=1,target_width_tiles=None,baseline_master_root=None,center_stitch=False):
    if center_stitch and (replace!="black-suture" or particle_count!=128000):
        raise ValueError("Opening registration requires the 128000-particle Black Suture replacement")
    if bool(baseline)!=bool(replace):
        raise ValueError("A single-variant replacement needs its baseline pack")
    if particle_count and (not baseline or selection):
        raise ValueError("An absolute-count replacement requires a baseline and its selected variant")
    prior={}
    if baseline:
        baseline=baseline.resolve(strict=True)
        manifest=json.loads((baseline/"manifest.json").read_text())
        verified=json.loads((baseline/"roundtrip-verification.json").read_text())
        if not verified["passed"] or not manifest["complete_variant_set"]:
            raise ValueError("Expected a verified complete baseline pack")
        prior={v["name"]:v for v in manifest["variants"]}
        prior_costs={c["variant"]:c for c in verified["variants"]}
    if particle_count:
        selection=[None if n==replace else prior[n].get("selection_density") for n in SPEC["variants"]]
    if selection is None or len(selection)!=len(SPEC["variants"]):
        raise ValueError("Choose one density for each variant")
    if output.exists():
        raise FileExistsError(f"Use a fresh staging path: {output}")
    work_dir=scratch.resolve(strict=True) if scratch else output.parent
    tmp=work_dir/f"{output.name}-working-{uuid.uuid4().hex[:8]}"
    tmp.mkdir(parents=True)
    costs=[]
    variants=[]
    for name,density in zip(SPEC["variants"],selection):
        prior_master=bool(baseline and name!=replace)
        if prior_master:
            sibling=prior[name]
            if sibling.get("selection_density")!=density or (density is None and not sibling.get("selection_particle_count")):
                raise ValueError("Wrong baseline density for "+name)
            if not target_width_tiles or sibling.get("visible_width",{}).get("target_width_tiles")==target_width_tiles:
                reuse_variant(baseline,tmp,sibling)
                # The installed foreground order can postdate the artwork receipt.
                for layer in sibling["layers"]:
                    layer["render_layer"]=LAYERS[layer["role"]]
                variants.append(sibling)
                costs.append(dict(prior_costs[name],reused_from=str(baseline)))
                continue
            if not baseline_master_root:
                raise ValueError("Supply the selected sibling's verified master root to resize "+name)
        count=sibling.get("selection_particle_count") if prior_master else particle_count
        take_root=baseline_master_root if prior_master else root
        key=str(count) if count else f"{density}x"
        expected=count or 540*density
        directory=take_root/"final"/key/name
        if prior_master and digest((directory/"render-manifest.json").read_bytes())!=sibling["ultra_manifest_sha256"]:
            raise ValueError("Sibling master differs from the selected baseline: "+name)
        rendering=json.loads((directory/"render-manifest.json").read_text())
        native=json.loads((take_root/"nexus"/key/"receipt.json").read_text())
        frame_count=native["frames"]
        if (rendering["state"]!="complete" or rendering["inputs"]["quality"]!="ultra"
                or rendering["inputs"]["density"]!=density or rendering["inputs"].get("particle_count")!=count
                or set(map(int,rendering["frames"]))!=set(range(1,frame_count+1))):
            raise ValueError("Incomplete selected Ultra render: "+str(directory))
        quality=rendering["quality"]
        if (quality["profile"]!="ultra" or quality["overrides"] or quality["internal_dimensions"]!=[1344,1344]
                or rendering["gpu_resources"]["cycles_device"]["scene_device"]!="GPU"
                or rendering["measured_peak_live"]!=expected):
            raise ValueError("Selected take failed the Ultra profile or measured population check: "+name)
        if (native["state"]!="complete" or native["peak"]!=expected
                or native["sha256"]!=rendering["inputs"]["native_cache_sha256"]):
            raise ValueError("Selected native source differs from the master: "+name)
        if count and max(f["submitted_particles"] for f in rendering["frames"].values())!=count:
            raise ValueError("Selected render did not submit the full particle population: "+name)
        start=time.monotonic()
        sizing=size_for_width(directory,target_width_tiles) if target_width_tiles else {}
        multiplier=sizing.get("world_size_multiplier",size_multiplier)
        layers=[]
        for role in LAYERS:
            records,metadata=loaded_frames(directory,role,rendering,pixels_per_tile)
            if role in rendering.get("intentionally_empty_layers",[]):
                if any(pixels.size for _,pixels in records):
                    raise ValueError(f"Unexpected pixels in declared empty layer {role}")
                continue
            layers.extend(write_role(tmp,name,role,records,metadata,pixels_per_tile,multiplier))
        registration={}
        if center_stitch and name==replace:
            if frame_count!=480:
                raise ValueError("Opening registration expects the 480-frame hanging tear")
            # multiplier is relative to the 336px native canvas; the landmark
            # is specified on the full 672px master even for downsampled atlases.
            anchor=opening_registration(multiplier*SIZE/MASTER_SIZE)
            for layer in layers:
                layer["shift"]=[old+delta for old,delta in zip(layer["shift"],anchor["shift_tiles"])]
            registration["registration"]=anchor
        stripes=[s for layer in layers for s in layer["stripes"]]
        selection_info=({"selection_particle_count":count} if count else {"selection_density":density})
        timing = {"frames":336,"light_phases":[36,90,168,276]} if name=="witness-engine" and frame_count==336 else {}
        if name=="black-suture" and frame_count==480:
            timing={"frames":480,"light_phases":[45,138,282,393]}
        if frame_count != timing.get("frames",288):
            raise ValueError(f"Missing authored light clock for {name} at {frame_count} frames")
        variants.append(dict(name=name,**selection_info,**timing,**registration,authored_pixels_per_tile=pixels_per_tile,
            world_size_multiplier=multiplier,**({"visible_width":sizing} if sizing else {}),
            ultra_manifest_sha256=digest((directory/"render-manifest.json").read_bytes()),
            light_color=list(COLORS[name]),sound="ei-arrival-"+name,layers=layers))
        costs.append(dict(variant=name,density=density,peak_live=native["peak"],source_pixels_per_tile=pixels_per_tile,
            world_size_multiplier=multiplier,effective_pixels_per_world_tile=pixels_per_tile/multiplier,
            authored_frames=frame_count,verified_master_layer_frames=frame_count*len(LAYERS),
            atlas_cells_verified=sum(l["frames"] for l in layers),stripes=len(stripes),
            png_bytes=sum(s["bytes"] for s in stripes),decoded_bytes=sum(s["decoded_bytes"] for s in stripes),
            rgba8_equivalent_bytes=sum(s["rgba8_equivalent_bytes"] for s in stripes),
            ultra_render_seconds=rendering["render_seconds"],packing_seconds=round(time.monotonic()-start,3)))
    longest=max(v.get("frames",288) for v in variants)
    manifest=dict(fps=60,seconds=longest/60,master_frames=longest,default_frames=288,variants=variants,complete_variant_set=True,
        bit_depth=16,channels=4,sprite_priority="extra-high-no-scale",
        frame_reduction=("2x2 linear-light premultiplied area integration to 32 pixels/tile" if pixels_per_tile==32
                         else "Rebuilt layers retain the full 672-square source. Each layer records its game scale and origin."),
        png_bytes=sum(v["png_bytes"] for v in costs),decoded_bytes=sum(v["decoded_bytes"] for v in costs))
    write_json(tmp/"manifest.json",manifest)
    write_prototypes(tmp,manifest)
    write_json(tmp/"roundtrip-verification.json",dict(passed=True,variants=costs,
        costs={k:manifest[k] for k in ("png_bytes","decoded_bytes")},
        scope="Every source hash, 16-bit RGBA atlas cell and trim interval; decoded_bytes is RGBA16 file data including padding."))
    tmp.replace(output)
    return costs


if __name__=="__main__":
    from host_resources import cpu_policy
    cpu_policy()
    ap=argparse.ArgumentParser()
    ap.add_argument("--root",type=Path,default=REPO/"output/arrival-effects/spectral-v2")
    ap.add_argument("--output",type=Path)
    ap.add_argument("--scratch",type=Path,help="Registered same-volume work directory for incomplete packs.")
    ap.add_argument("--baseline",type=Path,help="Verified pack supplying the other two variants.")
    ap.add_argument("--replace",choices=SPEC["variants"],help="Single variant to rebuild against the baseline.")
    ap.add_argument("--center-opening-stitch",action="store_true",help="Place the first hanging-tear stitch on the engineer's torso.")
    ap.add_argument("--pixels-per-tile",type=int,choices=(32,64),default=32)
    sizing=ap.add_mutually_exclusive_group()
    sizing.add_argument("--size-multiplier",type=float,choices=(1,1.25),default=1,
                        help="Scale rebuilt sprites and their offsets around the fixed arrival origin.")
    sizing.add_argument("--target-width-tiles",type=int,choices=(12,),help="Fit each arrival's visible footprint to this width.")
    ap.add_argument("--baseline-master-root",type=Path,help="Ultra master root for the selected baseline siblings.")
    population=ap.add_mutually_exclusive_group(required=True)
    population.add_argument("--particle-count",type=int,choices=(64000,128000,143720),help="Absolute native population of the replacement.")
    population.add_argument("--selection",type=int,nargs=3,choices=(1,4,8,16),
                    metavar=("WITNESS","PALIMPSEST","SUTURE"))
    args=ap.parse_args()
    print(json.dumps(pack(args.root,args.output or args.root/"packed",args.selection,args.scratch,
                          baseline=args.baseline,replace=args.replace,pixels_per_tile=args.pixels_per_tile,
                          particle_count=args.particle_count,size_multiplier=args.size_multiplier,
                          target_width_tiles=args.target_width_tiles,baseline_master_root=args.baseline_master_root,
                          center_stitch=args.center_opening_stitch),indent=2))
