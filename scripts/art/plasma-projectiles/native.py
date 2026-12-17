"""Bake four cyclic coronae on Blender's normal event loop with INSYDIUM NeXus.

Run with Blender 5.3 --python native.py -- OUTPUT [variant ...]. Each finished
take retains its authored scene and original GPU particles and spline buffers.
Coordinates are in a local camera-aligned basis, in units of the core radius.
"""
import argparse
import json
import sys
import traceback
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(Path.home() / ".codex/skills/blender-nexus/scripts"),
                str(REPO / ".codex/esir/asset-generators/bullet-visuals")]
import nexus_runtime as nx
import nexus_snapshot
from nexus_simulate import emitter, trail

KINDS = ["captive-sun", "eclipse-engine", "shear-star", "fractured-helios"]
FIRST = 290
LAST = FIRST + 96
parser = argparse.ArgumentParser()
parser.add_argument("output",type=Path)
parser.add_argument("--variant",choices=KINDS,action="append")
parser.add_argument("--revision",type=int,choices=[1,2],default=1)
args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
root = args.output.resolve()
root.mkdir(parents=True, exist_ok=True)
queue = list(args.variant or KINDS)
active = None
original_capture = nexus_snapshot.capture


def write(path, value):
    path.write_text(json.dumps(value, indent=2, default=str), encoding="utf-8")


# The main prominence has two rooted feet; neighbouring particles share the
# same arch. The escape stream peels away at its apex. The equatorial family
# instead starts with a high tangential velocity at one of two rotating vents.
PATHS = {
    "captive-sun": """
float a = mix(-0.69,0.78,u) + lane*0.07;
float r = 0.94 + (0.46 + lane*0.12)*sin(3.141593*u);
vec3 p = vec3(sin(a)*r, cos(a)*r, 0.19 + 0.20*sin(u*3.141593));
if (vent) { float d = max(0.0,u-0.42); p += vec3(d*1.14,d*0.12,d*0.20); }
float yaw = tau*phase + 0.4;
""",
    "eclipse-engine": """
float a = mix(-0.72,1.0,u);
float r = 0.96 + (0.30 + lane*0.15)*sin(3.141593*u);
vec3 p = vec3(cos(a)*r,sin(a)*r,0.06+0.31*sin(3.141593*u));
if (vent) { p.y += (u-0.5)*0.8; p.x += 0.19*u*u; }
float yaw = 0.39*sin(tau*phase)+0.2;
""",
    "shear-star": """
float a = tau*birth/48.0 + lane*2.33 + u*(vent ? 1.55 : 1.05);
float r = 0.96 + (vent ? 0.81 : 0.49)*u*u;
vec3 p = vec3(r*cos(a),0.18*sin(2.0*a+lane)+0.15*u,r*sin(a));
float yaw = 0.0;
""",
    "fractured-helios": """
float a = tau*phase*2.0 + lane*tau/3.0 + 0.39*sin(3.141593*u);
float r = 0.94 + (vent ? 0.69 : 0.38)*u;
vec3 p = vec3(r*cos(a),0.56*sin(3.141593*u+lane*1.7),r*sin(a));
float yaw = 0.0;
"""
}


