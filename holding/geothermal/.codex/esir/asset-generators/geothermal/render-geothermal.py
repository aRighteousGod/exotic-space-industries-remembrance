"""Render prepared geothermal assets through the repository Factorio preset.

The feature wrapper preserves mechanical hierarchies and evaluates centered
camera bounds over every animated pose. The shared camera, lighting, compositor,
shadow passes and export layout remain owned by the preset renderer.
"""
import importlib.util
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[4]
GENERATOR_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
options = argparse.ArgumentParser(add_help=False)
options.add_argument("--asset-role",choices=("full","base","motion","free-motion"),default="full")
options.add_argument("--dependencies",type=Path)
options.add_argument("--frame-journal",action="store_true",help="Record each complete frame; resume only identical bound inputs")
argument_start = sys.argv.index("--")+1
role_args,shared_args = options.parse_known_args(sys.argv[argument_start:])
sys.argv = sys.argv[:argument_start]+shared_args
path = ROOT / ".codex/skills/meshy-blender-spritesheet/scripts/render_factorio_preset.py"
spec = importlib.util.spec_from_file_location("geothermal_factorio_preset", path)
preset = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preset)
original_import = preset.import_model
original_place = preset.place_imported_objects
original_preflight = preset.preflight_report
original_camera_bounds = preset.camera_plane_bounds
original_mesh_objects = preset.mesh_objects
original_bounds_for = preset.bounds_for
original_write_manifest = preset.write_manifest
original_render_animation = preset.render_animation
native_ports = []
native_ground_meshes = []
render_region = None
active_scene_record = None


def layer_collection(root,name):
    if root.name==name:
        return root
    for child in root.children:
        found=layer_collection(child,name)
        if found:
            return found
    return None


