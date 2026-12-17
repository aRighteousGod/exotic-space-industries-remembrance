"""Prepare redundant quenching and the enclosed anomalous conversion family."""
import argparse
import math
from pathlib import Path
import sys

import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import model_parts as parts

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--asset",required=True,choices=("quench-assembly","anomalous-separator","anomalous-converter"))
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
quench=args.asset=="quench-assembly"
converter=args.asset=="anomalous-converter"
size=5 if quench else 7
source=parts.load_source("quench-assembly" if quench else "anomalous-separator",(size,size),1.8 if quench else 1.15)
steel=parts.material("Deep pressure steel",(0.17,0.19,0.21))
ceramic=parts.material("Deep refractory ceramic",(0.58,0.55,0.46),0.04,0.8)
dark=parts.material("Deep containment armor",(0.035,0.045,0.055))
brass=parts.material("Deep maintained collars",(0.35,0.24,0.10),0.4,0.5)
cool=parts.material("Quench insulated vessels",(0.24,0.31,0.35),0.1,0.75)
glow=parts.material("Anomalous contained light",(0.42,0.12,0.56),0,0.5,0.7)
parts.cube("deep_foundation",(0,0,0.06),(size-0.3,size-0.3,0.12),steel)
for x in ((0,) if converter else (-1,1)):
    for side in (-1,1):
        if quench and x>0 or args.asset=="anomalous-separator" and x>0 and side<0:
            continue
        start,end=(x,side*(size/2-0.7),0.28),(x,side*size/2,0.28)
        parts.cylinder("deep_circuit_branch",(x,0,0.28),start,0.22,ceramic)
        parts.port(f"{x}_{side}",start,end,steel,ceramic,dark)

if quench:
    for x in (-1.25,0,1.25):
        parts.cylinder("expansion_vessel",(x,0.35,0.35),(x,0.35,2.45),0.42,cool)
        for z in (0.6,1.35,2.2):
            parts.ring("vessel_jacket_band",(x,0.35,z),0.44,0.06,ceramic)
        parts.valve("isolation_valve",(x,-1.0,1.35),0.24,brass)
        parts.cylinder("isolated_return",(x,-1.0,0.65),(x,0.35,0.65),0.16,ceramic)
    piston=parts.cylinder("quench_pump",(-1.5,-1.3,0.5),(-1.5,-1.3,1.05),0.16,steel,True)
    piston.driver_add("location",2).driver.expression="0.775+0.05*sin(2*pi*((frame-1)%32)/32)"
else:
    parts.cylinder("sealed_pressure_core",(0,0,0.65),(0,0,3.7),1.15,dark)
    for index in range(12):
        angle=index*math.tau/12
        panel=parts.cube("vessel_armor",(1.2*math.cos(angle),1.2*math.sin(angle),2.1),
            (0.19,0.52,2.6),steel)
        panel.rotation_euler.z=angle
    for z in (0.9,1.5,2.8,3.4):
        ring=parts.ring("thermal_recovery_ring",(0,0,z),1.32,0.12,ceramic,True)
        ring.driver_add("rotation_euler",2).driver.expression="0.10*sin(2*pi*((frame-1)%32)/32)"
        for index in range(4):
            angle=index*math.pi/2
            clamp=parts.cube("recovery_ring_clamp",(0,0,0),(0.22,0.16,0.18),dark,True)
            clamp.parent=ring
            clamp.location=(1.32*math.cos(angle),1.32*math.sin(angle),0)
            clamp.rotation_euler.z=angle
    # The narrow front chamber remains enclosed by its armored surround.
    parts.cube("inspection_recess",(0,-1.27,2.1),(0.54,0.12,2.1),dark)
    window=parts.cube("glow_inspection_seam",(0,-1.345,2.1),(0.18,0.035,1.8),glow)
    window.driver_add("scale",0).driver.expression="1+0.08*sin(2*pi*((frame-1)%32)/32)"
    for x in (-0.28,0.28):
        parts.cube("inspection_shield",(x,-1.39,2.1),(0.15,0.20,2.15),ceramic)
    for x in (-2.25,2.25):
        parts.cylinder("redundant_quench_vessel",(x,0.35,0.4),(x,0.35,2.1),0.42,cool)
        parts.cylinder("quench_upper_bridge",(x,0.35,1.8),(x*0.55,0.35,1.8),0.16,ceramic)
        parts.valve("deep_isolation",(x,-0.5,0.85),0.23,brass)
    if converter:
        for index in range(8):
            angle=index*math.tau/8
            winding=parts.cube("conversion_winding",(2.1*math.cos(angle),2.1*math.sin(angle),0.9),
                (0.5,0.7,0.55),brass)
            winding.rotation_euler.z=angle

parts.save(args.asset,source,(size,size))
