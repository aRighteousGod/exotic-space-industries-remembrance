"""Bake and retain the original GPU particle channels for eight long effects."""
import json
import sys
import traceback
from pathlib import Path

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
sys.path[:0]=[str(HERE),str(Path.home()/".codex/skills/blender-nexus/scripts"),
              str(REPO/".codex/esir/asset-generators/bullet-visuals")]
import nexus_runtime as nx
import nexus_snapshot
from nexus_simulate import emitter
from spectral_motion import ASSETS,FIRST,PERIOD,population,shader

root=Path(sys.argv[sys.argv.index("--")+1]).resolve()
root.mkdir(parents=True,exist_ok=False)
original=nexus_snapshot.capture
identities={}
first_pose={}
indices=[]
closure={}


def save(name,value):
    (root/name).write_text(json.dumps(value,indent=2,default=str),encoding="utf-8")


def capture(scene,names):
    api=nx.module("libs.theron")
    handler=nx.module("handlers.pipeline")
    state=handler._scenes[handler.scene_key(scene)]
    assert state.copy_mode=="GPU_CPU" and state.executed_for_frame==handler._blender_to_theron_frame(scene)
    pose=scene.frame_current-FIRST
    counts={}
    for role,name in enumerate(names):
        obj=scene.objects[name]
        assert handler.get_emitter_index(scene,obj)==indices[role]
        handle=handler.get_nexus_obj_handle(scene,obj)
        count=api.get_emitter_particle_count(handle)
        if count!=population(name):
            raise RuntimeError(f"{name} expected {population(name)} particles, got {count}")
        fields={}
        for label in ("ID","POSITION","VELOCITY","RADIUS","COLOR"):
            prop=getattr(api.TrParticleProperty,"TR_PARTICLE_PROPERTY_"+label)
            dtype=np.dtype(api.PARTICLE_PROPERTY_TYPES[prop])
            ptr=api.get_emitter_particle_data(handle,prop)
            if not ptr or not ptr.value:
                raise RuntimeError("Native channel missing: "+label)
            fields[label]=api.address_to_ndarray(ptr.value,dtype.base,(count,*dtype.shape))
        order=np.argsort(fields["ID"].ravel())
        ids=fields["ID"].ravel()[order]
        if pose==0:
            if len(np.unique(ids))!=count:
                raise RuntimeError("Duplicate particle identities")
            identities[name]=ids.copy()
            np.save(root/name/"ids.npy",ids)
        assert np.array_equal(identities[name],ids)
        data={"xyz":fields["POSITION"][order,:3],"velocity":fields["VELOCITY"][order,:3],
              "radius":fields["RADIUS"][order].ravel(),"rgb":fields["COLOR"][order,:3]}
        assert all(np.isfinite(a).all() for a in data.values()) and np.all(data["radius"]>=0)
        if pose==0:
            first_pose[name]={key:a.copy() for key,a in data.items()}
        if pose==PERIOD:
            closure[name]={key:float(np.max(abs(a-first_pose[name][key]))) for key,a in data.items()}
            if max(closure[name][k] for k in ("xyz","radius","rgb"))>.0003:
                raise RuntimeError(f"{name} did not return to its opening particle state: {closure[name]}")
        np.savez_compressed(root/name/f"{pose:03}.npz",**data)
        counts[name]={"native":count,"visible_radius":int(np.count_nonzero(data["radius"]>.001))}
    return {"source_frame":scene.frame_current,"counts":counts}


def finish():
    if nx._ACTIVE:
        return .5
    try:
        nexus_snapshot.capture=original
        job=nx.status(root/"simulation")
        if job["state"]!="complete" or not job["resources_restored"]:
            raise RuntimeError(str(job.get("error")))
        assert len(closure)==len(ASSETS)
        save("complete.json",{"frames":PERIOD,"first_frame":FIRST,"continuation":FIRST+PERIOD,
              "count_by_asset":{name:population(name) for name in ASSETS},"native_closure":closure})
    except Exception:
        save("error.json",{"error":traceback.format_exc()})
    bpy.ops.wm.quit_blender()


def start():
    try:
        save("environment.json",nx.doctor())
        nx.require_backend()
        objects=[]
        for name in ASSETS:
            (root/name).mkdir()
            source=emitter(name,(0,0,0),life=FIRST+PERIOD+5)
            source["settings"].update(ID_NX_EMITTER_EMITTYPE="SHOT",
                ID_NX_EMITTER_SHOT_COUNT=population(name),ID_NX_EMITTER_SHOT_START=2,
                ID_NX_EMITTER_SHOT_DURATION=1)
            objects.append(source)
        objects.append({"type":"NX_QUESTION","name":"Periodic plasma motion"})
        recipe={"name":"Spectral plasma studies","fps":60,"frame_end":FIRST+PERIOD,"objects":objects}
        save("recipe.json",recipe)
        nx.build(recipe)
        scene=bpy.context.scene
        handler=nx.module("handlers.pipeline")
        handler.ensure_pipeline_for_scene(scene)
        handler.sync_all_objects(scene)
        indices.extend(handler.get_emitter_index(scene,scene.objects[n]) for n in ASSETS)
        assert len(set(indices))==len(indices)
        code=shader(indices)
        (root/"motion.glsl").write_text(code,encoding="utf-8")
        result=nx.script("Periodic plasma motion",code)
        if not result["applied"]:
            raise RuntimeError(str(result))
        nx.save_scene(root/"spectral-plasma.blend")
        nexus_snapshot.capture=capture
        nx.start(root/"simulation",frames=(2,FIRST+PERIOD),timeout=1200,
                 witness={"objects":list(ASSETS),"frames":list(range(FIRST,FIRST+PERIOD+1))})
        bpy.app.timers.register(finish,first_interval=.5)
    except Exception:
        nexus_snapshot.capture=original
        save("error.json",{"error":traceback.format_exc()})
        bpy.ops.wm.quit_blender()


bpy.app.timers.register(start,first_interval=4)