def fit_native_ports(scene):
    for obj,vertices,inner,outer,args in native_ports:
        angle = -math.radians(args.initial_angle)-((scene.frame_current-1)//args.animation_frames)*math.tau/args.directions
        rotation = Matrix.Rotation(angle,4,"Z")
        end = rotation@outer
        displacement = end.y*(math.sqrt(2)-1)
        axis = outer-inner
        for vertex,rest in zip(obj.data.vertices,vertices):
            weight = min(1,max(0,(rest-inner).dot(axis)/axis.length_squared))
            position = rotation@rest
            position.y += displacement*weight
            vertex.co = position
        obj.data.update()
    for obj,vertices,args in native_ground_meshes:
        angle = -math.radians(args.initial_angle)-((scene.frame_current-1)//args.animation_frames)*math.tau/args.directions
        rotation = Matrix.Rotation(angle,4,"Z")
        for vertex,rest in zip(obj.data.vertices,vertices):
            position = rotation@rest
            # Ground plates occupy Factorio's square tile grid in every facing.
            # This opt-in affects the plate only, never vessels or native fittings.
            position.y *= math.sqrt(2)
            vertex.co = position
        obj.data.update()


def import_model(source):
    if source.suffix.lower() != ".blend":
        return original_import(source)
    with bpy.data.libraries.load(str(source), link=False) as (library, requested):
        requested.objects = [name for name in library.objects if name.startswith("geo_")]
    objects = [obj for obj in requested.objects if obj]
    for obj in objects:
        if obj.name in ("geo_fluid_inlet","geo_inlet_collar") or obj.name.startswith("geo_port_"):
            assert "geo_port_inner" in obj and "geo_port_outer" in obj, \
                "Prepared inlet lacks native-grid bounds. Rebuild it with the current preparation script."
    for obj in objects:
        bpy.context.scene.collection.objects.link(obj)
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    return objects


def place_objects(objects, args, slope_parent=None):
    parents = {obj: obj.parent for obj in objects}
    local_matrices = {obj: obj.matrix_basis.copy() for obj in objects}
    parent_inverses = {obj: obj.matrix_parent_inverse.copy() for obj in objects}
    port_vertices = {obj:[obj.matrix_world@vertex.co for vertex in obj.data.vertices]
        for obj in objects if obj.type=="MESH" and "geo_port_inner" in obj}
    ground_vertices = {obj:[obj.matrix_world@vertex.co for vertex in obj.data.vertices]
        for obj in objects if obj.type=="MESH" and obj.get("geo_native_ground_plane")}
    assert not set(port_vertices).intersection(ground_vertices), "A ground plate cannot also be a deformed pipe"
    original_place(objects, args, slope_parent)
    for obj in objects:
        if parents[obj] in parents:
            obj.parent = parents[obj]
            obj.matrix_parent_inverse = parent_inverses[obj]
        else:
            obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.matrix_basis = local_matrices[obj]
        if obj in port_vertices:
            obj.parent = None
            obj.matrix_world = Matrix.Identity(4)
            native_ports.append((obj,port_vertices[obj],Vector(obj["geo_port_inner"]),Vector(obj["geo_port_outer"]),args))
        elif obj in ground_vertices:
            obj.parent = None
            obj.matrix_world = Matrix.Identity(4)
            native_ground_meshes.append((obj,ground_vertices[obj],args))
        if obj.name.startswith("geo_glow_") and hasattr(obj, "lightgroup"):
            obj.lightgroup = "Lights"
        ancestor = obj
        moving = False
        while ancestor and ancestor in parents:
            moving = moving or ancestor.name.startswith(("geo_motion_","geo_glow_"))
            ancestor = parents[ancestor]
        if role_args.asset_role=="base" and moving:
            obj.hide_render = True
        elif role_args.asset_role=="motion" and not moving:
            # Match the existing ESIR isolated-part rendering pattern. Fixed
            # geometry occludes the moving pass without being drawn a second time.
            obj.is_holdout = True
            obj.visible_shadow = False
        elif role_args.asset_role=="free-motion" and not moving:
            # Independent turret aiming must not bake a co-rotating fixed-base
            # holdout into the head. Verify composition against every base facing.
            obj.hide_render = True
    if native_ports or native_ground_meshes:
        bpy.app.handlers.frame_change_pre.append(fit_native_ports)
        fit_native_ports(bpy.context.scene)
    ownership_masks=[obj for obj in objects if obj.get("geo_ownership_mask")]
    if ownership_masks:
        for obj in ownership_masks:
            preset.unlink_from_all(obj)
            preset.link_to_collection(obj,"Colored")
        # Match the water-turret mask contract. Neutral trim receives its own
        # occluded pass and stays indirect-only in the body and shadow layers.
        for layer in bpy.context.scene.view_layers:
            colored=layer_collection(layer.layer_collection,"Colored")
            if colored and layer.name in ("Object","Shadow"):
                optional=all(obj.get("geo_optional_overlay") for obj in ownership_masks)
                colored.exclude=optional
                colored.holdout=False
                colored.indirect_only=not optional
    bpy.context.view_layer.update()


def centered_camera_bounds(objects, camera):
    objects = render_mesh_objects(objects)
    if camera and any('geo_pointcloud_bounds' in obj for obj in objects):
        inverse = camera.matrix_world.inverted()
        points = [inverse @ (obj.matrix_world @ corner)
                  for obj in objects for corner in presentation_corners(obj)]
        bounds = None
        if points:
            bounds = {'min_x': min(p.x for p in points), 'max_x': max(p.x for p in points),
                      'min_y': min(p.y for p in points), 'max_y': max(p.y for p in points)}
            bounds['width'] = bounds['max_x'] - bounds['min_x']
            bounds['height'] = bounds['max_y'] - bounds['min_y']
    else:
        bounds = original_camera_bounds(objects, camera)
    if bounds:
        # A ground-origin tower can fit in the total width/height while extending
        # beyond the centered frame. Both signed edges must fit independently.
        bounds["extent"] = 2*max(abs(bounds[key]) for key in ("min_x","max_x","min_y","max_y"))
    return bounds


def render_mesh_objects(objects):
    dependencies = [obj for obj in objects if obj.get('geo_render_dependency')]
    assert all(obj.hide_render for obj in dependencies), 'Declared dependency became visible'
    return original_mesh_objects([obj for obj in objects if not obj.get('geo_render_dependency')])


def presentation_corners(obj):
    # Native point-cloud modifiers have an empty evaluated bound_box. The
    # exporter supplies conservative local point bounds including particle radii.
    if 'geo_pointcloud_bounds' in obj:
        low, high = obj['geo_pointcloud_bounds']
        return [Vector((x, y, z)) for x in (low[0], high[0])
                for y in (low[1], high[1]) for z in (low[2], high[2])]
    return [Vector(corner) for corner in obj.bound_box]


def presentation_bounds(objects):
    objects = render_mesh_objects(objects)
    if not any('geo_pointcloud_bounds' in obj for obj in objects):
        return original_bounds_for(objects)
    points = [obj.matrix_world @ corner for obj in objects for corner in presentation_corners(obj)]
    return (Vector(tuple(min(point[axis] for point in points) for axis in range(3))),
            Vector(tuple(max(point[axis] for point in points) for axis in range(3))))


def preflight(args, selected_passes, imported, scene_record):
    global active_scene_record
    active_scene_record = scene_record
    scene = bpy.context.scene
    previous = scene.frame_current
    reports = []
    try:
        for frame in range(1, args.frames+1):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            report = original_preflight(args, selected_passes=selected_passes,
                imported=imported, scene_record=scene_record)
            reports.append(report)
    finally:
        scene.frame_set(previous)
        bpy.context.view_layer.update()
    result = max(reports, key=lambda report: report["framing"]["minimum_ortho_scale"])
    result["framing_checked_poses"] = args.frames
    result["failed_pose_count"] = sum(not report["passed"] for report in reports)
    result["passed"] = all(report["passed"] for report in reports)
    return result


def write_manifest(path, payload):
    # Shared quality resolution owns overrides, including repeated framing setup.
    payload["geothermal_transparent_bounces"]=bpy.context.scene.cycles.transparent_max_bounces
    payload["geothermal_asset_role"] = role_args.asset_role
    payload["geothermal_native_ports"] = [obj.name for obj,_,_,_,_ in native_ports]
    payload["geothermal_native_ground_meshes"] = [obj.name for obj,_,_ in native_ground_meshes]
    payload["geothermal_render_region"] = render_region
    payload['geothermal_hidden_dependencies'] = [obj.name for obj in bpy.data.objects
                                                  if obj.get('geo_render_dependency')]
    payload['geothermal_pointcloud_bounds'] = {obj.name: [list(row) for row in obj['geo_pointcloud_bounds']]
        for obj in bpy.data.objects if 'geo_pointcloud_bounds' in obj}
    payload["geothermal_render_generator_sha256"] = GENERATOR_SHA256
    source=Path(payload["source"])
    if source.is_file():
        payload["geothermal_source_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    if role_args.dependencies:
        payload["dependency_sha256"] = hashlib.sha256(role_args.dependencies.read_bytes()).hexdigest()
    original_write_manifest(path, payload)


def render_animation(output_dir):
    global render_region
    scene = bpy.context.scene
    if role_args.asset_role=="motion":
        objects = [obj for obj in scene.objects if obj.type=="MESH"
            and obj.name.startswith("geo_") and not obj.is_holdout and not obj.hide_render]
        light_rays = [obj.matrix_world.to_quaternion()@Vector((0,0,-1))
            for obj in scene.objects if obj.type=="LIGHT" and obj.data.type=="SUN"]
        inverse = scene.camera.matrix_world.inverted()
        points = []
        for frame in range(scene.frame_start,scene.frame_end+1):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            for obj in objects:
                for corner in obj.bound_box:
                    world = obj.matrix_world@Vector(corner)
                    points.append(inverse@world)
                    for ray in light_rays:
                        if ray.z < -0.01:
                            points.append(inverse@(world-ray*(max(0,world.z)/ray.z)))
        assert points, "A motion render requires visible mechanical components"
        scale = scene.camera.data.ortho_scale
        padding = 0.5
        render_region = [
            max(0,0.5+(min(point.x for point in points)-padding)/scale),
            max(0,0.5+(min(point.y for point in points)-padding)/scale),
            min(1,0.5+(max(point.x for point in points)+padding)/scale),
            min(1,0.5+(max(point.y for point in points)+padding)/scale),
        ]
        scene.render.use_border = True
        scene.render.use_crop_to_border = False
        scene.render.border_min_x,scene.render.border_min_y,scene.render.border_max_x,scene.render.border_max_y = render_region
        scene.frame_set(scene.frame_start)
    if not role_args.frame_journal:
        original_render_animation(output_dir)
        return
    if role_args.asset_role not in ('base','free-motion'):
        raise ValueError('Frame recovery is qualified only for static purge chassis/head views')
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from purge_render_journal import FrameJournal, digest
    from png_frames import read_frame
    def argument(name):
        return shared_args[shared_args.index(name)+1]
    files = [Path(argument('--input')),Path(argument('--preset-blend')),Path(__file__),path,
             Path(__file__).with_name('purge_render_journal.py')]
    files += [path.with_name(name) for name in ('render_quality.py','render_resources.py','png_frames.py')]
    contract = {'argv':shared_args,'role':role_args.asset_role,'blender':bpy.app.version_string,
                'blender_build':bpy.app.build_hash.decode('ascii'),
                'bindings':{str(p):digest(p) for p in files},
                'camera_ortho':scene.camera.data.ortho_scale,
                'resolution':[scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage]}
    folders = [preset.PASS_DEFS[key]['folder'] for key in argument('--passes').split(',')]
    start,end = scene.frame_start,scene.frame_end
    original_frame,original_subframe = scene.frame_current,scene.frame_subframe
    overwrite = scene.render.use_overwrite
    journal = FrameJournal(output_dir,contract,folders,range(start,end+1))
    def inspect_png(file):
        pixels,depth,_ = read_frame(file)
        if [pixels.shape[1],pixels.shape[0]] != active_scene_record['render_quality']['output_dimensions'] or depth != int(scene.render.image_settings.color_depth):
            raise ValueError('Rendered PNG dimensions/depth differ from resolved output settings: '+str(file))
        return {'width':pixels.shape[1],'height':pixels.shape[0],'depth':depth}
    try:
        scene.render.use_overwrite = True
        for frame in journal.pending():
            scene.frame_start = scene.frame_end = frame
            scene.frame_set(frame)
            if 'FINISHED' not in bpy.ops.render.render(animation=True):
                raise RuntimeError('Render was cancelled; frame remains uncommitted')
            journal.complete(frame,inspect_png)
            print(json.dumps({'completed_frame':frame,'remaining':len(journal.pending())}),flush=True)
    finally:
        scene.frame_start,scene.frame_end = start,end
        scene.frame_set(original_frame,subframe=original_subframe)
        scene.render.use_overwrite = overwrite


preset.import_model = import_model
preset.place_imported_objects = place_objects
preset.camera_plane_bounds = centered_camera_bounds
preset.mesh_objects = render_mesh_objects
preset.bounds_for = presentation_bounds
preset.preflight_report = preflight
preset.write_manifest = write_manifest
preset.render_animation = render_animation
preset.main()
