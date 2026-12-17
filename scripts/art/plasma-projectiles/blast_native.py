"""Record the six full-footprint effects from the native NeXus GPU simulation."""
import json
import sys
import traceback
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE), str(Path.home()/".codex/skills/blender-nexus/scripts"),
                str(REPO/".codex/esir/asset-generators/bullet-visuals")]
import nexus_runtime as nx
import nexus_snapshot
from nexus_simulate import emitter
from spectral_motion import PERIOD, TITLES, shader

COUNT = 393216
FIRST = 2
target, *families = sys.argv[sys.argv.index("--")+1:]
root = Path(target).resolve()
root.mkdir(parents=True, exist_ok=False)
families = families or list(TITLES)
assert set(families) <= TITLES.keys()
names = [f+"-impact" for f in families]
old_capture = nexus_snapshot.capture
first_ids = {}


def report(name, value):
    (root/name).write_text(json.dumps(value,indent=2),encoding="utf-8")


def capture(scene, labels):
    handler = nx.module("handlers.pipeline")
    api = nx.module("libs.theron")
    state = handler._scenes[handler.scene_key(scene)]
    assert state.copy_mode == "GPU_CPU" and state.executed_for_frame == handler._blender_to_theron_frame(scene)
    tick = scene.frame_current-FIRST
    record = {}
    for label in labels:
        handle = handler.get_nexus_obj_handle(scene,scene.objects[label])
        count = api.get_emitter_particle_count(handle)
        if count != COUNT:
            raise RuntimeError(f"{label}, tick {tick}: expected {COUNT} native particles, got {count}")
        def channel(key):
            prop = getattr(api.TrParticleProperty,"TR_PARTICLE_PROPERTY_"+key)
            dtype = np.dtype(api.PARTICLE_PROPERTY_TYPES[prop])
            address = api.get_emitter_particle_data(handle,prop)
            assert address and address.value, key
            return api.address_to_ndarray(address.value,dtype.base,(count,*dtype.shape))
        ids = channel("ID").ravel()
        if tick == 0:
            first_ids[label] = np.sort(ids).copy()
            assert np.all(np.diff(first_ids[label])>0)
            np.save(root/label/"ids.npy",first_ids[label])
        if tick==PERIOD-1:
            assert np.array_equal(np.sort(ids),first_ids[label])
        radius = channel("RADIUS").ravel()
        active = radius>.00005
        pos = channel("POSITION")[active,:3]
        vel = channel("VELOCITY")[active,:2]
        rgb = channel("COLOR")[active,:3]
        particles = np.column_stack((pos,radius[active],rgb,vel)).astype(np.float16)
        assert np.isfinite(particles).all()
        if tick >= PERIOD-1:
            assert not len(particles), (label,tick,len(particles))
        if tick<PERIOD:
            np.save(root/label/f"{tick:03d}.npy",particles)
        record[label] = {"native":count,"visible":len(particles),
                         "max_radius_tiles":float(np.linalg.norm(pos[:,:2],axis=1).max(initial=0))}
    return {"tick":tick,"emitters":record}


def finish():
    if nx._ACTIVE:
        return .5
    try:
        nexus_snapshot.capture=old_capture
        job=nx.status(root/"simulation")
        assert job["state"]=="complete" and job["resources_restored"],job.get("error")
        peaks={}
        for name in names:
            poses=[row["native_witness"]["emitters"][name] for row in job["frames"]]
            assert len(poses)==PERIOD+1 and max(p["visible"] for p in poses) > COUNT*.90
            assert min(p["native"] for p in poses)==COUNT
            peaks[name]=max(p["max_radius_tiles"] for p in poses)
            assert 13.25<peaks[name]<13.51,peaks
        report("complete.json",{"frames":PERIOD,"fps":60,"native_per_impact":COUNT,
               "channels":["x","y","z","radius","red","green","blue","velocity_x","velocity_y"],
               "native_peak_radius_tiles":peaks,"families":families,"one_shot":True})
    except Exception:
        report("error.json",{"error":traceback.format_exc()})
    bpy.ops.wm.quit_blender()


def start():
    try:
        report("environment.json",nx.doctor())
        nx.require_backend()
        objects=[]
        for label in names:
            (root/label).mkdir()
            obj=emitter(label,(0,0,0),life=PERIOD+10)
            obj["settings"].update(ID_NX_EMITTER_EMITTYPE="SHOT",ID_NX_EMITTER_SHOT_COUNT=COUNT,
                ID_NX_EMITTER_SHOT_START=FIRST,ID_NX_EMITTER_SHOT_DURATION=1,create_point_cloud=False)
            objects.append(obj)
        field="Full-radius plasma motion"
        objects.append({"name":field,"type":"NX_QUESTION"})
        recipe={"name":"Plasma impacts at 64 px per tile","fps":60,"frame_end":FIRST+PERIOD,"objects":objects}
        report("recipe.json",recipe)
        nx.build(recipe)
        scene=bpy.context.scene
        handler=nx.module("handlers.pipeline")
        handler.ensure_pipeline_for_scene(scene)
        handler.sync_all_objects(scene)
        indices=[handler.get_emitter_index(scene,scene.objects[n]) for n in names]
        assert len(set(indices))==len(names)
        code=shader(indices,names,full_blast=True)
        (root/"motion.glsl").write_text(code)
        result=nx.script(field,code)
        assert result["applied"],result
        nx.save_scene(root/"full-radius-impacts.blend")
        nexus_snapshot.capture=capture
        nx.start(root/"simulation",frames=(FIRST,FIRST+PERIOD),timeout=7200,
                 witness={"objects":names,"frames":list(range(FIRST,FIRST+PERIOD+1))})
        bpy.app.timers.register(finish,first_interval=.4)
    except Exception:
        nexus_snapshot.capture=old_capture
        report("error.json",{"error":traceback.format_exc()})
        bpy.ops.wm.quit_blender()


bpy.app.timers.register(start,first_interval=3)
