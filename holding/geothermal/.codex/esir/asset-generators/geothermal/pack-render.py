"""Crop a completed preset render with one shared origin, then pack its passes.

All directions and animation poses contribute to the common alpha rectangle.
The saved shift compensates for cropping in native tile coordinates. The source
render stays intact for review and for replay of a different atlas layout.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'.codex/skills/meshy-blender-spritesheet/scripts'))
from png_frames import read_frame, pack_frames
from render_region_exception import load_exception, validate_bounds

PASSES = {"Object":"object_0.png", "Shadow":"object_shadow_0.png",
    "Light A":"object_lightA_0.png"}


def visible_bounds(data, depth, role):
    values = data if depth == 8 else data.copy().view('>u2').reshape(*data.shape[:2],4)
    alpha=values[:,:,3] > 0
    if role=="Light A":
        # The preset can retain body alpha behind a fully occluded emitter.
        # Black additive pixels do not emit light; alpha alone is no witness.
        alpha &= values[:,:,:3].max(axis=2) > (1 if depth == 8 else 257)
    ys,xs=np.nonzero(alpha)
    return (int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)) if len(xs) else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--columns", type=int, default=8)
    parser.add_argument("--margin", type=int, default=4)
    parser.add_argument("--crop",type=int,nargs=4,help="Reviewed fixed rectangle; every source pose must retain a two-pixel alpha margin")
    parser.add_argument("--split-directions", action="store_true")
    parser.add_argument("--render-region-exception", type=Path,
        help="Hash-bound user acceptance of the existing placeholder lance shadow border only")
    parser.add_argument("--group-frames",type=int,
        help="Split a one-direction source into contiguous state animation groups")
    parser.add_argument("--production-frames",type=int,
        help="Pack a leading production sequence; validate and retain trailing diagnostic frames as evidence")
    review = parser.add_mutually_exclusive_group(required=True)
    review.add_argument("--visibility", type=Path,
        help="Authored pass/frame visibility exceptions with state and reason")
    review.add_argument("--alpha", action="store_true",
        help="Pack user-authorized placeholder art without claiming visual acceptance")
    arguments = parser.parse_args()
    assert not (arguments.split_directions and arguments.group_frames), "Choose one grouping scheme"
    manifest_path = arguments.source/"factorio-preset-render-manifest.json"
    manifest = json.loads(manifest_path.read_text())
    exception_reference = ({"path": str(arguments.render_region_exception.resolve()),
        "sha256": hashlib.sha256(arguments.render_region_exception.read_bytes()).hexdigest()}
        if arguments.render_region_exception else None)
    exception = load_exception(exception_reference, manifest_path, manifest)
    declaration = json.loads(arguments.visibility.read_text()) if arguments.visibility else None
    if declaration:
        assert declaration["render_manifest_sha256"]==hashlib.sha256(manifest_path.read_bytes()).hexdigest(), "Visibility refers to another render"
    visibility = declaration["passes"] if declaration else {}
    assert manifest["preflight"]["passed"]
    assert not manifest["preflight"]["framing"]["framing_risk"]
    frames = manifest["frames"]
    if arguments.production_frames is not None:
        assert manifest['directions']==1 and not arguments.split_directions and not arguments.group_frames
        assert 0<arguments.production_frames<frames, "Production subset must leave explicit reference frames"
    if arguments.group_frames:
        assert manifest["directions"]==1 and arguments.group_frames>0 and frames%arguments.group_frames==0
    # Effects can deliberately omit airborne shadows. Require only explicitly
    # rendered passes; never synthesize an empty shadow to satisfy the packer.
    assert "object" in manifest["passes"], "Packing needs a rendered body pass"
    pass_names = {"Object":"object", "Shadow":"shadow", "Light A":"light-alpha"}
    passes = {folder:filename for folder,filename in PASSES.items()
              if pass_names[folder] in manifest["passes"]}
    if "mask" in manifest["passes"]:
        passes["ColorMask"] = "object_mask_0.png"
    if not arguments.alpha:
        assert set(visibility)==set(passes), "Visibility must enumerate exactly the rendered passes"
        for folder in passes:
            assert set(visibility[folder])=={f"{frame:04d}" for frame in range(1,frames+1)}, "Visibility must enumerate every direction/frame"
    assert frames == manifest["directions"]*manifest["animation_frames"]
    assert arguments.columns > 0 and arguments.margin >= 2
    dimensions = None
    rectangle = None
    inputs = []
    for folder in passes:
        paths = sorted((arguments.source/folder).glob("[0-9][0-9][0-9][0-9].png"))
        assert len(paths)==frames, f"Incomplete render pass {folder}"
        for index, path in enumerate(paths,1):
            assert path.stem==f"{index:04d}", "Non-contiguous frame sequence"
            assert path.read_bytes()[25]==6, "A native pass requires explicit RGBA alpha"
            data,depth,_=read_frame(path)
            size=(data.shape[1],data.shape[0])
            dimensions = dimensions or size
            assert size==dimensions, "Frame dimensions differ"
            bounds = visible_bounds(data,depth,folder)
            if arguments.alpha:
                visibility.setdefault(folder,{})[path.stem] = {
                    "state":"visible" if bounds else "empty-unreviewed",
                    "reason":"Alpha placeholder; component visibility review deferred by user"}
            expected = visibility[folder][path.stem]
            if arguments.alpha:
                # Structural checks below still reject clipping, incomplete sequences
                # and mismatched passes. An empty effect is not visual approval.
                if folder=="Object":
                    assert bounds, f"Alpha body is empty: {path}"
            else:
                validate_visibility(expected,bounds,declaration,folder,index,path)
            validate_bounds(bounds, dimensions, manifest, folder, index, path, exception)
            if bounds:
                rectangle = bounds if rectangle is None else (
                    min(rectangle[0],bounds[0]),min(rectangle[1],bounds[1]),
                    max(rectangle[2],bounds[2]),max(rectangle[3],bounds[3]))
            inputs.append({"path":str(path.relative_to(arguments.source)),
                "sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
    if exception:
        exception.finish()
    arguments.accepted_region_exception = exception.receipt if exception else None
    if arguments.production_frames is not None:
        # All raw frames were checked above and share the framing origin. The
        # extra natural-next pose is evidence, not a shipping animation frame.
        manifest = dict(manifest,frames=arguments.production_frames,animation_frames=arguments.production_frames,
            source_frame_selection={'source_frames':frames,'production_frames':list(range(1,arguments.production_frames+1)),
                                    'reference_frames':list(range(arguments.production_frames+1,frames+1))})
        frames = arguments.production_frames
    pack(arguments,manifest,manifest_path,frames,passes,visibility,dimensions,rectangle,inputs)


def validate_visibility(expected,bounds,declaration,folder,index,path):
            assert expected["state"] in ("visible","occluded","not-present"), "Unknown visibility state"
            if expected["state"]=="visible":
                assert bounds, f"Unexpected empty {folder}/{path.name}; declare and review occlusion"
            else:
                assert expected.get("reason"), "Visibility exemption requires a component-specific reason"
                proof=expected.get("evidence",{})
                proof_path=Path(proof.get("path",""))
                assert proof_path.is_file() and hashlib.sha256(proof_path.read_bytes()).hexdigest()==proof.get("sha256"), "Occlusion requires bound review evidence"
                receipt=json.loads(proof_path.read_text())
                assert receipt.get("render_manifest_sha256")==declaration["render_manifest_sha256"], "Occlusion review is for another render"
                assert receipt.get("pass")==folder and receipt.get("frame")==index and receipt.get("component"), "Occlusion review has wrong pass/frame or no component"
                assert receipt.get("verdict")=="pass" and receipt.get("reviewer") and receipt.get("reason"), "Occlusion has not passed inspection"
                view=receipt.get("visibility_view",{})
                view_path=Path(view.get("path",""))
                assert view_path.is_file() and view_path.resolve()!=path.resolve() and hashlib.sha256(view_path.read_bytes()).hexdigest()==view.get("sha256"), "Occlusion needs a separate visibility/depth view"
                assert not bounds, f"Declared absent pass contains pixels: {folder}/{path.name}"


def pack(arguments,manifest,manifest_path,frames,passes,visibility,dimensions,rectangle,inputs):
    assert rectangle, "All render passes are empty"
    left,top,right,bottom = rectangle
    margin = arguments.margin
    rectangle = (max(0,left-margin),max(0,top-margin),
        min(dimensions[0],right+margin),min(dimensions[1],bottom+margin))
    if arguments.crop is not None:
        fixed=tuple(arguments.crop)
        assert 0<=fixed[0]<fixed[2]<=dimensions[0] and 0<=fixed[1]<fixed[3]<=dimensions[1]
        assert min(left-fixed[0],top-fixed[1],fixed[2]-right,fixed[3]-bottom)>=2, "Reviewed crop clips new alpha support"
        rectangle=fixed
    width,height = rectangle[2]-rectangle[0],rectangle[3]-rectangle[1]
    sheet_frames = arguments.group_frames or (manifest["animation_frames"] if arguments.split_directions else frames)
    split=arguments.split_directions or arguments.group_frames is not None
    arguments.columns = min(arguments.columns,sheet_frames)
    rows = math.ceil(sheet_frames/arguments.columns)
    assert width*arguments.columns<=8192 and height*rows<=8192, "Atlas exceeds native size contract"
    output = arguments.output/".Sheets"
    output.mkdir(parents=True,exist_ok=True)
    packed = {}
    for folder,filename in passes.items():
        sheets = []
        for start in range(0,frames,sheet_frames):
            paths=[arguments.source/folder/f"{start+frame+1:04d}.png" for frame in range(sheet_frames)]
            target = output/filename
            if arguments.split_directions:
                target = arguments.output/f"direction-{start//sheet_frames}"/".Sheets"/filename
            elif arguments.group_frames:
                target = arguments.output/f"group-{start//sheet_frames}"/".Sheets"/filename
            target.parent.mkdir(parents=True,exist_ok=True)
            pack_frames(paths,target,arguments.columns,rows,crop=rectangle)
            atlas,depth,metadata=read_frame(target)
            for frame,path in enumerate(paths):
                raw,raw_depth,raw_metadata=read_frame(path)
                x,y=(frame%arguments.columns)*width,(frame//arguments.columns)*height
                assert (depth==raw_depth and metadata==raw_metadata
                        and np.array_equal(raw[rectangle[1]:rectangle[3],rectangle[0]:rectangle[2]],
                                           atlas[y:y+height,x:x+width])), 'Packed channel bytes differ'
            sheets.append({"path":str(target),"sha256":hashlib.sha256(target.read_bytes()).hexdigest(),
                "bytes":target.stat().st_size,"bit_depth":depth,"raw_channel_comparisons":sheet_frames})
        packed[folder] = sheets if split else sheets[0]
    pixels_per_tile = dimensions[0]/manifest["ortho_scale"]
    shift = [(rectangle[0]+width/2-dimensions[0]/2)/pixels_per_tile,
        (rectangle[1]+height/2-dimensions[1]/2)/pixels_per_tile]
    record = {"source_manifest_sha256":hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "frames":frames,"directions":manifest["directions"],"animation_frames":manifest["animation_frames"],
        "source_frame_selection":manifest.get("source_frame_selection"),
        "frame_width":width,"frame_height":height,"columns":arguments.columns,"rows":rows,
        "split_directions":arguments.split_directions,"asset_role":manifest.get("geothermal_asset_role","full"),
        "split_groups":arguments.group_frames is not None,"group_frames":arguments.group_frames,
        "groups":frames//sheet_frames,
        "source_dimensions":dimensions,"crop":rectangle,"shift":shift,"scale":32/pixels_per_tile,
        "pixel_ratio":width*height/(dimensions[0]*dimensions[1]),"passes":packed,"inputs":inputs,
        "visibility":visibility,"alpha_placeholder":arguments.alpha,"visual_acceptance":False,
        "roles":{"Object":"base","Shadow":"shadow","Light A":"additive glow", "ColorMask":"ownership-mask"}}
    if getattr(arguments, 'accepted_region_exception', None):
        record['render_region_exception'] = arguments.accepted_region_exception
    (arguments.output/"crop-manifest.json").write_text(json.dumps(record,indent=2),encoding="utf-8")
    print(json.dumps({key:record[key] for key in ("frames","frame_width","frame_height","shift","scale","pixel_ratio")}))


if __name__ == "__main__":
    main()
