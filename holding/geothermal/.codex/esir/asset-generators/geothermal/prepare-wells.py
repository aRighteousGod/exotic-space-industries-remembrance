"""Prepare the four well completions from their common textured source."""
import argparse
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import model_parts as parts

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--asset",required=True,choices=("production-wellhead",
    "reinjection-wellhead","sealed-loop-head","heat-export-head"))
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
source = parts.load_source("production-wellhead",(3,3),1.05)
steel = parts.material("Well oxidized steel",(0.18,0.20,0.21))
ceramic = parts.material("Well refractory ceramic",(0.58,0.55,0.46),0.04,0.8)
dark = parts.material("Well sealed graphite",(0.035,0.045,0.055))
brass = parts.material("Well guarded brass",(0.35,0.24,0.10),0.4,0.5)
glow = parts.material("Well inspection glass",(0.8,0.28,0.04),0,0.5,0.7)
parts.cube("well_foundation",(0,0,0.06),(2.8,2.8,0.12),steel)
parts.ring("bolted_casing",(0,0,0.21),1.05,0.14,steel)
for index in range(12):
    angle = index*math.tau/12
    x,y = math.cos(angle),math.sin(angle)
    parts.cylinder("casing_bolt",(x,y,0.27),(x,y,0.36),0.055,brass)

if args.asset=="heat-export-head":
    parts.cylinder("refractory_cap",(0,0,0.25),(0,0,1.35),1.1,dark)
    parts.ring("heat_spreader",(0,0,0.55),1.12,0.12,ceramic)
    for index in range(4):
        angle = index*math.pi/2
        x,y = math.cos(angle),math.sin(angle)
        lug = parts.cube("heat_lug",(x*1.1,y*1.1,0.32),(0.75,0.65,0.38),ceramic)
        lug.rotation_euler.z = angle
        lug["geo_port_inner"] = (x*0.7,y*0.7,0.32)
        lug["geo_port_outer"] = (x*1.475,y*1.475,0.32)
        for offset in (-0.2,0,0.2):
            rib = parts.cube("heat_rib",(x*0.8-y*offset,y*0.8+x*offset,0.64),
                (0.85,0.045,0.23),steel)
            rib.rotation_euler.z = angle
    for offset in (-0.6,-0.3,0,0.3,0.6):
        parts.cube("cap_heat_fin",(offset,0,1.39),(0.055,1.5,0.13),ceramic)
    parts.ring("glow_thermal_seam",(0,0,1.36),0.97,0.025,glow)
else:
    # The source's central inspection flange is blind. The connected manifold
    # uses the native left-side input and output positions.
    parts.cylinder("blind_inspection_cover",(0,-1.0,0.42),(0,-1.34,0.42),0.40,steel)
    for x in (-0.25,0.25):
        parts.cylinder("inspection_cover_bolt",(x,-1.35,0.42),(x,-1.39,0.42),0.045,brass)
    parts.port("return",(-1,0.65,0.28),(-1,1.5,0.28),steel,ceramic,dark)
    parts.cylinder("return_manifold",(-1,0,0.28),(-1,0.65,0.28),0.22,steel)
    if args.asset!="reinjection-wellhead":
        parts.port("production",(-1,-0.65,0.28),(-1,-1.5,0.28),steel,brass,dark)
        parts.cylinder("production_manifold",(-1,0,0.28),(-1,-0.65,0.28),0.22,steel)
    if args.asset=="reinjection-wellhead":
        parts.cylinder("return_accumulator",(0.75,0.15,0.2),(0.75,0.15,1.45),0.38,ceramic)
        parts.cylinder("descending_manifold",(-1,0.65,0.28),(-1,0.65,1.15),0.19,steel)
        parts.cylinder("return_bridge",(-1,0.65,1.15),(0.75,0.65,1.15),0.19,steel)
        # RI-01: explicitly turn into the accumulator; do not rely on the
        # cylinder envelopes barely intersecting behind an exposed flat end.
        parts.cylinder("return_bridge_elbow",(0.75,0.65,1.15),(0.75,0.15,1.15),0.19,steel)
    elif args.asset=="sealed-loop-head":
        parts.cylinder("closed_bore_cap",(0,0,0.25),(0,0,1.25),0.85,dark)
        for x in (-0.45,0.45):
            parts.cylinder("sealed_protected_tube",(x,-0.85,1.22),(x,0.85,1.22),0.16,ceramic)
        parts.ring("sealed_loop_collar",(0,0,0.5),0.9,0.10,ceramic)
    parts.valve("pressure_valve",(0,-0.15,1.3),0.36,brass)
    parts.cylinder("glow_pressure_window",(0.62,-0.3,0.8),(0.62,-0.3,0.91),0.08,glow)

parts.save(args.asset,source,(3,3))
