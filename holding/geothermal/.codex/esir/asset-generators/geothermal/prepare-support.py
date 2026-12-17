"""Prepare pressure relief, vent collection and powered containment derivatives."""
import argparse
import math
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import model_parts as parts

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--asset",required=True,choices=("relief-stack","vent-collector","containment-pylon"))
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
pylon = args.asset=="containment-pylon"
size = 2 if pylon else 3
source = parts.load_source("containment-pylon" if pylon else "relief-stack",(size,size),1.5 if pylon else 1.1)
steel = parts.material("Support weathered steel",(0.18,0.20,0.21))
ceramic = parts.material("Support ceramic insulation",(0.58,0.55,0.46),0.04,0.8)
dark = parts.material("Support enclosed alloy",(0.035,0.045,0.055))
brass = parts.material("Support brass fittings",(0.35,0.24,0.10),0.4,0.5)
glow = parts.material("Support protected core",(0.85,0.48,0.16),0,0.5,0.9)
parts.cube("support_foundation",(0,0,0.06),(size-0.15,size-0.15,0.12),steel)

if pylon:
    for height,radius in ((0.75,0.7),(1.05,0.60),(1.35,0.50)):
        ring = parts.ring("field_ring",(0,0,height),radius,0.08,ceramic,True)
        ring.driver_add("rotation_euler",2).driver.expression = "2*pi*((frame-1)%32)/32"
        for index in range(4):
            angle = index*math.pi/2
            clamp = parts.cube("field_ring_clamp",(0,0,0),(0.16,0.14,0.18),dark,True)
            clamp.parent = ring
            clamp.location = (radius*math.cos(angle),radius*math.sin(angle),0)
            clamp.rotation_euler.z = angle
    parts.cylinder("glow_protected_core",(0,0,1.4),(0,0,1.65),0.18,glow)
    parts.cube("membrane_cartridge",(0,-0.6,0.46),(0.65,0.38,0.55),dark)
    parts.cube("cartridge_insulation",(0,-0.8,0.46),(0.42,0.05,0.30),ceramic)
else:
    parts.cylinder("pressure_chimney",(0,0,0.75),(0,0,2.6),0.34,steel)
    for height in (1.1,1.7,2.45):
        parts.ring("chimney_collar",(0,0,height),0.36,0.07,ceramic)
    parts.cylinder("vent_throat",(0,0,2.59),(0,0,2.61),0.28,dark)
    parts.valve("relief_wheel",(0.72,-0.35,1.3),0.3,brass)
    if args.asset=="vent-collector":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,location=(0,0,2.95))
        hood = bpy.context.object
        hood.scale = (0.8,0.8,0.32)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        parts.finish(hood,"capture_hood",steel)
        parts.ring("capture_hood_seal",(0,0,2.77),0.68,0.06,ceramic)
        for x in (-0.62,0.62):
            # VC-01: both original rod ends floated above the source body.
            # Seat the complete load path on the authored foundation instead.
            parts.cube("capture_support_foot",(x,0,0.15),(0.24,0.24,0.10),steel)
            parts.cylinder("capture_support",(x,0,0.16),(x,0,2.78),0.07,steel)
        parts.cylinder("captured_return",(-0.9,0,0.28),(-0.9,0,2.9),0.16,ceramic)
        parts.cylinder("capture_bridge",(-0.9,0,2.9),(0,0,2.9),0.16,ceramic)
        parts.cylinder("capture_manifold",(-1,0,0.28),(-1,-0.7,0.28),0.22,steel)
        parts.port("captured_fluid",(-1,-0.7,0.28),(-1,-1.5,0.28),steel,ceramic,dark)

parts.save(args.asset,source,(size,size))
