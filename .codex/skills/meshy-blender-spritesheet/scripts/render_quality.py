"""Shared, explicit Cycles quality; importable by the planner without Blender.

Quality does not select lighting, camera, materials or an artistic view transform.
The conversational final/ultra choice belongs to the skill, never blocking stdin.
"""
from __future__ import annotations

import math
import struct
from pathlib import Path


PROFILES = {
    "smoke": {"samples": 16, "supersampling": 1, "use_denoising": True},
    "final": {"samples": 1024, "noise_threshold": 0.01, "min_samples": 64,
              "supersampling": 1, "max_bounces": 12, "diffuse_bounces": 4,
              "glossy_bounces": 8, "transmission_bounces": 12,
              "transparent_bounces": 16, "volume_bounces": 2,
              "clamp_direct": 0.0, "clamp_indirect": 0.0, "filter_glossy": 0.0,
              "use_denoising": True},
    "ultra": {"samples": 4096, "noise_threshold": 0.003, "min_samples": 128,
              "supersampling": 2, "max_bounces": 16, "diffuse_bounces": 8,
              "glossy_bounces": 8, "transmission_bounces": 16,
              "transparent_bounces": 32, "volume_bounces": 4,
              "clamp_direct": 0.0, "clamp_indirect": 0.0, "filter_glossy": 0.0,
              "use_denoising": True},
}
CYCLES_FIELDS = {
    "samples": "samples", "noise_threshold": "adaptive_threshold",
    "min_samples": "adaptive_min_samples", "max_bounces": "max_bounces",
    "diffuse_bounces": "diffuse_bounces", "glossy_bounces": "glossy_bounces",
    "transmission_bounces": "transmission_bounces",
    "transparent_bounces": "transparent_max_bounces", "volume_bounces": "volume_bounces",
    "clamp_direct": "sample_clamp_direct", "clamp_indirect": "sample_clamp_indirect",
    "filter_glossy": "blur_glossy", "use_denoising": "use_denoising",
}
INTEGER_FIELDS = {"samples", "min_samples", "supersampling", "max_bounces",
                  "diffuse_bounces", "glossy_bounces", "transmission_bounces",
                  "transparent_bounces", "volume_bounces"}
OPTION_FIELDS = tuple(CYCLES_FIELDS) + ("supersampling",)


def add_quality_arguments(parser, *, default=None):
    parser.add_argument("--quality", choices=tuple(PROFILES), default=default,
                        help="Explicit render quality; final and ultra use Cycles. See render-quality.md.")
    for name in OPTION_FIELDS:
        if name == "use_denoising":
            continue
        parser.add_argument("--" + name.replace("_", "-"),
                            type=int if name in INTEGER_FIELDS else float, default=None,
                            help="Override the selected quality profile's " + name.replace("_", " ") + ".")
    parser.add_argument("--denoise", dest="use_denoising", action="store_true", default=None)
    parser.add_argument("--no-denoise", dest="use_denoising", action="store_false",
                        help="Bypass scene and compositor denoising.")


def resolve_quality(options, *, legacy_samples=64, default_quality=None):
    """Only explicit non-None options override a profile; legacy omission is stable."""
    options = vars(options) if not isinstance(options, dict) else options
    quality = options.get("quality") or default_quality
    if quality is not None and quality not in PROFILES:
        raise ValueError(f"Unknown render quality: {quality}")
    values = dict(PROFILES[quality]) if quality else {
        "samples": legacy_samples, "supersampling": 1, "use_denoising": True}
    overrides = {key: options[key] for key in OPTION_FIELDS if options.get(key) is not None}
    values.update(overrides)
    for key, value in values.items():
        if key == "use_denoising":
            if not isinstance(value, bool):
                raise ValueError("use_denoising must be a boolean")
            continue
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{key} must be a finite number")
        if key in INTEGER_FIELDS and not isinstance(value, int):
            raise ValueError(f"{key} must be an integer")
        if value < (1 if key in {"samples", "supersampling"} else 0):
            raise ValueError(f"Invalid {key}: {value}")
    if values["supersampling"] not in (1, 2):
        raise ValueError("supersampling must be 1 or 2")
    if values.get("noise_threshold", 0) > 1:
        raise ValueError("noise_threshold must be between 0 and 1")
    if overrides.get("min_samples", 0) > values["samples"]:
        raise ValueError("Explicit min_samples cannot exceed samples")
    if "min_samples" in values:
        values["min_samples"] = min(values["min_samples"], values["samples"])
    if (quality in ("final", "ultra") or values["supersampling"] > 1) and options.get("engine") not in (None, "cycles"):
        raise ValueError("final, ultra and supersampling require the Cycles engine")
    return {"profile": quality or "legacy", "settings": values, "overrides": overrides}


