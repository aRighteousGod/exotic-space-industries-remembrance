"""Fit geothermal conversion and servicing sources to their native pipe grid."""
import argparse
import math
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import model_parts as parts

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--asset",required=True,choices=("exchanger","binary-turbine",
    "condensing-turbine","service-skid"))
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
footprint = {"exchanger":(5,5),"binary-turbine":(7,5),
    "condensing-turbine":(5,3),"service-skid":(3,3)}[args.asset]
height = {"exchanger":2.1,"binary-turbine":2.1,"condensing-turbine":1.6,"service-skid":1.1}[args.asset]
source = parts.load_source(args.asset,footprint,height)
steel = parts.material("Processor weathered steel",(0.18,0.20,0.21))
ceramic = parts.material("Processor ceramic insulation",(0.58,0.55,0.46),0.04,0.8)
dark = parts.material("Processor enclosed alloy",(0.035,0.045,0.055))
brass = parts.material("Processor brass collars",(0.35,0.24,0.10),0.4,0.5)
mineral = parts.material("Primary mineral staining",(0.29,0.14,0.065),0.25,0.8)
glow = parts.material("Processor inspection lamp",(0.8,0.28,0.04),0,0.5,0.7)
width,length = footprint
parts.cube("processor_foundation",(0,0,0.06),(width-0.3,length-0.3,0.12),steel)
for x in (-width/2+0.3,width/2-0.3):
    for y in (-length/2+0.3,length/2-0.3):
        parts.cylinder("foundation_anchor",(x,y,0.12),(x,y,0.21),0.065,brass)

generator = args.asset in ("binary-turbine","condensing-turbine")
for x in ((0,) if generator else (-1,1)):
    collar = mineral if args.asset=="exchanger" and x<0 else ceramic
    for side in (-1,1):
        if args.asset=="service-skid" and side<0:
            continue
        start,end = (x,side*(length/2-0.75),0.28),(x,side*length/2,0.28)
        parts.cylinder("connected_circuit_branch",(x,0,0.28),start,0.22,collar)
        parts.port(f"{x}_{side}",start,end,steel,collar,dark)

if args.asset=="exchanger":
    for x in (-1.45,1.45):
        surface = mineral if x<0 else ceramic
        parts.cylinder("separate_circuit",(x,-1.65,0.6),(x,1.65,0.6),0.23,surface)
        parts.cylinder("circuit_feed_link",(1 if x>0 else -1,0,0.28),(x,0,0.6),0.22,surface)
        for y in (-1.2,1.2):
            parts.cylinder("circuit_riser",(x,y,0.6),(x,y,1.25),0.15,surface)
            parts.valve("exchanger_valve",(x,y,1.32),0.23,brass)
    # EX-01: a visible anchored post and lamp housing support the luminous solid.
    parts.cube("inspection_lamp_foot",(0,-1.4,0.15),(0.28,0.28,0.10),steel)
    parts.cylinder("inspection_lamp_post",(0,-1.4,0.16),(0,-1.4,1.82),0.075,steel)
    parts.cylinder("inspection_lamp_lower",(0,-1.4,1.77),(0,-1.4,1.82),0.12,steel)
    parts.cylinder("glow_inspection",(0,-1.4,1.81),(0,-1.4,1.9),0.09,glow)
    parts.cylinder("inspection_lamp_cap",(0,-1.4,1.89),(0,-1.4,1.95),0.12,steel)
elif args.asset=="binary-turbine":
    for x in (-1.65,1.65):
        parts.cylinder("fan_receiver",(x,0,1.8),(x,0,2.35),0.63,dark)
        parts.ring("fan_guard",(x,0,2.4),0.59,0.07,steel)
        hub = parts.cylinder("fan_hub",(x,0,2.38),(x,0,2.46),0.12,brass,True)
        hub.rotation_mode = "XYZ"
        hub.driver_add("rotation_euler",2).driver.expression = "2*pi*((frame-1)%32)/32"
        for index in range(4):
            angle = index*math.pi/2
            blade = parts.cube("fan_blade",(0,0,0),(0.42,0.15,0.045),ceramic,True)
            blade.parent = hub
            blade.location = (0.32*math.cos(angle),0.32*math.sin(angle),0)
            blade.rotation_euler.z = angle+0.25
    parts.cylinder("return_condenser",(-2.55,-1.35,0.62),(2.55,-1.35,0.62),0.35,ceramic)
elif args.asset=="condensing-turbine":
    parts.cylinder("lower_condenser",(-1.8,-0.65,0.46),(1.8,-0.65,0.46),0.32,ceramic)
    wheel = parts.ring("shaft_flywheel",(1.8,0,1.3),0.38,0.07,steel,True)
    wheel.rotation_euler.y = math.pi/2
    wheel.driver_add("rotation_euler",0).driver.expression = "2*pi*((frame-1)%32)/32"
    for index in range(4):
        angle = index*math.pi/2
        spoke = parts.cube("shaft_spoke",(0,0,0),(0.35,0.07,0.045),brass,True)
        spoke.parent = wheel
        spoke.location = (0.17*math.cos(angle),0.17*math.sin(angle),0)
        spoke.rotation_euler.z = angle
else:
    for x in (-0.65,0,0.65):
        parts.cylinder("filter_canister",(x,0.2,0.3),(x,0.2,1.45),0.22,ceramic)
        parts.ring("filter_seal",(x,0.2,1.35),0.23,0.04,dark)
    parts.cube("sealed_parts_locker",(0.75,-0.5,0.65),(0.65,0.6,0.9),dark)
    piston = parts.cylinder("dosing_piston",(-0.65,-0.6,0.6),(-0.65,-0.6,1.05),0.10,brass,True)
    piston.driver_add("location",2).driver.expression = "0.825+0.06*sin(2*pi*((frame-1)%32)/32)"

parts.save(args.asset,source,footprint)