REFINEMENTS = {
    # Same parent trajectory until the crest, followed by kicks perpendicular
    # to the view. Role 6 is the hot leading knot, roles 7/8 the cooler pieces.
    "captive-sun": """
float travel = clamp(age/7.0,0.0,1.0);
float launchAngle = mix(-0.60,0.02,travel);
float r = 0.96 + 0.50*sin(1.570796*travel);
vec3 root = vec3(sin(launchAngle)*r,cos(launchAngle)*r,0.24+0.19*travel);
float release = max(0.0,age-7.0)/16.0;
float split = max(0.0,age-12.0)/11.0;
float kick = role==7.0 ? -0.34 : (role==8.0 ? 0.30 : 0.0);
vec3 v = vec3(root.x*cos(yaw)+root.z*sin(yaw),root.y,-root.x*sin(yaw)+root.z*cos(yaw));
target=vec3(v.x*cos(tilt)-v.y*sin(tilt),v.x*sin(tilt)+v.y*cos(tilt),v.z);
target += vec3(-1.06*release+kick*split,0.29*sin(3.141593*release)+kick*split,0.14*release);
""",
    "eclipse-engine": """
float t = clamp(age/23.0,0.0,1.0);
float reach = 0.50 + 0.62*cos(tau*phase+0.04);
float lineX = 1.04 - 1.42*reach*sin(3.141593*t);
float lineY = 0.71-1.48*t + 0.17*sin(tau*t+tau*phase);
lineX += (role-6.0)*0.028;
float depth = sqrt(max(0.012,1.0-lineX*lineX-lineY*lineY));
target = vec3(lineX,lineY,depth+0.105);
""",
    "shear-star": """
float t=clamp(age/24.0,0.0,1.0);
float split=max(0.0,(t-0.48)/0.52);
float kick=role==7.0 ? -0.33 : (role==8.0 ? 0.30 : 0.0);
float side=mod(floor(birth/24.0),2.0)<1.0 ? 1.0 : -1.0;
float a=-0.56+1.42*t;
float x=side*(0.78+0.93*t-0.12*t*t);
float y=-0.31+0.42*sin(a*2.1)+0.39*t*t+kick*split*split;
target=vec3(x,y,0.65-0.22*t);
""",
    "fractured-helios": """
float t=clamp(age/18.0,0.0,1.0);
float lat=0.12;
float launchPhase=birth/96.0;
float angle=4.18879-0.22*sin(lat*3.1)-0.13*sin(tau*launchPhase+lat*2.0);
float longitude=angle-2.0*tau*launchPhase;
vec3 v=vec3(cos(lat)*cos(longitude),sin(lat),cos(lat)*sin(longitude));
float y=v.y*cos(0.18)-v.z*sin(0.18);
float z=v.y*sin(0.18)+v.z*cos(0.18);
target=vec3(v.x*cos(tilt)-y*sin(tilt),v.x*sin(tilt)+y*cos(tilt),z)*1.03;
float spread=(role-7.0)*0.45;
target+=vec3((0.64+spread)*t,(0.82-0.4*spread)*t-0.56*t*t,0.28*t);
"""
}


def source_shader(kind, indices):
    roles = " + ".join(f"(particle.emitter == {idx} ? {i}.0 : 0.0)"
                       for i, idx in enumerate(indices))
    refinement = ("if (role>=6.0) {\n"+REFINEMENTS[kind]+"\n}"
                  if args.revision==2 else "")
    return f"""
float tau = 6.283185307;
float role = {roles};
float lane = mod(role,3.0);
bool vent = role >= 3.0;
float age = floor(particle.time*60.0+0.5);
float birth = mod(floor((doc.time-particle.time)*60.0+0.5),96.0);
float phase = mod(birth+age,96.0)/96.0;
float life = vent ? 18.0 : 26.0;
float u = clamp(age/life,0.0,1.0);
{PATHS[kind]}
if (vent) {{
    float spread=sin(birth*0.71+lane*5.24);
    p += vec3(0.13*spread,0.11*cos(birth*0.93+lane),0.08*spread)*u*u;
}}
vec3 spun = vec3(p.x*cos(yaw)+p.z*sin(yaw),p.y,-p.x*sin(yaw)+p.z*cos(yaw));
float tilt = -0.38;
vec3 target = vec3(spun.x*cos(tilt)-spun.y*sin(tilt),spun.x*sin(tilt)+spun.y*cos(tilt),spun.z);
{refinement}
particle.velocity = (target-particle.position)*60.0;
particle.color = vent ? vec3(0.63,0.055,0.90) : vec3(1.0,0.35,0.05);
"""


