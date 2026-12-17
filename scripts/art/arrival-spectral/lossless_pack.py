"""Losslessly recompress a verified arrival pack and retain its 16-bit atlas receipts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess

import imageio_ffmpeg
import oxipng

from pack_final import write_json, write_prototypes


def chunks(data):
    pos = 8
    while pos < len(data):
        size, kind = struct.unpack_from(">I4s", data, pos)
        end = pos + size + 12
        yield kind, data[pos:end]
        pos = end


def optimize_atlas(job):
    source, destination, stripe, zopfli = job
    relative = stripe["file"]
    original = (source/relative).read_bytes()
    if sha256(original).hexdigest() != stripe["sha256"]:
        raise ValueError(f"Source atlas differs from its verified manifest: {relative}")
    deflater = oxipng.Deflaters.zopfli(4) if zopfli else oxipng.Deflaters.libdeflater(12)
    optimized = oxipng.optimize_from_memory(original, level=4, deflate=deflater, fast_evaluation=zopfli,
        optimize_alpha=False, bit_depth_reduction=False, color_type_reduction=False,
        grayscale_reduction=False, palette_reduction=False, scale_16=False)
    if optimized[:33] != original[:33] or original[24:26] != bytes((16,6)):
        raise ValueError(f"Unexpected RGBA16 image header: {relative}")
    # Use only the new IDAT stream. In particular, preserve the original ICC
    # profile name, compressed profile, and color intent chunks byte for byte.
    idat = b"".join(payload for kind,payload in chunks(optimized) if kind==b"IDAT")
    parts = [original[:8]]
    for kind,payload in chunks(original):
        if kind == b"IDAT":
            if idat:
                parts.append(idat)
                idat = b""
        else:
            parts.append(payload)
    candidate = b"".join(parts)
    out = destination/relative
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_bytes(candidate if len(candidate)<len(original) else original)
    def decoded(path):
        return subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-threads","1","-i",str(path),
            "-frames:v","1","-pix_fmt","rgba64be","-threads","1","-f","hash","-hash","sha256","-"]).decode().strip()
    samples = decoded(source/relative)
    if decoded(out) != samples:
        raise ValueError(f"Decoded RGBA16 samples changed: {relative}")
    return dict(file=relative, original_bytes=len(original), bytes=out.stat().st_size,
                original_sha256=stripe["sha256"], sha256=sha256(out.read_bytes()).hexdigest(), rgba64be=samples)


def optimize(source,destination,workers,zopfli):
    manifest = json.loads((source/"manifest.json").read_bytes())
    verified = json.loads((source/"roundtrip-verification.json").read_bytes())
    if not (manifest["complete_variant_set"] and verified["passed"] and manifest["bit_depth"]==16
            and verified["costs"]["png_bytes"]==manifest["png_bytes"]):
        raise ValueError("Expected a verified RGBA16 production pack")
    destination.mkdir(parents=True,exist_ok=False)
    stripes = [s for v in manifest["variants"] for layer in v["layers"] for s in layer["stripes"]]
    by_file = {s["file"]:s for s in stripes}
    if len(stripes)!=len(by_file):
        raise ValueError("Repeated atlas path")
    jobs = [(source,destination,s,zopfli) for s in sorted(stripes,key=lambda s:-s["bytes"])]
    with ThreadPoolExecutor(workers) as pool, (destination/"lossless-atlases.jsonl").open("w",encoding="utf8") as log:
        for row in pool.map(optimize_atlas,jobs):
            print(json.dumps(row),file=log,flush=True)
            by_file[row["file"]].update(bytes=row["bytes"],sha256=row["sha256"])
    costs = {v["variant"]:v for v in verified["variants"]}
    for variant in manifest["variants"]:
        costs[variant["name"]]["png_bytes"] = sum(s["bytes"] for l in variant["layers"] for s in l["stripes"])
    manifest["png_bytes"] = sum(s["bytes"] for s in stripes)
    verified["costs"]["png_bytes"] = manifest["png_bytes"]
    verified["lossless_source_manifest_sha256"] = sha256((source/"manifest.json").read_bytes()).hexdigest()
    write_prototypes(destination,manifest)
    write_json(destination/"manifest.json",manifest)
    write_json(destination/"roundtrip-verification.json",verified)
    print(f"Verified {len(stripes)} RGBA16 atlases, {manifest['png_bytes']:,} bytes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--workers",type=int,default=3)
    parser.add_argument("--zopfli",action="store_true",help="Try a slower second pass on an optimized pack.")
    options = parser.parse_args()
    os.environ.setdefault("RAYON_NUM_THREADS","4")
    optimize(options.source,options.output,options.workers,options.zopfli)
