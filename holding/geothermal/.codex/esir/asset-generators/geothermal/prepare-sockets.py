"""Build the procedural geothermal fallback socket kit; no paid generation.

One tile-local native connection sits at (0,0), facing north. The aperture is
at its north edge, with no projection correction or stretched pipe geometry.
Native captures calibrate these dimensions before any shipping use.
"""
import json
import math
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model_parts as parts
from geometry_review import inventory

families = {
    "steel": ((0.19,0.22,0.23),(0.36,0.27,0.13)),
    "insulated": ((0.16,0.19,0.20),(0.62,0.59,0.49)),
    "containment": ((0.08,0.10,0.13),(0.52,0.47,0.40)),
}
for family, colors in families.items():
    for variant in ("straight", "downturn"):
        for state in ("normal", "frozen"):
            bpy.ops.wm.read_factory_settings(use_empty=True)
            bpy.context.preferences.filepaths.save_version=0
            steel=parts.material("Socket steel", colors[0], 0.35, 0.65)
            collar=parts.material("Socket insulation", colors[1], 0.1, 0.8)
            dark=parts.material("Socket aperture", (0.025,0.028,0.032), 0.1, 0.85)
            frost=parts.material("Socket frozen surface", (0.67,0.75,0.78), 0.0, 0.95)
            shell=frost if state=="frozen" else steel
            trim=frost if state=="frozen" else collar
            parts.cube("socket_seat",(0,0,0.045),(0.66,0.92,0.09),shell)
            # The contact face shares the native pipe's edge plane. The dark
            # recessed disk is an optical cavity, not an outward blanking cap.
            flange=parts.ring("socket_flange",(0,-0.46,0.28),0.235,0.045,trim)
            flange.rotation_euler.x=math.pi/2
            parts.cylinder("socket_inner_cavity",(0,-0.435,0.28),(0,-0.425,0.28),0.19,dark)
            if variant=="straight":
                parts.cylinder("socket_body",(0,-0.425,0.28),(0,0.43,0.28),0.205,shell)
                parts.cube("socket_saddle",(0,0.16,0.13),(0.40,0.32,0.20),shell)
            else:
                curve=bpy.data.curves.new("Socket downturn centerline","CURVE")
                curve.dimensions="3D";curve.bevel_depth=0.205;curve.bevel_resolution=5
                spline=curve.splines.new("POLY");spline.points.add(19)
                for index,point in enumerate(spline.points):
                    angle=index*math.pi/2/19
                    point.co=(0,-0.425+0.38*math.sin(angle),0.28-0.24*(1-math.cos(angle)),1)
                obj=bpy.data.objects.new("geo_socket_downturn",curve)
                bpy.context.collection.objects.link(obj)
                obj.select_set(True);bpy.context.view_layer.objects.active=obj
                bpy.ops.object.convert(target="MESH")
                obj.data.materials.append(shell)
            for angle in (math.pi/4,3*math.pi/4,5*math.pi/4,7*math.pi/4):
                x=0.244*math.cos(angle);z=0.28+0.244*math.sin(angle)
                parts.cylinder("socket_flange_bolt",(x,-0.49,z),(x,-0.44,z),0.028,shell)
            if family=="containment":
                for x in (-0.235,0.235):
                    parts.cube("socket_locking_jaw",(x,-0.24,0.27),(0.08,0.28,0.22),trim)
            elif family=="insulated":
                parts.cube("socket_pressure_clamp",(0,-0.12,0.51),(0.40,0.16,0.08),trim)
            for obj in bpy.data.objects:
                if obj.type=="MESH":
                    obj["geo_review_role"]="structural"
                    obj["geo_review_support"]="socket seat/body; calibration and joint review pending"
                    if obj.name=="geo_socket_inner_cavity":
                        obj["geo_review_role"]="surface-overlay"
                        obj["geo_review_support"]="recessed aperture interior"
            asset=f"socket-kit/{family}/{variant}/{state}"
            parts.save(asset,Path(__file__).resolve(),(1,1))
            report=parts.STAGING/asset/"assembly-inventory.json"
            report.write_text(json.dumps({"anchor":[0,0],"aperture":[0,-0.46,0.28],
                "family":family,"variant":variant,"state":state,
                "mesh_inventory":inventory(bpy.data.objects),"verdict":"unverified",
                "required_views":"four production facings, native pipe comparison and frozen composition"},indent=2))
print("Prepared 12 socket variants; native calibration and visual review remain required")
