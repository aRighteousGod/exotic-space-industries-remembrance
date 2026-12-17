"""Capture the six target contacts from a dedicated NeXus GPU session."""
import json
import sys
import traceback
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(Path.home()/".codex/skills/blender-nexus/scripts"),
                str(HERE.parents[2]/".codex/esir/asset-generators/bullet-visuals")]
import nexus_runtime as nx
import nexus_snapshot
from nexus_simulate import emitter
arguments = sys.argv[sys.argv.index("--")+1:]
trails = arguments[1:] == ["--trails"]
if trails:
    from trail_motion import COUNT, FAMILIES, FRAMES, STEP, field
else:
    from hit_motion import COUNT, FAMILIES, FRAMES, STEP, field

root = Path(arguments[0]).resolve()
root.mkdir(parents=True, exist_ok=False)
poses = list(range(4, 4+FRAMES*STEP, STEP))
original_capture = nexus_snapshot.capture
identity = {}


def write(name, data):
    (root/name).write_text(json.dumps(data, indent=2, default=str), encoding="utf8")


def capture(scene, names):
    api = nx.module("libs.theron")
    handler = nx.module("handlers.pipeline")
    state = handler._scenes[handler.scene_key(scene)]
    assert state.copy_mode == "GPU_CPU" and state.executed_for_frame == handler._blender_to_theron_frame(scene)
    frame = poses.index(scene.frame_current)
    evidence = {}
    for name in names:
        handle = handler.get_nexus_obj_handle(scene, scene.objects[name])
        assert api.get_emitter_particle_count(handle) == COUNT
        def channel(label):
            prop = getattr(api.TrParticleProperty, "TR_PARTICLE_PROPERTY_"+label)
            dtype = np.dtype(api.PARTICLE_PROPERTY_TYPES[prop])
            ptr = api.get_emitter_particle_data(handle, prop)
            assert ptr and ptr.value, label
            return api.address_to_ndarray(ptr.value, dtype.base, (COUNT,*dtype.shape))
        ids = channel("ID").ravel()
        order = np.argsort(ids)
        if frame == 0:
            identity[name] = ids[order].copy()
            assert np.unique(identity[name]).size == COUNT
        assert np.array_equal(ids[order], identity[name])
        radius = channel("RADIUS").ravel()
        use = order[radius[order]>.00015]
        xyz = channel("POSITION")[use,:3]
        # The two populations occupy non-overlapping optical depth bands.
        grains = xyz[:,2]>.0675
        points = np.column_stack((xyz, radius[use], channel("COLOR")[use,:3],
                                  channel("VELOCITY")[use,:2], grains)).astype(np.float32)
        assert np.isfinite(points).all()
        np.save(root/name/f"{frame:02}.npy", points)
        evidence[name] = [len(use)-int(grains.sum()), int(grains.sum())]
    return {"pose":frame, "counts":evidence}


def finish():
    if nx._ACTIVE:
        return .5
    try:
        job = nx.status(root/"simulation")
        assert job["state"]=="complete" and job["resources_restored"], job.get("error")
        rows = [r["native_witness"]["counts"] for r in job["frames"] if r.get("native_witness")]
        assert len(rows)==FRAMES, len(rows)
        for name in FAMILIES:
            if trails:
                assert min(r[name][0] for r in rows)>3000 and max(r[name][1] for r in rows)>3200,name
                assert rows[-1][name][1]==0,(name,rows[-1])
            else:
                assert max(r[name][0] for r in rows)>7000 and max(r[name][1] for r in rows)>1500, name
                assert rows[-1][name]==[0,0], (name, rows[-1])
        write("complete.json", {"count":COUNT,"poses":poses,"families":FAMILIES,"visible":rows})
    except Exception:
        write("error.json", {"error":traceback.format_exc()})
    finally:
        nexus_snapshot.capture = original_capture
        bpy.ops.wm.quit_blender()


def start():
    try:
        write("environment.json", nx.doctor())
        nx.require_backend()
        objects = []
        for family in FAMILIES:
            (root/family).mkdir()
            obj = emitter(family, (0,0,0), life=poses[-1]+8)
            obj["settings"].update(ID_NX_EMITTER_EMITTYPE="SHOT", ID_NX_EMITTER_SHOT_COUNT=COUNT,
                ID_NX_EMITTER_SHOT_START=2, ID_NX_EMITTER_SHOT_DURATION=1, create_point_cloud=False)
            objects.append(obj)
        name = "Plasma rim shedding" if trails else "Travelling contact filaments"
        recipe = {"name":"Plasma projectile trails" if trails else "Plasma target contacts","fps":60,"frame_end":poses[-1],
                  "objects":objects+[{"name":name,"type":"NX_QUESTION"}]}
        write("recipe.json", recipe)
        nx.build(recipe)
        scene = bpy.context.scene
        handler = nx.module("handlers.pipeline")
        handler.ensure_pipeline_for_scene(scene)
        handler.sync_all_objects(scene)
        indices = [handler.get_emitter_index(scene,scene.objects[f]) for f in FAMILIES]
        assert len(set(indices))==len(FAMILIES)
        glsl = field(indices)
        (root/"motion.glsl").write_text(glsl,encoding="utf8")
        result = nx.script(name,glsl)
        assert result["applied"], result
        nx.save_scene(root/("plasma-projectile-trails.blend" if trails else "plasma-target-contacts.blend"))
        nexus_snapshot.capture = capture
        nx.start(root/"simulation", frames=(2,poses[-1]), timeout=900,
                 witness={"objects":list(FAMILIES),"frames":poses})
        bpy.app.timers.register(finish, first_interval=.5)
    except Exception:
        write("error.json", {"error":traceback.format_exc()})
        nexus_snapshot.capture = original_capture
        bpy.ops.wm.quit_blender()


bpy.app.timers.register(start, first_interval=4.)
