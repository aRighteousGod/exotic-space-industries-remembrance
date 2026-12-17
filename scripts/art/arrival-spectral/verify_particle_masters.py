"""Audit absolute-population arrival masters and count meshes from their frozen choreography."""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
from itertools import groupby
import json
from pathlib import Path
import sys

import numpy as np

from pack_final import LAYERS, loaded_frames
from render_geometry import particle_mesh, particle_template

HERE = Path(__file__).resolve().parent



def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def check(ok, message):
    if not ok:
        raise ValueError(message)


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    sys.modules[name] = result
    spec.loader.exec_module(result)
    return result


def peak_summary(counts):
    peak = max(counts)
    poses = [f for f, count in enumerate(counts, 1) if count == peak]
    intervals = []
    for _, group in groupby(enumerate(poses), key=lambda pair: pair[1] - pair[0]):
        run = [f for _, f in group]
        intervals.append([run[0], run[-1]])
    return {"peak":peak, "frames_at_peak":len(poses), "intervals_at_peak_inclusive":intervals,
            "frame_instances":sum(counts)}


def geometry(root, count, art_path, shared_path, variant="palimpsest"):
    cache_dir = root / "nexus" / str(count)
    archive = cache_dir / "particles.npz"
    native = json.loads((cache_dir / "receipt.json").read_text())
    native_hash = sha(archive)
    check(native_hash == native["sha256"] and native["state"] == "complete", "Native archive fingerprint changed")
    module("choreography", shared_path)
    if (art_path.parent/"suture_layout.py").exists():
        module("suture_layout",art_path.parent/"suture_layout.py")
    art = module("absolute_population_take", art_path)
    physical=native.get("recipe")=="hanging-tear-native-fluid"
    if physical:
        check(native["solver"]=="APIC" and native["frames"]==480 and native["peak"]==128000 and
              not any(native["new_ids"][394:]),"APIC timing or emitter cutoff mismatch")
        check(native["liquid_sha256"]==sha(cache_dir/"liquid.json"),"Changed native fluid manifest")
        art.bind_native(cache_dir)
    identity = np.identity(3, dtype=np.float32)
    shape = {"palimpsest":"ash","witness-engine":"flake","black-suture":None}[variant]
    triangles_per_flake = len(particle_template(shape)[1]) if shape else None
    rows = []
    with np.load(archive) as pbd:
        ids, xyz, age, offsets = (pbd[key] for key in ("ids", "positions", "life", "offsets"))
        native_counts = np.diff(offsets).tolist()
        check(len(native_counts) == native["frames"] and native_counts == native["counts"] and max(native_counts) == count,
              "Native frame count or requested peak mismatch")
        for f in range(1,native["frames"]+1):
            lo, hi = offsets[f-1:f+1]
            pose = art.arrival_frame(variant, f, None, ids[lo:hi], xyz[lo:hi], age[lo:hi])
            layers = dict.fromkeys(LAYERS, 0)
            if variant=="black-suture":
                contributions=pose.get("surface_ids",{})
                used=np.concatenate(list(contributions.values())) if contributions else np.empty(0,dtype=ids.dtype)
                unique=np.unique(used)
                check(len(used)==len(unique) and np.all(np.isin(unique,ids[lo:hi],assume_unique=True)),
                      f"Repeated or unobserved liquid contributor at frame {f}")
                for domain, members in contributions.items():
                    layer={"sheet":"rear","inner":"rear","lip":"rear","pool":"ground","drops":"front","liquid":"rear"}[domain]
                    layers[layer]+=len(members)
                # The pool can receive deposits before the first visible ripple.
                check(not len(used) or any(len(pose[k]) for k in ("particles","curves","surfaces")),
                      f"Contributors without submitted geometry at frame {f}")
                rows.append(dict(frame=f,native=int(hi-lo),submitted=len(used),layers=layers,
                    surface_contributors={k:len(v) for k,v in contributions.items()},
                    mesh_instances=sum(len(b["xyz"]) for b in pose["particles"]),smoke_parcels=0))
                if physical:
                    vertices,faces=art.load_surface(f)
                    meshes=[p for p in pose["surfaces"] if p.get("native_liquid")]
                    check(np.array_equal(ids[lo:hi],used) and len(meshes)==int(len(faces)>0) and
                          all(np.array_equal(p["vertices"],vertices) and np.array_equal(p["faces"],faces)
                              for p in meshes),f"Submitted surface diverges from native data at {f}")
                    if len(used):
                        check(len(faces)>0,f"Missing native liquid triangles at {f}")
                    rows[-1]["liquid_mesh"]=pose["liquid_mesh"]
                continue
            for batch in pose["particles"]:
                check(batch["shape"] == shape, f"Unexpected particle shape at f{f}")
                instances = len(batch["xyz"])
                # Orientation preserves the number of emitted triangles.
                face_count = sum(len(faces) for _, faces in particle_mesh(batch, identity))
                check(face_count == triangles_per_flake * instances, f"Mesh emission mismatch at f{f}")
                layers[batch["layer"]] += instances
            smoke_count = 0
            for batch in pose.get("smoke",[]):
                n = len(batch["xyz"])
                check(batch["xyz"].shape==(n,3) and batch["mass"].shape==batch["heat"].shape==batch["crest"].shape==(n,)
                      and np.all(np.isfinite(batch["xyz"])) and np.all(batch["mass"]>0)
                      and np.all(np.isfinite(batch["mass"])) and np.all(np.isfinite(batch["crest"]))
                      and np.all(np.isfinite(batch["heat"])),f"Invalid smoke parcels at f{f}")
                smoke_count += n
            layers["ground"] += smoke_count
            submitted = sum(layers.values())
            check(submitted <= hi-lo, f"More flakes than native particles at f{f}")
            rows.append({"frame":f, "native":int(hi-lo), "submitted":submitted, "layers":layers,
                         "mesh_instances":submitted-smoke_count,"smoke_parcels":smoke_count})
    submitted = peak_summary([r["submitted"] for r in rows])
    if variant=="black-suture" and not physical:
        expected={"sheet":52800,"inner":28800,"lip":19200,"pool":19200,"drops":8000}
        check(native["frames"]==480 and native.get("recipe")=="hanging-tear-lip-and-floor" and
              all(row["surface_contributors"]==expected for row in rows if row["submitted"]==count),
              "Hanging Tear peak allocation or native source mismatch")
    check(submitted["peak"] == count, f"Submitted geometry peaks at {submitted['peak']} flakes; requested {count}")
    return {"variant":variant, "native_sha256":native_hash, "choreography_sha256":sha(art_path),
            **({"intentionally_empty_layers":list(art.EMPTY_LAYERS),"liquid_sha256":native["liquid_sha256"],
                "recipe_sha256":sha(cache_dir/native["run"]/"recipe.json"),
                "layout_sha256":sha(art_path.with_name("suture_layout.py"))} if physical else {}),
            "shared_sha256":sha(shared_path), "geometry_sha256":sha(HERE/"render_geometry.py"),
            "smoke_sha256":sha(HERE/"particle_smoke.py"),
            "native":peak_summary(native_counts), "submitted":submitted, "triangles_per_flake":triangles_per_flake,
            "frames":rows}