def start(kind):
    global active
    folder = root / kind
    folder.mkdir(exist_ok=False)
    (folder / "poses").mkdir()
    objects = []
    names = []
    timing = [(interval,2+i,26 if i<3 else 18) for i,interval in enumerate((2,3,4,8,6,12))]
    if args.revision==2:
        extra = {"captive-sun":[(48,10,24)]*3,
                 "eclipse-engine":[(2,2,24),(4,3,24),(8,4,24)],
                 "shear-star":[(24,5,24)]*3,
                 "fractured-helios":[(48,16,18),(48,17,18),(48,18,18)]}
        timing.extend(extra[kind])
    for i,(interval,begin,lifetime) in enumerate(timing):
        name = f"{kind}_{i}"
        item = emitter(name, (0, 0, 0), rate=60, life=lifetime,
                       pulse=interval, radius=0.02)
        item["settings"].update(ID_NX_EMITTER_PULSE_START=begin,
                                ID_NX_EMITTER_SHOT_COUNT=1)
        objects.append(item)
        names.append(name)
    trails = trail(kind + "_spline", names, 5, 0.018)
    for row in trails["settings"]["trail_emitters"][6:]:
        row["trail_length"] = 7
    objects += [trails, {"type": "NX_QUESTION", "name": kind + "_field"}]
    spec = {"name": kind, "fps": 60, "frame_end": LAST, "objects": objects}
    write(folder / "recipe.json", spec)
    nx.build(spec)
    scene = bpy.context.scene
    handler = nx.module("handlers.pipeline")
    handler.ensure_pipeline_for_scene(scene)
    handler.sync_all_objects(scene)
    indices = [handler.get_emitter_index(scene, scene.objects[n]) for n in names]
    assert len(set(indices)) == len(names)
    code = source_shader(kind, indices)
    (folder / "motion.glsl").write_text(code, encoding="utf-8")
    result = nx.script(kind + "_field", code)
    if not result["applied"]:
        raise RuntimeError(str(result))
    nx.save_scene(folder / "native.blend")
    active = (kind, folder, scene, names, indices)
    nexus_snapshot.capture = capture
    nx.start(folder / "simulation", frames=(2, LAST), timeout=1000,
             witness={"objects": names, "frames": list(range(FIRST, LAST + 1))})


def capture(scene, names):
    # Verify this is the original synchronized bake. Keep per-frame arrays out
    # of the job ledger, which the managed runner rewrites after every tick.
    proof = original_capture(scene, names)
    kind, folder, expected_scene, expected_names, indices = active
    assert scene == expected_scene and names == expected_names
    handler = nx.module("handlers.pipeline")
    api = nx.module("libs.theron")
    arrays = {}
    for role, name in enumerate(names):
        obj = scene.objects[name]
        assert handler.get_emitter_index(scene, obj) == indices[role]
        handle = handler.get_nexus_obj_handle(scene, obj)
        count = proof["objects"][name]["count"]
        for label in ("POSITION", "TIME", "ID"):
            prop = getattr(api.TrParticleProperty, "TR_PARTICLE_PROPERTY_" + label)
            dtype = np.dtype(api.PARTICLE_PROPERTY_TYPES[prop])
            pointer = api.get_emitter_particle_data(handle, prop) if count else None
            vals = (api.address_to_ndarray(pointer.value, dtype.base, (count, *dtype.shape)).copy()
                    if count else np.empty((0, *dtype.shape), dtype.base))
            arrays[f"{label}_{role}"] = vals
    data = api.read_trail_spline_data(handler.get_pipeline(scene))
    assert data is not None and len(data.points) > 0
    arrays["ranges"] = np.asarray(data.ranges).copy()
    arrays["points"] = np.asarray(data.points).copy()
    frame = scene.frame_current
    np.savez_compressed(folder / "poses" / f"{frame-FIRST:03}.npz", **arrays)
    if frame == FIRST:
        write(folder / "trail-source-map.json",
              nx.module("modifiers.nx_trail").get_trail_source_key_by_id(scene))
    return {"frame": frame, "native_frame": proof["native_frame"],
            "counts": [proof["objects"][name]["count"] for name in names],
            "spline_points": len(data.points)}


def next_job():
    global active
    try:
        if active:
            kind, folder, scene, names, indices = active
            if nx._ACTIVE:
                return 0.5
            nexus_snapshot.capture = original_capture
            receipt = nx.status(folder / "simulation")
            if receipt["state"] != "complete" or not receipt["resources_restored"]:
                raise RuntimeError(str(receipt.get("error")))
            assert len(list((folder / "poses").glob("*.npz"))) == 97
            nx.module("handlers.pipeline").destroy_pipeline(scene)
            active = None
        if queue:
            start(queue.pop(0))
            return 0.5
        write(root / "complete.json", {"state":"complete","first":FIRST,"last":LAST})
    except Exception:
        write(root / "error.json", {"traceback":traceback.format_exc()})
    bpy.ops.wm.quit_blender()


def initialize():
    try:
        report = nx.doctor()
        write(root / "environment.json", report)
        nx.require_backend()
        return next_job()
    except Exception:
        write(root / "error.json", {"traceback":traceback.format_exc()})
        bpy.ops.wm.quit_blender()


bpy.app.timers.register(initialize, first_interval=4.0)
