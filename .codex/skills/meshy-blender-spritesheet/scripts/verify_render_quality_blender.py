"""Small native comparison fixture; run with Blender --background --factory-startup.

-- --output-root <ignored staging> --variant baseline|final|ultra [--preflight-only]
Baseline consumes a preserved pre-change renderer at output-root/baseline-render_factorio_preset.py.
No source preset or user preferences are saved. Run variants sequentially.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time

import bpy

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
ROOT = SCRIPTS.parents[3]


def material(name, color, metal=0, rough=.4, emission=0, transmission=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    node = mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (*color, 1)
    node.inputs["Metallic"].default_value = metal
    node.inputs["Roughness"].default_value = rough
    node.inputs["Transmission Weight"].default_value = transmission
    node.inputs["Emission Color"].default_value = (*color, 1)
    node.inputs["Emission Strength"].default_value = emission
    return mat


def fixture():
    objects = []
    metal = material("QC dark brushed metal", (.09, .11, .14), .8, .28)
    trim = material("QC neutral mask trim", (.55, .55, .55), .25, .32)
    glass = material("QC glass", (.7, .9, .95), 0, .08, transmission=1)
    glow = material("QC emission", (.1, .65, .85), 0, .3, emission=8)

    def box(name, location, scale, mat, bevel=0):
        bpy.ops.mesh.primitive_cube_add(size=1, location=location)
        obj = bpy.context.object
        obj.name = name
        obj.scale = scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        obj.data.materials.append(mat)
        if bevel:
            mod = obj.modifiers.new("QC bevel", "BEVEL")
            mod.width, mod.segments = bevel, 3
            obj.modifiers.new("QC normals", "WEIGHTED_NORMAL")
        objects.append(obj)
        return obj

    box("QC chassis", (0, 0, .25), (1.8, 1.35, .5), metal, .07)
    box("QC raised housing", (-.35, .05, .7), (.8, 1.05, .6), metal, .05)
    for i in range(5):
        box("QC thin fin " + str(i), (-.65 + i * .16, -.5, 1.05), (.035, .75, .16), trim)
    box("QC force_trim", (.15, -.69, .3), (1.1, .035, .09), trim)
    box("QC emission strip", (-.35, -.5, .69), (.55, .08, .045), glow)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=.27, location=(.5, -.05, .7))
    obj = bpy.context.object
    obj.name = "QC glass vessel"
    obj.data.materials.append(glass)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    objects.append(obj)
    vol = bpy.data.materials.new("QC volume")
    vol.use_nodes = True
    vol.node_tree.nodes.clear()
    output = vol.node_tree.nodes.new("ShaderNodeOutputMaterial")
    volume = vol.node_tree.nodes.new("ShaderNodeVolumePrincipled")
    volume.inputs["Density"].default_value = 1.2
    volume.inputs["Color"].default_value = (.3, .65, .8, 1)
    vol.node_tree.links.new(volume.outputs["Volume"], output.inputs["Volume"])
    box("QC volume plume", (.5, .4, 1.02), (.3, .3, .6), vol)
    bpy.ops.object.light_add(type="POINT", location=(0, -.6, 1.3))
    obj = bpy.context.object
    obj.data.energy = 3
    obj.data.color = (.1, .65, 1)
    objects.append(obj)
    return objects


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", required=True, type=Path)
    parser.add_argument("--variant", choices=["baseline", "final", "ultra"], required=True)
    parser.add_argument("--preflight-only", action="store_true")
    parser.add_argument("--no-denoise", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    root = args.output_root.resolve()
    script = root / "baseline-render_factorio_preset.py" if args.variant == "baseline" else SCRIPTS / "render_factorio_preset.py"
    spec = importlib.util.spec_from_file_location("fixture_renderer", script)
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    renderer.create_test_cube = fixture
    original_place = renderer.place_imported_objects

    def place_fixture(objects, args, slope_parent=None):
        original_place(objects, args, slope_parent=slope_parent)
        # Explicit fixture roles: neutral owner trim and separately grouped emission.
        for obj in objects:
            if obj.name == "QC force_trim":
                renderer.unlink_from_all(obj)
                renderer.link_to_collection(obj, "Colored")
            if obj.type == "LIGHT" or obj.name == "QC emission strip":
                obj.lightgroup = "Lights"

    renderer.place_imported_objects = place_fixture
    timing = {}
    original_render = renderer.render_animation

    def timed_render(output_dir):
        started = time.perf_counter()
        original_render(output_dir)
        timing["render_seconds"] = time.perf_counter() - started

    renderer.render_animation = timed_render
    name = args.variant + ("-no-denoise" if args.no_denoise else "") + ("-preflight" if args.preflight_only else "")
    destination = root / name
    sys.argv = [str(script), "--", "--preset-blend", str(ROOT / "factorioRenderingPreset_v4.blend"),
                "--test-cube", "--asset-name", "quality-fixture", "--output-dir", str(destination),
                "--quality", "final" if args.variant == "baseline" else args.variant,
                "--frames", "5", "--directions", "4", "--animation-frames", "1",
                "--resolution", "128", "--ortho-scale", "3.2", "--grid", "5x1",
                "--passes", "object,shadow,light-alpha,mask,water-reflection", "--pack-sheets"]
    if args.preflight_only:
        sys.argv.append("--preflight-only")
    if args.no_denoise:
        sys.argv.append("--no-denoise")
    renderer.main()
    scene = renderer.scene()
    manifest_path = destination / "factorio-preset-render-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if "render_seconds" not in manifest["scene"] and timing:
        manifest["scene"].update(timing)
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    signature = {"camera": {"type": scene.camera.data.type, "ortho_scale": scene.camera.data.ortho_scale,
                            "matrix": [list(row) for row in scene.camera.matrix_world]},
                 "view": [scene.view_settings.view_transform, scene.view_settings.look, scene.view_settings.exposure, scene.view_settings.gamma],
                 "lights": {o.name: [o.data.type, o.data.energy, list(o.data.color)] for o in scene.objects if o.type == "LIGHT"},
                 "passes": manifest["passes"]}
    if args.variant != "baseline":
        report = manifest["scene"]["render_quality"]
        assert report["output_dimensions"] == [128, 128]
        assert report["internal_dimensions"] == ([256, 256] if args.variant == "ultra" else [128, 128])
        assert all(layer["samples"] == 0 for layer in report["layers"])
        assert not scene.view_layers["Object"].cycles.use_denoising
        if args.no_denoise:
            assert all(not l.cycles.use_denoising for l in scene.view_layers)
            assert all(n.mute for n in renderer.compositor_tree(scene).nodes if n.bl_idname == "CompositorNodeDenoise")
        # Repeated fitting/configuration must not compound resolution or graph edits.
        settings = renderer.parse_args()
        again = renderer.setup_scene(settings, manifest["passes"], destination)
        assert again["render_quality"]["internal_dimensions"] == report["internal_dimensions"]
        assert len(again["render_quality"]["reduction_nodes"]) == len(report["reduction_nodes"])
    receipt = {"variant": args.variant, "signature": signature, "blender": bpy.app.version_string,
               "source_hash": hashlib.sha256(script.read_bytes()).hexdigest(),
               "preset_hash": hashlib.sha256((ROOT / "factorioRenderingPreset_v4.blend").read_bytes()).hexdigest(),
               "manifest": str(manifest_path), "assertions_passed": True}
    receipt["render_seconds"] = timing.get("render_seconds")
    (destination / "fixture-verification.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print("FIXTURE_VERIFIED=" + name)


if __name__ == "__main__":
    main()