def append_quality_flags(command, section):
    """Keep JSON-to-CLI conversion shared with profile validation."""
    resolve_quality(section)
    for key in ("quality",) + OPTION_FIELDS:
        value = section.get(key)
        if value is None:
            continue
        if key == "use_denoising":
            command.append("--denoise" if value else "--no-denoise")
        else:
            command.extend(["--" + key.replace("_", "-"), str(value)])


def compositor_tree(scene):
    return getattr(scene, "compositing_node_group", None) or getattr(scene, "node_tree", None)


def _configure_denoising(scene, enabled, high_quality):
    tree = compositor_tree(scene)
    nodes = [n for n in tree.nodes if n.bl_idname == "CompositorNodeDenoise"] if tree else []
    compositor_layers = set()
    for node in nodes:
        node.mute = not enabled
        if high_quality:
            # Blender 5.3 exposes these controls as menu sockets, not RNA properties.
            for name, value in (("HDR", True), ("Prefilter", "Accurate"), ("Quality", "High")):
                if name in node.inputs:
                    node.inputs[name].default_value = value
        for link in node.inputs["Image"].links:
            if link.from_node.bl_idname == "CompositorNodeRLayers":
                if link.from_node.scene not in (None, scene):
                    raise ValueError("Quality setup requires denoised render layers from the active scene")
                compositor_layers.add(link.from_node.layer)
    if high_quality:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
        scene.cycles.denoising_prefilter = "ACCURATE"
        scene.cycles.denoising_quality = "HIGH"
        # CPU OIDN also works on the GTX 1080; rendering remains GPU-only.
        # The existing resource policy bounds this CPU post-processing work.
        scene.cycles.denoising_use_gpu = False
    scene.cycles.use_denoising = enabled
    for layer in scene.view_layers:
        if high_quality or not enabled or layer.name in compositor_layers:
            layer.cycles.use_denoising = enabled and layer.name not in compositor_layers
        if layer.name in compositor_layers:
            layer.cycles.denoising_store_passes = enabled
    return {"enabled": enabled, "scene_denoiser": scene.cycles.denoiser,
            "cycles_oidn_device": "CPU" if high_quality else "inherited",
            "compositor_device": getattr(scene.render, "compositor_device", "CPU"),
            "quality": scene.cycles.denoising_quality,
            "prefilter": scene.cycles.denoising_prefilter,
            "input_passes": scene.cycles.denoising_input_passes,
            "compositor_nodes": [n.name for n in nodes],
            "compositor_settings": [{"name": n.name, "muted": n.mute,
                                     "prefilter": n.inputs["Prefilter"].default_value,
                                     "quality": n.inputs["Quality"].default_value,
                                     "albedo_linked": n.inputs["Albedo"].is_linked,
                                     "normal_linked": n.inputs["Normal"].is_linked} for n in nodes],
            "compositor_layers": sorted(compositor_layers)}


def _remove_reduction_nodes(tree):
    # setup_scene can run repeatedly during auto-fitting. Reconnect before replacing.
    for node in list(tree.nodes):
        if not node.get("esir_quality_reduction"):
            continue
        sources = [link.from_socket for link in node.inputs["Image"].links]
        targets = [link.to_socket for link in node.outputs["Image"].links]
        tree.nodes.remove(node)
        if sources:
            for target in targets:
                tree.links.new(sources[0], target)


def configure_reduction(scene, width, height, factor):
    """Downsample after denoising, before native-pixel glare/alpha operations.

Blender render-layer color buffers are scene-linear and premultiplied. No PNG
round trip, straight-alpha resize or display transform is involved here.
"""
    import bpy
    tree = compositor_tree(scene)
    if tree:
        _remove_reduction_nodes(tree)
    if factor == 1:
        return []
    if tree is None:
        tree = bpy.data.node_groups.new("ESIR Quality Composite", "CompositorNodeTree")
        scene.compositing_node_group = tree
        tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        output = tree.nodes.new("NodeGroupOutput")
        layer = tree.nodes.new("CompositorNodeRLayers")
        layer.layer = scene.view_layers[0].name
        tree.links.new(layer.outputs["Image"], output.inputs["Image"])
    scene.render.use_compositing = True
    reductions = {}
    for link in list(tree.links):
        source = link.from_node
        if source.bl_idname not in ("CompositorNodeRLayers", "CompositorNodeDenoise"):
            continue
        if link.to_node.bl_idname == "CompositorNodeDenoise":
            continue  # Denoise with original-resolution albedo and normals first.
        key = (source.name, link.from_socket.identifier)
        scale = reductions.get(key)
        if scale is None:
            scale = tree.nodes.new("CompositorNodeScale")
            scale.name = "ESIR Quality Reduce " + source.name + " " + link.from_socket.name
            scale["esir_quality_reduction"] = True
            scale.inputs["Type"].default_value = "Absolute"
            scale.inputs["X"].default_value = width
            scale.inputs["Y"].default_value = height
            scale.inputs["Interpolation"].default_value = "Bicubic"
            tree.links.new(link.from_socket, scale.inputs["Image"])
            reductions[key] = scale
        target = link.to_socket
        tree.links.remove(link)
        tree.links.new(scale.outputs["Image"], target)
    if not reductions:
        raise ValueError("Supersampling requires a render-layer compositor output path")
    return [n.name for n in reductions.values()]


