"""Build native wall junction variants around one sealed membrane cartridge."""
import argparse
import math
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import model_parts as parts

# Historical sheet roles retained for replay. Shipping geothermal-graphics.lua
# swaps the end names and composes south-going native joins from five sheets.
# A future rerender must replace that adapter and the slot geometry together;
# the old corner/T/filling sheets are no longer exported by alpha-assets.json.
CONNECTIONS = {
    "single":(), "straight-horizontal":("east","west"),
    "straight-vertical":("north","south"),
    "corner-left-down":("west","south"),"corner-right-down":("east","south"),
    "t-up":("north","east","west"),"ending-left":("east",),
    "ending-right":("west",),"filling":("north","east","south","west"),
}
VECTORS = {"north":(0,1),"east":(1,0),"south":(0,-1),"west":(-1,0)}
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--variant",required=True,choices=tuple(CONNECTIONS))
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
source = parts.load_source("sterile-barrier",(1.35,1.35),0.65)
for obj in list(bpy.data.objects):
    if obj.type=="MESH":
        for vertex in obj.data.vertices:
            vertex.co.x *= 0.45
            vertex.co.y -= 0.22
        solid = obj.modifiers.new("Armored panel thickness","SOLIDIFY")
        solid.thickness = 0.08
steel = parts.material("Barrier armor",(0.16,0.19,0.21))
ceramic = parts.material("Barrier ceramic cap",(0.58,0.55,0.46),0.04,0.8)
dark = parts.material("Barrier sealed cartridge",(0.035,0.045,0.055))
parts.cube("barrier_foundation",(0,0,0.06),(0.92,0.75,0.12),steel)
parts.cube("cartridge_backing",(0,0,0.4),(0.50,0.4,0.65),dark)
parts.cube("cartridge_cap",(0,0,0.78),(0.57,0.46,0.13),ceramic)
for direction in CONNECTIONS[args.variant]:
    x,y = VECTORS[direction]
    angle = math.atan2(y,x)
    for name,depth,height,z,surface in (("armor",0.28,0.55,0.37,steel),
        ("cap",0.34,0.12,0.70,ceramic)):
        arm = parts.cube("barrier_"+direction+"_"+name,(x*0.30,y*0.30,z),(0.42,depth,height),surface)
        arm.rotation_euler.z = angle
        arm["geo_port_inner"] = (0,0,z)
        arm["geo_port_outer"] = (x*0.5,y*0.5,z)
parts.save("sterile-barrier/"+args.variant,source,(1,1))