def bounds(boxes):
    return [min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes)]


def masters(count, take, flakes):
    r = json.loads((take/"render-manifest.json").read_text())
    inputs, quality, device = r["inputs"], r["quality"], r["gpu_resources"]["cycles_device"]
    frames=range(1,len(flakes["frames"])+1)
    check(r["state"] == "complete" and set(r["frames"]) == {str(f) for f in frames}, "Incomplete master poses")
    check(r["fps"] == 60 and inputs["variant"] == flakes["variant"] and inputs["particle_count"] == count and inputs["density"] is None,
          "Wrong variant, population mode or cadence")
    check(flakes["native_sha256"] == inputs["native_cache_sha256"] and r["measured_peak_live"] == count, "Native peak or digest mismatch")
    for key, field in (("choreography.py","choreography_sha256"),("shared_choreography.py","shared_sha256"),
                       ("render_geometry.py","geometry_sha256")):
        check(inputs["sources"][key] == flakes[field], f"Frozen {key} differs from actual geometry audit")
    for row in flakes["frames"]:
        rendered = r["frames"][str(row["frame"])]
        check(rendered["live_particles"] == row["native"] and rendered["submitted_particles"] == row["submitted"],
              f"Rendered live or submitted population disagrees with frozen geometry at f{row['frame']}")
        check(rendered.get("smoke_parcels",0)==row["smoke_parcels"],f"Volume input mismatch at f{row['frame']}")
        if "surface_contributors" in row:
            check(rendered.get("native_surface_contributors",{})==row["surface_contributors"],
                  f"Native liquid role mismatch at f{row['frame']}")
        if "liquid_mesh" in row:
            check(rendered["liquid_mesh"]==row["liquid_mesh"],f"Native triangle source changed at {row['frame']}")
    if "liquid_sha256" in flakes:
        check(inputs["sources"]["liquid.json"]==flakes["liquid_sha256"] and
              inputs["sources"]["fluid-recipe.json"]==flakes["recipe_sha256"] and
              inputs["sources"]["suture_layout.py"]==flakes["layout_sha256"] and
              r["intentionally_empty_layers"]==flakes["intentionally_empty_layers"],"Physical source or pass mismatch")
    if any(row["smoke_parcels"] for row in flakes["frames"]):
        check(inputs["sources"]["particle_smoke.py"]==flakes["smoke_sha256"],"Optical field source changed")
    check(inputs["quality"] == quality["profile"] == "ultra" and not quality["overrides"], "Expected unmodified Ultra")
    check(quality["internal_dimensions"] == [1344,1344] and quality["output_dimensions"] == [672,672], "Unexpected dimensions")
    cycles, denoiser = quality["actual_cycles"], quality["denoising"]
    check(cycles["samples"] == 4096 and cycles["adaptive_min_samples"] == 128 and np.isclose(cycles["adaptive_threshold"],.003),
          "Cycles sampling differs from Ultra")
    check(cycles["use_denoising"] and denoiser["quality"] == "HIGH" and denoiser["prefilter"] == "ACCURATE" and
          denoiser["cycles_oidn_device"] == "CPU" and len(quality["reduction_nodes"]) == len(LAYERS), "Ultra reduction/denoising mismatch")
    check(device["scene_device"] == "GPU" and not device["include_cpu"] and
          all(d["type"] != "CPU" for d in device["devices"] if d["use"]), "Cycles GPU selection mismatch")
    check(r["minimum_observed_free_vram"] >= 1024**3 and r["preset"]["ortho_scale"] == 10.5, "GPU headroom or camera changed")
    per_frame = {f:[] for f in frames}
    layer_summary, total_bytes = {}, 0
    for layer in LAYERS:
        files = list((take/layer).glob("*.png"))
        check({p.name for p in files} == {f"{f:04d}.png" for f in frames}, f"Extra/missing masters for {layer}")
        total_bytes += sum(p.stat().st_size for p in files)
        items, _ = loaded_frames(take,layer,r,pixels_per_tile=64)
        active = []
        for f, (box, pixels) in enumerate(items, 1):
            if pixels.size:
                per_frame[f].append(box)
                active.append(f)
        if layer in flakes.get("intentionally_empty_layers",[]):
            check(not active, f"Unexpected pixels in empty pass {layer}")
            layer_summary[layer]={"active_frames":0}
            continue
        check(active, f"Empty pass {layer}")
        layer_summary[layer] = {"active_frames":len(active),"first":min(active),"last":max(active)}
        del items
    occupied = {f:bounds(boxes) for f,boxes in per_frame.items() if boxes}
    broad = max(occupied, key=lambda f:occupied[f][2]-occupied[f][0])
    width = occupied[broad][2]-occupied[broad][0]
    title = {"palimpsest":"Ash Inheritance","witness-engine":"Moth Eye","black-suture":"The Hanging Tear"}[flakes["variant"]]
    return {"verified_utc":datetime.now(timezone.utc).isoformat(), "passed":True, "variant":title,
            "fps":60, "frames":len(frames), "rgba16_pngs":len(LAYERS)*len(frames), "total_master_bytes":total_bytes,
            "cache_sha256":flakes["native_sha256"], "native":flakes["native"], "submitted":flakes["submitted"],
            "native_render_seconds":r["render_seconds"], "quality":quality, "gpu":device, "preset":r["preset"],
            "minimum_observed_free_vram_bytes":r["minimum_observed_free_vram"], "sources":inputs["sources"],
            "master_frame_bounds":bounds(occupied.values()), "widest_frame":broad, "widest_width_source_pixels":width,
            "widest_width_at_original_scale_0_5_pixels":width/2, "layers":layer_summary}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--variant", choices=("palimpsest","witness-engine","black-suture"), default="palimpsest")
    ap.add_argument("--particle-count", type=int, required=True)
    ap.add_argument("--geometry-only", action="store_true")
    ap.add_argument("--choreography", type=Path)
    ap.add_argument("--shared-choreography", type=Path)
    ap.add_argument("--output", type=Path, help="Output directory for a pre-final geometry check.")
    args = ap.parse_args()
    if not args.geometry_only and (args.output or args.choreography or args.shared_choreography):
        ap.error("Master verification reads the selected frozen sources and writes beside the final")
    root = args.root.resolve()
    take = root/"final"/str(args.particle_count)/args.variant
    destination = args.output or root/("geometry-verification" if args.geometry_only else "final")
    art = args.choreography or take/"choreography-source.py"
    shared = args.shared_choreography or take/"choreography.py"
    flakes = geometry(root,args.particle_count,art.resolve(),shared.resolve(),args.variant)
    destination.mkdir(parents=True, exist_ok=True)
    (destination/"flake-instances.json").write_text(json.dumps(flakes,indent=2)+"\n",encoding="utf-8")
    print("Submitted geometry:",flakes["submitted"],flush=True)
    if not args.geometry_only:
        result = masters(args.particle_count,take,flakes)
        (destination/"render-verification.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print(f"Verified {result['rgba16_pngs']} RGBA16 masters.",flush=True)


if __name__ == "__main__":
    main()
