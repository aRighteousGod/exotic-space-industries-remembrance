"""Render one registered four-layer arrival from a detached native particle cache.

Blender 5.3 --background --factory-startup --threads 14 --python-exit-code 1
--python render_blender.py -- --variant witness-engine --density 8 --quality ultra

Use --frames 133 for measurements, then the default 1-288 to resume the same
source/settings receipt. A render is complete only after all 1,152 PNGs exist.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path
import struct
import sys
import time
import zlib

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ORIGINAL = ROOT/".codex/esir/asset-generators/arrival-effects"
QUALITY = ROOT/".codex/skills/meshy-blender-spritesheet/scripts"
sys.path[:0] = [str(HERE), str(QUALITY), str(ORIGINAL), str(Path.home()/".codex/skills/blender-nexus/scripts")]

from nexus_common import GpuLock, gpu_memory, sha256, write_json
from render import setup as setup_arrival_preset
from render_geometry import LAYERS, MATERIALS, build_layers
from render_quality import configure_quality, resolve_quality
import particle_smoke

SIZE = 672



def frame_numbers(spec, frame_count):
    if spec is None:
        return list(range(1,frame_count+1))
    result = set()
    for part in spec.split(","):
        ends = [int(v) for v in part.split("-")]
        if len(ends) not in (1,2) or not 1 <= ends[0] <= ends[-1] <= frame_count:
            raise ValueError(f"Invalid frame interval {part}")
        result.update(range(ends[0],ends[-1]+1))
    return sorted(result)


def make_materials():
    result = []
    for name,(color,metal,roughness,emission,coat,alpha) in MATERIALS.items():
        mat = bpy.data.materials.new("spectral_"+name)
        mat.use_nodes = True
        surface = mat.node_tree.nodes.get("Principled BSDF")
        for socket,value in {
                "Base Color": (*color,1), "Metallic": metal, "Roughness": roughness,
                "Coat Weight": coat, "Coat Roughness": max(.06, roughness*.6),
                "Emission Color": (*color,1), "Emission Strength": emission,
                "Alpha": alpha}.items():
            surface.inputs[socket].default_value = value
        if name.startswith("suture_blood"):
            surface.inputs["IOR"].default_value=1.35
            surface.inputs["Transmission Weight"].default_value=.085
            surface.inputs["Subsurface Weight"].default_value=.035
            surface.inputs["Subsurface Radius"].default_value=(.14,.028,.016)
            surface.inputs["Specular IOR Level"].default_value=.36
        elif name in ("suture_flesh","suture_inner"):
            surface.inputs["Subsurface Weight"].default_value=.12
            surface.inputs["Subsurface Radius"].default_value=(.13,.031,.019)
            nodes=mat.node_tree.nodes
            noise=nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value=87.
            noise.inputs["Detail"].default_value=3.
            noise.inputs["Roughness"].default_value=.62
            coords=nodes.new("ShaderNodeTexCoord")
            mat.node_tree.links.new(coords.outputs["Object"],noise.inputs["Vector"])
            bump=nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value=.18
            bump.inputs["Distance"].default_value=.012
            mat.node_tree.links.new(noise.outputs["Fac"],bump.inputs["Height"])
            mat.node_tree.links.new(bump.outputs["Normal"],surface.inputs["Normal"])
        result.append(mat)
    return result


def initialize(variant, quality):
    # Reuse the v1 camera basis, world, suns, view transform, GPU-only selection,
    # bounded CPU threads and process priority without modifying the source scene.
    scene, basis, resources, preset = setup_arrival_preset(argparse.Namespace(variant=variant, samples=16))
    collections, objects, mats = {}, {}, make_materials()
    scene.render.image_settings.compression = 35
    for layer in LAYERS:
        collection = bpy.data.collections.new("spectral_"+layer)
        scene.collection.children.link(collection)
        mesh = bpy.data.meshes.new("spectral_"+layer)
        obj = bpy.data.objects.new("spectral_"+layer, mesh)
        obj.matrix_world = basis.to_4x4()
        collection.objects.link(obj)
        objects[layer], collections[layer] = obj, collection
    scene.view_layers[0].name = LAYERS[0]
    for layer in LAYERS[1:]:
        scene.view_layers.new(layer)
    for layer in LAYERS:
        view = scene.view_layers[layer]
        for other in LAYERS:
            view.layer_collection.children[collections[other].name].exclude = layer != other
    # Exactly one render pass per physical layer. Different layers cannot
    # occlude each other, shadow each other or contribute indirect lighting.
    tree = bpy.data.node_groups.new("Spectral layer mastering", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket(name="Image",in_out="OUTPUT",socket_type="NodeSocketColor")
    output = tree.nodes.new("NodeGroupOutput")
    files = {}
    for layer in LAYERS:
        source = tree.nodes.new("CompositorNodeRLayers")
        source.layer = layer
        file = tree.nodes.new("CompositorNodeOutputFile")
        file.file_output_items.new("RGBA", "")
        file.format.media_type = "IMAGE"
        file.format.file_format = "PNG"
        file.format.color_mode = "RGBA"
        file.format.color_depth = "16" if quality=="ultra" else "8"
        file.format.compression = 35
        file.save_as_render = True
        tree.links.new(source.outputs["Image"], file.inputs[0])
        files[layer] = file
        if layer == LAYERS[0]:
            tree.links.new(source.outputs["Image"], output.inputs["Image"])
    scene.render.use_compositing = True
    scene.render.compositor_device = "CPU"
    settings = resolve_quality({"quality":"ultra"} if quality=="ultra" else
                               {"quality":"smoke","samples":8,"use_denoising":False})
    report = configure_quality(argparse.Namespace(quality_settings=settings), scene, SIZE, SIZE)
    rotation = scene.camera.matrix_world.to_3x3()
    inv_basis = basis.inverted()
    frame = [inv_basis @ (rotation @ Vector(axis)) for axis in [(1,0,0),(0,0,-1),(0,1,0)]]
    axes = np.asarray([list(axis) for axis in frame], np.float32)
    return scene, objects, files, mats, axes, {"gpu_resources":resources,"preset":preset,"quality":report}


def update_mesh(obj, mats, data):
    old = obj.data
    if data is None:
        obj.hide_render = True
        return
    obj.hide_render = False
    verts, triangles, materials, smooth = data
    # Bulk RNA avoids thousands of Python mesh objects or foreach vertex writes.
    mesh = bpy.data.meshes.new(obj.name)
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set("co", verts.ravel())
    mesh.loops.add(triangles.size)
    mesh.loops.foreach_set("vertex_index",triangles.ravel())
    mesh.polygons.add(len(triangles))
    mesh.polygons.foreach_set("loop_start", np.arange(0,triangles.size,3,dtype=np.int32))
    for material in mats:
        mesh.materials.append(material)
    mesh.polygons.foreach_set("material_index", materials)
    mesh.polygons.foreach_set("use_smooth", smooth)
    mesh.update(calc_edges=True)
    obj.data = mesh
    if old.users == 0:
        bpy.data.meshes.remove(old)


def update_volume(ground, data, directory, frame):
    """The lid smoke shares the ground pass behind the separate particle eye."""
    import openvdb
    name = "spectral_lid_volume"
    obj = bpy.data.objects.get(name)
    if obj:
        old = obj.data
        old_path = Path(old.filepath)
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.volumes.remove(old)
        if old_path.parent==directory and old_path.name.startswith("lid-smoke-"):
            old_path.unlink(missing_ok=True)
    if data is None:
        return
    origin,density,ember,fold = data
    grids=[]
    for grid_name,values in (("density",density),("ember",ember),("fold",fold)):
        grid=openvdb.FloatGrid()
        grid.name=grid_name
        grid.transform=openvdb.createLinearTransform(voxelSize=particle_smoke.VOXEL)
        grid.copyFromArray(values,ijk=tuple(int(k) for k in origin),tolerance=.0001)
        grids.append(grid)
    path=directory/f"lid-smoke-{frame:04d}.vdb"
    openvdb.write(str(path),grids)
    volume=bpy.data.volumes.new(name)
    volume.filepath=str(path)
    obj=bpy.data.objects.new(name,volume)
    ground.users_collection[0].objects.link(obj)
    obj.matrix_world=ground.matrix_world @ Matrix(particle_smoke.AXES.T.tolist()).to_4x4()
    mat=bpy.data.materials.get("spectral_charcoal_vapor")
    if mat is None:
        mat=bpy.data.materials.new("spectral_charcoal_vapor")
        mat.use_nodes=True
        nodes=mat.node_tree.nodes
        nodes.remove(nodes.get("Principled BSDF"))
        shader=nodes.new("ShaderNodeVolumePrincipled")
        shader.inputs["Color"].default_value=(.105,.077,.137,1)
        shader.inputs["Density"].default_value=1.
        shader.inputs["Anisotropy"].default_value=.16
        shader.inputs["Emission Strength"].default_value=1.
        light=nodes.new("ShaderNodeVectorMath")
        light.operation="ADD"
        for i,(channel,tint) in enumerate((("ember",(.59,.035,.006)),("fold",(.062,.047,.083)))):
            attribute=nodes.new("ShaderNodeAttribute")
            attribute.attribute_name=channel
            scale=nodes.new("ShaderNodeVectorMath")
            scale.operation="SCALE"
            scale.inputs[0].default_value=tint
            mat.node_tree.links.new(attribute.outputs["Fac"],scale.inputs["Scale"])
            mat.node_tree.links.new(scale.outputs["Vector"],light.inputs[i])
        mat.node_tree.links.new(light.outputs["Vector"],shader.inputs["Emission Color"])
        mat.node_tree.links.new(shader.outputs["Volume"],nodes.get("Material Output").inputs["Volume"])
    volume.materials.append(mat)


def empty_png(depth):
    """Encode literal transparent endpoint pixels at the requested precision."""
    def chunk(kind, payload):
        return struct.pack(">I",len(payload)) + kind + payload + struct.pack(">I",zlib.crc32(kind+payload)&0xffffffff)
    data = zlib.compress(bytes(SIZE*(1+SIZE*4*(depth//8))),6)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR",struct.pack(">IIBBBBB",SIZE,SIZE,depth,6,0,0,0)) +
            chunk(b"IDAT",data) + chunk(b"IEND",b""))


def check_output(path, depth):
    with path.open("rb") as stream:
        head = stream.read(29)
    if head[:8]!=b"\x89PNG\r\n\x1a\n" or struct.unpack(">IIBB",head[16:26])!=(SIZE,SIZE,depth,6):
        raise RuntimeError(f"Expected {SIZE}x{SIZE}, {depth}-bit RGBA output at {path}")


def paths_at(output, frame):
    return {layer:output/layer/f"{frame:04d}.png" for layer in LAYERS}


def fingerprint(args, cache):
    files = [Path(__file__).resolve(), HERE/"render_geometry.py", HERE/"particle_smoke.py",
             ORIGINAL/"render.py", QUALITY/"render_quality.py", QUALITY/"render_resources.py",
             ROOT/"factorioRenderingPreset_v4.blend"]
    dependencies = {"shared_choreography.py": sha256(args.shared_choreography)} if args.shared_choreography else {}
    if (cache.parent/"liquid.json").is_file():
        native=json.loads((cache.parent/"receipt.json").read_bytes())
        dependencies.update({"liquid.json":sha256(cache.parent/"liquid.json"),
                             "fluid-recipe.json":sha256(cache.parent/native["run"]/"recipe.json"),
                             "suture_layout.py":sha256(args.choreography.with_name("suture_layout.py"))})
    population = {"particle_count": args.particle_count, "density":None} if args.particle_count is not None else {"density":args.density}
    return {"variant":args.variant, **population, "quality":args.quality,
            "native_cache_sha256":sha256(cache), "sources":{"choreography.py":sha256(args.choreography),
                                                            **dependencies, **{p.name:sha256(p) for p in files}}}


def run(args):
    directory = f"{args.density}x" if args.particle_count is None else str(args.particle_count)
    cache_path = args.root/"nexus"/directory/"particles.npz"
    output = args.output or args.root/("final" if args.quality=="ultra" else "comparison")/directory/args.variant
    native_receipt = json.loads((cache_path.parent/"receipt.json").read_bytes())
    frame_count = native_receipt["frames"]
    requested = frame_numbers(args.frames,frame_count)
    fingerprint_now = fingerprint(args,cache_path)
    receipt = output/"render-manifest.json"
    prior = json.loads(receipt.read_text()) if receipt.exists() else None
    if prior and prior["inputs"] != fingerprint_now:
        raise ValueError(f"Existing render uses different inputs. Select a fresh output root: {receipt}")
    # A selected clip may be rendering while another ritual is refined. Preserve
    # the exact source that generated this take, so recovery can explicitly use
    # --choreography <take>/choreography-source.py even after a later revision.
    output.mkdir(parents=True,exist_ok=True)
    frozen = output/"choreography-source.py"
    if not frozen.is_file():
        frozen.write_bytes(args.choreography.read_bytes())
    if sha256(frozen)!=fingerprint_now["sources"]["choreography.py"]:
        raise RuntimeError(f"Frozen choreography differs from the requested take: {frozen}")
    if args.shared_choreography:
        shared = output/"choreography.py"
        if not shared.is_file():
            shared.write_bytes(args.shared_choreography.read_bytes())
        if sha256(shared)!=fingerprint_now["sources"]["shared_choreography.py"]:
            raise RuntimeError(f"Shared choreography changed within the take: {shared}")
        sys.path.insert(0,str(output.resolve()))
    if "suture_layout.py" in fingerprint_now["sources"]:
        layout=output/"suture_layout.py"
        if not layout.exists():
            layout.write_bytes(args.choreography.with_name("suture_layout.py").read_bytes())
        if sha256(layout)!=fingerprint_now["sources"]["suture_layout.py"]:
            raise ValueError("Frozen physical wound layout changed")
    art_spec = importlib.util.spec_from_file_location("spectral_choreography_take",frozen)
    artwork = importlib.util.module_from_spec(art_spec)
    art_spec.loader.exec_module(artwork)
    if hasattr(artwork,"bind_native"):
        artwork.bind_native(cache_path.parent)
    depth = 16 if args.quality=="ultra" else 8
    empty = empty_png(depth)
    for layer in LAYERS:
        (output/layer).mkdir(parents=True,exist_ok=True)
    state = prior or {"inputs":fingerprint_now,"frames":{},"state":"running","fps":60}
    if hasattr(artwork,"EMPTY_LAYERS"):
        state["intentionally_empty_layers"]=list(artwork.EMPTY_LAYERS)
    pending = []
    for frame in requested:
        row = state["frames"].get(str(frame))
        paths = paths_at(output,frame)
        if row and all(p.is_file() and sha256(p)==row.get("layer_sha256",{}).get(k) for k,p in paths.items()):
            for path in paths.values():
                check_output(path,depth)
        else:
            pending.append(frame)
    if not pending:
        if len(state["frames"])==frame_count:
            state["state"] = "complete"
            state["render_seconds"] = round(sum(f["seconds"] for f in state["frames"].values()),3)
            state["measured_peak_live"] = max(f["live_particles"] for f in state["frames"].values())
            write_json(receipt,state)
        print("Requested frames already verified",flush=True)
        return
    with np.load(cache_path) as native:
        offsets, ids, positions, life = (native[key] for key in ("offsets","ids","positions","life"))
    if (len(offsets)!=frame_count+1 or offsets[0]!=0 or offsets[-1]!=len(ids) or
            len(life)!=len(ids) or positions.shape!=(len(ids),3) or np.any(np.diff(offsets)<0)):
        raise ValueError(f"Inconsistent particle cache {cache_path}")
    if args.particle_count is not None and np.diff(offsets).max() != args.particle_count:
        raise ValueError(f"Native cache peak does not match the requested {args.particle_count} particles")
    lock = GpuLock()
    try:
        if min(g["free"] for g in gpu_memory()) < 1024**3:
            raise RuntimeError("GPU has less than 1 GiB available for headroom")
        scene, objects, files, mats, axes, info = initialize(args.variant,args.quality)
        state.update(info, state="running")
        state.pop("error",None)
        write_json(receipt,state)
        for frame in pending:
            start = time.perf_counter()
            scene.frame_set(frame)
            lo, hi = offsets[frame-1:frame+1]
            specimen = artwork.arrival_frame(args.variant,frame,args.density,ids[lo:hi],positions[lo:hi],life[lo:hi])
            if "layer_opacity" in specimen:
                tree=scene.compositing_node_group
                for layer in LAYERS:
                    tag="spectral_fade_"+layer
                    fade=tree.nodes.get(tag)
                    if fade is None:
                        file_input=files[layer].inputs[0]
                        original=file_input.links[0].from_socket
                        fade=tree.nodes.new("CompositorNodeSetAlpha")
                        fade.name=tag
                        fade.inputs["Type"].default_value="Apply Mask"
                        tree.links.new(original,fade.inputs[0])
                        tree.links.new(fade.outputs[0],file_input)
                    fade.inputs[1].default_value=float(specimen["layer_opacity"].get(layer,1))
            layers = build_layers(specimen, axes)
            parcels = specimen.get("smoke",[])
            smoke = particle_smoke.field(parcels)
            if parcels or bpy.data.objects.get("spectral_lid_volume"):
                update_volume(objects["ground"],smoke,output.resolve(),frame)
            paths = paths_at(output,frame)
            active = []
            for layer in LAYERS:
                data = layers[layer]
                update_mesh(objects[layer], mats, data)
                file = files[layer]
                # A known-empty view layer is emitted directly as transparent.
                occupied = data is not None or (layer=="ground" and smoke is not None)
                scene.view_layers[layer].use = occupied
                file.mute = not occupied
                if occupied:
                    file.directory = str(paths[layer].parent.resolve())
                    file.file_name = paths[layer].stem
                    active.append(layer)
                else:
                    paths[layer].write_bytes(empty)
            if active:
                # Limit sample work to the complete projected mesh extents plus
                # a denoising/antialias margin, leaving the camera and output
                # canvas fixed. Native coordinates are centered at the feet.
                xy_bounds = []
                for layer in active:
                    if layers[layer] is None:
                        continue
                    coords = layers[layer][0] @ axes[[0,2]].T / 10.5 + .5
                    xy_bounds.extend((coords.min(axis=0),coords.max(axis=0)))
                if smoke is not None:
                    origin,density,*_ = smoke
                    for corner in (origin,origin+np.array(density.shape)):
                        xy_bounds.append(corner[[0,2]]*particle_smoke.VOXEL/10.5+.5)
                lower = np.min(xy_bounds, axis=0) - 16/SIZE
                upper = np.max(xy_bounds, axis=0) + 16/SIZE
                scene.render.use_border = True
                scene.render.use_crop_to_border = False
                scene.render.border_min_x,scene.render.border_min_y = np.clip(lower,0,1)
                scene.render.border_max_x,scene.render.border_max_y = np.clip(upper,0,1)
                if "FINISHED" not in bpy.ops.render.render(write_still=False):
                    raise RuntimeError(f"Blender render cancelled at frame {frame}")
            for path in paths.values():
                check_output(path,depth)
            state["frames"][str(frame)] = {"seconds":round(time.perf_counter()-start,4),
                "live_particles":int(hi-lo), "layer_sha256":{k:sha256(p) for k,p in paths.items()},
                "submitted_particles":(sum(len(ids) for ids in specimen["surface_ids"].values())
                    if "surface_ids" in specimen else sum(len(batch["xyz"]) for batch in [*specimen["particles"],*parcels])),
                "smoke_parcels":sum(len(batch["xyz"]) for batch in parcels),
                "triangles":{k:int(len(v[1])) if v is not None else 0 for k,v in layers.items()}}
            if "surface_ids" in specimen:
                state["frames"][str(frame)]["native_surface_contributors"]={k:len(v) for k,v in specimen["surface_ids"].items()}
            if "liquid_mesh" in specimen:
                state["frames"][str(frame)]["liquid_mesh"]=specimen["liquid_mesh"]
            if frame==pending[0] or frame%12==0 or frame==pending[-1]:
                memory = gpu_memory()
                state["minimum_observed_free_vram"] = min(state.get("minimum_observed_free_vram",2**63),
                                                          min(g["free"] for g in memory))
                if min(g["free"] for g in memory) < 1024**3:
                    raise RuntimeError(f"GPU headroom fell below 1 GiB at frame {frame}")
            write_json(receipt,state)
            print(f"SPECTRAL_FRAME={frame} seconds={state['frames'][str(frame)]['seconds']}",flush=True)
        state["state"] = "complete" if len(state["frames"])==frame_count else "partial"
        state["render_seconds"] = round(sum(f["seconds"] for f in state["frames"].values()),3)
        state["measured_peak_live"] = max(f["live_particles"] for f in state["frames"].values())
        write_json(receipt,state)
    except BaseException as error:
        state.update(state="failed",error=repr(error))
        write_json(receipt,state)
        raise
    finally:
        lock.close()


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--variant",choices=("witness-engine","palimpsest","black-suture"),required=True)
    population = cli.add_mutually_exclusive_group(required=True)
    population.add_argument("--density",type=int,choices=(1,4,8,16),help="Multiplier of the original 540-particle population.")
    population.add_argument("--particle-count",type=int,help="Absolute native population at peak; uses the count as its cache and output directory name.")
    cli.add_argument("--quality",choices=("comparison","ultra"),required=True)
    cli.add_argument("--root",type=Path,default=ROOT/"output/arrival-effects/spectral-v2")
    cli.add_argument("--choreography",type=Path,default=HERE/"choreography.py")
    cli.add_argument("--shared-choreography",type=Path,help="Freeze the shared choreography module imported by a standalone revision.")
    cli.add_argument("--output",type=Path,help="Optional fresh frame directory, e.g. for an isolated measured pose.")
    cli.add_argument("--frames",help="Inclusive frame intervals. Defaults to the complete native take.")
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.particle_count is not None and args.particle_count < 1:
        cli.error("--particle-count must be positive")
    args.root = args.root.resolve()
    run(args)


if __name__=="__main__":
    main()
