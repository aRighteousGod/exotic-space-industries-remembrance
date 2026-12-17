"""Render strips of twelve isolated orthographic poses through Blender Cycles.

Blender --background factorioRenderingPreset_v4.blend --factory-startup (put
factory-startup before the blend path) --python-exit-code 1 --python render.py
-- --native PATH --out PATH --quality final --revision 1 [--variant NAME].
"""
import argparse
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(REPO / ".codex/skills/meshy-blender-spritesheet/scripts")]
import photosphere
import render_quality
import render_resources

NAMES = ("captive-sun", "eclipse-engine", "shear-star", "fractured-helios")
PITCH = 4.5
CORE_PIXELS = 128/PITCH


def linear(rgb):
    return np.where(rgb <= .04045, rgb/12.92, ((rgb+.055)/1.055)**2.4)


def mesh_object(scene, name, verts, faces, rgb, material):
    mesh = bpy.data.meshes.new(name)
    verts = np.ascontiguousarray(verts, dtype=np.float32)
    faces = np.ascontiguousarray(faces, dtype=np.int32)
    mesh.vertices.add(len(verts))
    mesh.vertices.foreach_set("co", verts.ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set("vertex_index", faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(0,faces.size,faces.shape[1],dtype=np.int32))
    mesh.update(calc_edges=True)
    rgba = np.ones((len(verts),4),dtype=np.float32)
    rgba[:,:3] = linear(np.clip(rgb,0,1))
    colors = mesh.color_attributes.new(name="Emission",type="FLOAT_COLOR",domain="POINT")
    colors.data.foreach_set("color",rgba.ravel())
    obj = bpy.data.objects.new(name,mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(material)
    return obj


class Corona:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.colors = []
        self.light_points = []

    def strip(self, pos, widths, color):
        delta = np.gradient(pos[:,:2],axis=0)
        perp = np.column_stack([-delta[:,1],delta[:,0]])
        perp /= np.maximum(np.linalg.norm(perp,axis=1)[:,None],1e-8)
        offset = np.column_stack([perp*widths[:,None],np.zeros(len(pos))])
        first = len(self.vertices)
        self.vertices.extend(np.stack([pos+offset,pos-offset],axis=1).reshape(-1,3))
        self.colors.extend(np.repeat(color,2,axis=0))
        for j in range(first,first+2*(len(pos)-1),2):
            self.faces.extend([(j,j+1,j+2),(j+2,j+1,j+3)])

    def bead(self, p, radius, tint, ellipse=1.0):
        first = len(self.vertices)
        self.vertices.append(p + [0,0,.003])
        self.colors.append(np.minimum(1,tint*1.20))
        for j in range(8):
            a = math.tau*j/8
            self.vertices.append(p + [radius*math.cos(a)*ellipse,radius*math.sin(a),0])
            self.colors.append(tint*.81)
            self.faces.append((first,first+1+j,first+1+(j+1)%8))


def corona(folder, tick, kind, revision):
    geo = Corona()
    with np.load(folder / "poses" / f"{tick:03}.npz",allow_pickle=False) as pose:
        palette = np.array([[255,160,58],[255,109,64],[255,76,107],
                            [255,160,242],[222,96,250],[174,91,255]])/255.
        if kind=="eclipse-engine":
            palette[:3] = np.array([[255,113,181],[246,74,180],[241,101,222]])/255.
        elif kind=="fractured-helios":
            palette[:3] = np.array([[255,174,107],[255,115,111],[255,83,158]])/255.
        if revision>=2:
            extra_palette = {"captive-sun":[[255,239,171],[255,123,212],[201,98,254]],
                             "eclipse-engine":[[255,146,210],[223,87,190],[255,201,217]],
                             "shear-star":[[255,232,135],[255,190,105],[226,90,239]],
                             "fractured-helios":[[255,178,103],[255,227,152],[255,128,128]]}
            palette=np.concatenate([palette,np.array(extra_palette[kind])/255.])
        points = pose["points"]
        for row in pose["ranges"]:
            first, count = int(row["firstPoint"]), int(row["pointCount"])
            if first<0 or count<2:
                continue
            role = int(row["sourceId"])-1
            assert 0 <= role < len(palette)
            trail = points[first:first+count,:3].astype(float)
            # NX first publishes the point emitter origin. The simulated
            # corona starts at the photosphere; discard that birth-only stub.
            trail = trail[np.linalg.norm(trail,axis=1)>.72]
            if len(trail)<2:
                continue
            t = np.linspace(0,1,len(trail))
            width = (.021 if role<3 else .018)*(0.27+.73*t)
            if role>=6:
                base_width = {"captive-sun":.036,"eclipse-engine":.032,
                              "shear-star":.057,"fractured-helios":.034}[kind]
                width = base_width*(.18+.82*t)*(1.0 if role==6 else .66)
            rgb = palette[role][None,:]*(.63+.37*t[:,None])
            geo.strip(trail,width,rgb)
        for role in range(len(palette)):
            p = pose[f"POSITION_{role}"][:,:3]
            age = pose[f"TIME_{role}"].ravel()*60
            lifetime = 26 if role<3 else 18
            if role>=6:
                lifetime = 18 if kind=="fractured-helios" else 24
                if kind=="eclipse-engine" and role==6:
                    geo.light_points=p
            for point, t in zip(p,age/lifetime):
                visibility = np.sin(np.pi*np.clip(t,.01,.99))**.6
                radius = (.040 if role==0 else .030 if role<3 else .034)*visibility
                ellipse=1.15
                tint = palette[role]
                if revision>=2 and 3<=role<6:
                    # At half scale fine purple dust can disappear. Give each
                    # true escaping particle a short hot phase before it cools.
                    radius=(.059 if role==3 else .047)*visibility
                    hot=.55*(1-min(1.0,abs(t-.4)*2.4))
                    tint=(1-hot)*tint+hot*np.array([1.,.73,.69])
                if role>=6:
                    if kind in ("captive-sun","shear-star") and role>6 and t<.50:
                        continue
                    peak = {"captive-sun":.122,"eclipse-engine":.048,
                            "shear-star":.122,"fractured-helios":.084}[kind]
                    radius=peak*(1 if role==6 else .77 if role==7 else .56)*visibility
                    if kind=="shear-star" and role==6:
                        ellipse=1+.83*np.exp(-((t-.54)/.20)**2)
                geo.bead(point.astype(float),radius,tint,ellipse)
    return geo


def material():
    mat = bpy.data.materials.new("Self-luminous plasma")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    color = nodes.new("ShaderNodeVertexColor")
    color.layer_name = "Emission"
    emission = nodes.new("ShaderNodeEmission")
    out = nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(color.outputs["Color"],emission.inputs["Color"])
    mat.node_tree.links.new(emission.outputs[0],out.inputs["Surface"])
    return mat


def camera_scene(name):
    template = bpy.context.scene.camera
    if not template or template.data.type!="ORTHO":
        raise RuntimeError("Load the ESIR Factorio orthographic preset before render.py")
    basis = template.matrix_world.to_quaternion()
    scene = bpy.data.scenes.new(name)
    bpy.context.window.scene = scene
    cam = bpy.data.objects.new("Factorio orthographic camera",template.data.copy())
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.rotation_euler = basis.to_euler()
    from mathutils import Vector
    cam.location = basis @ Vector((0,0,20))
    cam.data.shift_x = cam.data.shift_y = 0
    scene.render.film_transparent = True
    scene.render.engine = "CYCLES"
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.fps = 60
    return scene, basis.to_matrix().to_4x4()


def pose_objects(scene, transform, surf, name, tick, revision, native, material, offset=0):
    detail = corona(native,tick,name,revision)
    verts, faces, rgb = photosphere.body(surf,name,tick,revision,detail.light_points)
    verts[:,0] += offset
    body = mesh_object(scene,f"{name} surface {tick}",verts,faces,rgb,material)
    verts = np.asarray(detail.vertices)
    verts[:,0] += offset
    sparks = mesh_object(scene,f"{name} NeXus tracks {tick}",verts,detail.faces,detail.colors,material)
    for obj in (body,sparks):
        obj.matrix_world = transform
    return body,sparks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--native",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--revision",type=int,choices=[1,2],required=True)
    parser.add_argument("--variant",choices=NAMES,action="append")
    render_quality.add_quality_arguments(parser)
    render_resources.add_resource_arguments(parser)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    if args.quality != "final":
        raise ValueError("This batch was selected for Regular Final")
    if not (args.native/"complete.json").is_file():
        raise ValueError("Native batch must complete before starting GPU rendering")
    preset = bpy.data.filepath
    scene, transform = camera_scene("Plasma flight artwork")
    resource = render_resources.configure_render_resources(args,scene)
    assert resource["cycles_device"]["scene_device"]=="GPU"
    surf = photosphere.sphere_grid()
    mat = material()
    for name in args.variant or NAMES:
        folder = args.out/name
        folder.mkdir(parents=True,exist_ok=True)
        native = args.native/name
        receipt = json.loads((native/"simulation/job.json").read_text())
        assert receipt["state"]=="complete" and receipt["resources_restored"]
        log = {"variant":name,"revision":args.revision,"native":str(native.resolve()),
               "preset":preset,"resources":resource,"strips":[]}
        for start in range(0,97,12):
            length = min(12,97-start)
            path = folder/f"strip-{start:03}.png"
            objects = []
            for local in range(length):
                tick = start+local
                offset = (local-(length-1)/2)*PITCH
                objects.extend(pose_objects(scene,transform,surf,name,tick,args.revision,native,mat,offset))
            scene.camera.data.ortho_scale = PITCH*length
            args.render_quality = render_quality.configure_quality(args,scene,128*length,128)
            began = time.monotonic()
            render_quality.render_still(args,path)
            log["strips"].append({"first":start,"frames":length,"seconds":time.monotonic()-began,
                                  "sha256":hashlib.sha256(path.read_bytes()).hexdigest()})
            log["quality"] = args.render_quality
            (folder/"render.json").write_text(json.dumps(log,indent=2))
            for obj in objects:
                data = obj.data
                bpy.data.objects.remove(obj,do_unlink=True)
                bpy.data.meshes.remove(data)


if __name__=="__main__":
    main()