def configure_quality(args, scene, width, height):
    import bpy
    report = getattr(args, "quality_settings", None) or resolve_quality(args)
    settings = report["settings"]
    high = report["profile"] in ("final", "ultra")
    if scene.render.engine != "CYCLES" and (high or settings["supersampling"] != 1):
        raise ValueError("Final profiles and supersampling require Cycles")
    if scene.render.engine == "CYCLES":
        for key, attr in CYCLES_FIELDS.items():
            if key in settings:
                setattr(scene.cycles, attr, settings[key])
        if "noise_threshold" in settings:
            scene.cycles.use_adaptive_sampling = True
        if high:
            scene.cycles.use_light_tree = True
            scene.cycles.use_fast_gi = False
            scene.cycles.time_limit = 0
            scene.render.use_simplify = False
            for layer in scene.view_layers:
                layer.samples = 0
        denoising = _configure_denoising(scene, settings["use_denoising"], high)
    else:
        denoising = {"enabled": False, "reason": "legacy EEVEE render"}
    factor = settings["supersampling"]
    scene.render.resolution_x = width * factor
    scene.render.resolution_y = height * factor
    scene.render.resolution_percentage = 100
    if high:
        scene.render.image_settings.color_depth = "16"
        tree = compositor_tree(scene)
        for node in tree.nodes if tree else []:
            if node.bl_idname == "CompositorNodeOutputFile" and node.format.file_format == "PNG":
                node.format.color_depth = "16"
    reduction = configure_reduction(scene, width, height, factor)
    return {**report, "blender_version": bpy.app.version_string,
            "output_dimensions": [width, height], "internal_dimensions": [width * factor, height * factor],
            "denoising": denoising, "reduction_nodes": reduction,
            "layers": [{"name": l.name, "samples": l.samples,
                        "denoising": l.cycles.use_denoising} for l in scene.view_layers],
            "actual_cycles": {attr: getattr(scene.cycles, attr) for attr in CYCLES_FIELDS.values()},
            "light_tree": scene.cycles.use_light_tree, "fast_gi": scene.cycles.use_fast_gi,
            "caustics_reflective": scene.cycles.caustics_reflective,
            "caustics_refractive": scene.cycles.caustics_refractive,
            "view_transform": scene.view_settings.view_transform,
            "seed": scene.cycles.seed, "animated_seed": scene.cycles.use_animated_seed}


def pack_display_frames(frame_paths, output_sheet, columns, rows, padding=0):
    """Copy encoded channel data and color metadata; never reinterpret PNG alpha."""
    from png_frames import pack_frames
    return pack_frames(frame_paths, output_sheet, columns, rows, padding)


def render_still(args, frame_path):
    """Save the compositor's reduced image, not the internal Render Result canvas."""
    import bpy
    scene = bpy.context.scene
    scene.render.filepath = str(frame_path)
    if args.render_quality["settings"]["supersampling"] == 1:
        bpy.ops.render.render(write_still=True)
        check_frame_dimensions(frame_path, args.render_quality["output_dimensions"])
        return
    tree = compositor_tree(scene)
    output = tree.nodes.get("ESIR Quality Frame Output")
    if output is None:
        groups = [n for n in tree.nodes if n.bl_idname == "NodeGroupOutput" and n.is_active_output]
        if len(groups) != 1 or not groups[0].inputs["Image"].is_linked:
            raise ValueError("Expected one connected compositor Image output")
        source = groups[0].inputs["Image"].links[0].from_socket
        output = tree.nodes.new("CompositorNodeOutputFile")
        output.name = "ESIR Quality Frame Output"
        output.file_output_items.new("RGBA", "")
        tree.links.new(source, output.inputs[0])
    path = Path(frame_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    output.directory = str(path.parent)
    output.file_name = path.stem
    output.format.media_type = "IMAGE"
    output.format.file_format = "PNG"
    output.format.color_mode = "RGBA"
    output.format.color_depth = scene.render.image_settings.color_depth
    output.save_as_render = True
    if "FINISHED" not in bpy.ops.render.render(write_still=False) or not path.is_file():
        raise RuntimeError(f"Compositor did not produce expected reduced frame: {path}")
    check_frame_dimensions(path, args.render_quality["output_dimensions"])


def check_frame_dimensions(path, expected):
    with Path(path).open("rb") as stream:
        header = stream.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n" or list(struct.unpack(">II", header[16:24])) != list(expected):
        raise ValueError(f"Rendered frame dimensions differ from delivered dimensions {expected}: {path}")
