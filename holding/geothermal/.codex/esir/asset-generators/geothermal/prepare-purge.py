"""Fit a separate rotating spray head and owner mask to the pressure plinth."""
import math
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import model_parts as parts

source=parts.load_source("purge-turret",(3,3),0.85)
steel=parts.material("Purge weathered steel",(0.18,0.20,0.21))
ceramic=parts.material("Purge ceramic jacket",(0.58,0.55,0.46),0.04,0.8)
dark=parts.material("Purge armored fittings",(0.035,0.045,0.055))
brass=parts.material("Purge pressure fittings",(0.35,0.24,0.10),0.4,0.5)
trim=parts.material("Purge neutral ownership trim",(0.72,0.72,0.72),0.15,0.65)
parts.cube("purge_foundation",(0,0,0.06),(2.8,2.8,0.12),steel)
for side in (-1,1):
    parts.cylinder("sterilant_reservoir",(side*0.85,-0.6,0.25),(side*0.85,-0.6,1.15),0.30,ceramic)
    parts.ring("reservoir_seal",(side*0.85,-0.6,1.02),0.31,0.045,dark)
    parts.cylinder("supply_branch",(side*0.85,-0.6,0.28),(side*1.0,-1,0.28),0.19,steel)
    parts.port("supply_"+str(side),(side*1.0,-1,0.28),(side*1.5,-1,0.28),steel,ceramic,dark)
parts.cylinder("fixed_bearing",(0,0,0.85),(0,0,1.08),0.70,steel)
parts.ring("bearing_seal",(0,0,1.08),0.68,0.06,dark)

head=bpy.data.objects.new("geo_motion_spray_head",None)
bpy.context.scene.collection.objects.link(head)
before=set(bpy.data.objects)
parts.cylinder("rotating_platform",(0,0,1.08),(0,0,1.28),0.65,dark)
parts.cube("spray_pump_housing",(0,-0.15,1.5),(0.85,0.9,0.5),steel)
parts.cylinder("spray_feed",(0,0.1,1.45),(0,1.0,1.45),0.22,ceramic)
bpy.ops.mesh.primitive_cone_add(vertices=48,radius1=0.22,radius2=0.34,depth=0.45,
    location=(0,1.2,1.45),rotation=(-math.pi/2,0,0))
parts.finish(bpy.context.object,"broad_spray_nozzle",steel)
parts.cylinder("nozzle_opening",(0,1.425,1.45),(0,1.44,1.45),0.25,dark)
for side in (-1,1):
    parts.cylinder("nozzle_guard",(side*0.38,0.2,1.25),(side*0.38,1.35,1.25),0.055,dark)
piston=parts.cylinder("spray_piston",(-0.52,-0.1,1.4),(-0.52,0.35,1.4),0.09,brass)
piston.driver_add("location",1).driver.expression="0.125+0.04*sin(2*pi*((frame-1)%32)/32)"
mask=parts.cube("force_trim",(0,-0.615,1.5),(0.62,0.035,0.24),trim)
mask["geo_ownership_mask"]=True
# The rear plate disappears when aiming south. A seated top strip remains
# readable throughout the sweep, with side plates reinforcing oblique views.
mask=parts.cube("force_trim_top",(0,-0.15,1.757),(0.60,0.36,0.014),trim)
mask["geo_ownership_mask"]=True
for side in (-1,1):
    mask=parts.cube("force_trim_side",(side*0.432,-0.15,1.5),(0.014,0.48,0.18),trim)
    mask["geo_ownership_mask"]=True
for obj in set(bpy.data.objects)-before:
    obj.parent=head
parts.save("purge-turret",source,(3,3))
# Static aim samples must all use pose one; direction indices are not motion
# frames. Keep the animated derivative above and an explicit frozen idle source.
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
for obj in bpy.data.objects:
    if obj.animation_data:
        for curve in list(obj.animation_data.drivers):
            obj.driver_remove(curve.data_path,curve.array_index)
bpy.ops.wm.save_as_mainfile(filepath=str(parts.STAGING/"purge-turret"/"idle.blend"))
