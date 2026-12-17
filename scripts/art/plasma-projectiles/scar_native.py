"""Replay the source release and record an actual NeXus floor solve by particle ID."""
import argparse
import json
from pathlib import Path
import sys
import traceback
import time

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(Path.home()/".codex/skills/blender-nexus/scripts"),
              str(HERE.parents[2]/".codex/esir/asset-generators/bullet-visuals")]
import nexus_runtime as nx
import nexus_snapshot
from nexus_simulate import emitter
from spectral_motion import TITLES,shader

parser=argparse.ArgumentParser()
parser.add_argument("root",type=Path)
parser.add_argument("--source",type=Path,default=Path("D:/ESIR/plasma-turret-27t-64px/native"))
parser.add_argument("--pilot",action="store_true")
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
ROOT=args.root.resolve()
ROOT.mkdir(parents=True,exist_ok=False)
COUNT=4096 if args.pilot else 393216
LAST=83
FAMILIES=list(TITLES)
NAMES=[f+"-impact" for f in FAMILIES]
prior_capture=nexus_snapshot.capture
records={}


def write(name,obj):
    (ROOT/name).write_text(json.dumps(obj,indent=2),encoding="utf8")


def contact_shader(indices):
    original=shader(indices,NAMES,full_blast=True)
    # Two exact adjacent source poses per ID initialize full release velocity.
    # Each ID has a deterministic release epoch, decorrelated from its angle.
    source=original.replace("float phase=clamp((tick-2.0)/191.0,0.0,1.0);","")
    choose="float sourceTick=57.0+floor(45.0*h);"
    fast=" || ".join("particle.emitter=="+str(indices[i]) for i in (2,3,5))
    choose+=f"if({fast}){{sourceTick=37.0+floor(33.0*h);}}"
    if not args.pilot:
        choose+="if(l>.80){sourceTick+=floor(30.0+16.0*k);}"
    source=source.replace("vec3 p=vec3",choose+"\nfloat phase=(sourceTick+min(tick-3.0,0.0))/191.0;\nvec3 p=vec3")
    body="""
if(tick<=3.0){
 p.z+=4.8;
 particle.velocity=(p-particle.position)*60.0;
 particle.radius=max(.006,rad);
 particle.color=tint;
}else{
 vec3 pos=particle.position;
 vec3 v=particle.velocity;
 float step=tick-3.0;
 vec2 outDir=pos.xy/max(.12,length(pos.xy));
 vec2 tangent=vec2(-outDir.y,outDir.x);
 bool ground=pos.z < particle.radius+.065;
 if(step<1.5){v.xy*=.22;v.z=clamp(v.z,-7.0,4.0);}
 v.z-=.86;
 v.xy*=ground?.87:.975;
 float grain=.25+.75*k;
 float rem=clamp((76.-step)/52.,0.,1.);
 if(ground){
    FAMILY_MOTION
    if(length(pos.xy)>12.95){v.xy-=outDir*max(0.,dot(v.xy,outDir))*.96;}
 }
 if(step>=77.){v.xy=vec2(0.);}
 particle.velocity=v;
}
"""
    # Persistent near-ground currents only; native collider owns normal response.
    currents=[
        "if(m<.49){v.xy*=.40;}else{v.xy+=vec2(.035,-.63)*grain*rem;}",
        "if(k<.36){v.xy*=.44;}else{v.xy+=tangent*(.43+.24*h)*rem;}",
        "if(m<.39){v.xy*=.37;}else{v.xy+=(tangent*.89+outDir*.10)*grain*rem;}",
        "if(k<.41){v.xy*=.42;}else{v.xy+=(outDir*.47+tangent*(k-.5)*.52)*rem;}",
        "if(step>43.&&h<.53){v.xy*=.21;}else{v.xy+=(step<43.?outDir*.55:-outDir*.72)*grain*rem;}",
        "if(length(pos.xy)>6.2&&k<.51){v.xy*=.36;}else{v.xy+=(outDir*.41+tangent*.28)*grain*rem;}",
    ]
    motion="\n".join(f"if(particle.emitter=={idx}){{{c}}}" for idx,c in zip(indices,currents))
    return source[:source.index("particle.velocity=(p-particle.position)")]+body.replace("FAMILY_MOTION",motion)


def capture(scene,labels):
    api=nx.module("libs.theron")
    handler=nx.module("handlers.pipeline")
    state=handler._scenes[handler.scene_key(scene)]
    assert state.copy_mode=="GPU_CPU" and state.executed_for_frame==handler._blender_to_theron_frame(scene)
    step=scene.frame_current-3
    totals={}
    for label in labels:
        handle=handler.get_nexus_obj_handle(scene,scene.objects[label])
        n=api.get_emitter_particle_count(handle)
        assert n==COUNT,(label,n)
        def channel(key):
            prop=getattr(api.TrParticleProperty,"TR_PARTICLE_PROPERTY_"+key)
            dtype=np.dtype(api.PARTICLE_PROPERTY_TYPES[prop])
            address=api.get_emitter_particle_data(handle,prop)
            return api.address_to_ndarray(address.value,dtype.base,(n,*dtype.shape))
        ids=channel("ID").ravel()
        low=int(ids.min())
        ix=ids-low
        folder=ROOT/label
        pos=np.empty((n,3),np.float32)
        pos[ix]=channel("POSITION")[:,:3]
        if step==0:
            expected=np.load(args.source/label/"ids.npy")
            assert np.array_equal(np.sort(ids),np.arange(low,low+n))
            if not args.pilot:
                assert np.array_equal(expected,np.arange(low,low+n)),label
            release=np.empty((n,10),np.float32)
            release[ix]=np.column_stack((channel("POSITION")[:,:3],channel("VELOCITY")[:,:3],
                                         channel("RADIUS").ravel(),channel("COLOR")[:,:3]))
            np.save(folder/"ids.npy",np.arange(low,low+n,dtype=np.int32))
            np.save(folder/"release.npy",release)
            records[label]={"contact":np.full(n,-1,np.int16),"rad":release[:,6]}
        observed=records[label]
        touch=pos[:,2] <= observed["rad"]+.045
        first=touch & (observed["contact"]<0)
        observed["contact"][first]=step
        if step%2==0:
            np.save(folder/f"pose-{step:02}.npy",pos.astype(np.float16))
        if step==LAST-3:
            np.save(folder/"contact.npy",observed["contact"])
        totals[label]={"contact":int(np.count_nonzero(observed["contact"]>=0)),
                       "floor":round(float(pos[:,2].min()),4),
                       "max_r":round(float(np.hypot(pos[:,0],pos[:,1]).max()),3)}
    return totals


def finish():
    if nx._ACTIVE:
        return .45
    try:
        result=nx.status(ROOT/"simulation")
        assert result["state"]=="complete" and result["resources_restored"],result.get("error")
        witness=result["frames"][-1]["native_witness"]
        for label,row in witness.items():
            assert row["contact"] >= .96*COUNT,(label,row)
        write("complete.json",{"count_per_family":COUNT,"families":FAMILIES,"last_step":LAST-3,
               "sample_stride":2,"release_columns":["x","y","z","vx","vy","vz","radius","r","g","b"],
               "final_witness":witness})
    except Exception:
        write("error.json",{"error":traceback.format_exc()})
    nexus_snapshot.capture=prior_capture
    bpy.ops.wm.quit_blender()


def advance():
    # A minimized Blender window can throttle individual timer events. Execute
    # ready phases in a bounded burst. Each native frame still passes through
    # the managed readiness, witness, resource and cancellation checks.
    deadline=time.monotonic()+.65
    while nx._ACTIVE and time.monotonic()<deadline:
        before=(nx._ACTIVE["phase"],nx._ACTIVE["next"])
        delay=nx._tick()
        if not nx._ACTIVE:
            return None
        after=(nx._ACTIVE["phase"],nx._ACTIVE["next"])
        if after==before or before[0]=="initialize":
            return delay
    return .01


def start():
    try:
        write("environment.json",nx.doctor())
        nx.require_backend()
        objects=[]
        for label in NAMES:
            (ROOT/label).mkdir()
            obj=emitter(label,(0,0,5),life=LAST+12)
            obj["settings"].update(ID_NX_EMITTER_EMITTYPE="SHOT",ID_NX_EMITTER_SHOT_COUNT=COUNT,
                ID_NX_EMITTER_SHOT_START=2,ID_NX_EMITTER_SHOT_DURATION=1,create_point_cloud=False)
            objects.append(obj)
        field="Release and substrate flow"
        objects.extend([{"name":field,"type":"NX_QUESTION"},
            {"name":"Scar substrate","type":"PLANE","scale":[22,22,22]},
            {"name":"Ground contact","type":"NX_COLLIDER","settings":{"collider_objects":[{
                 "obj":{"object":"Scar substrate"},"ID_NX_COLLIDER_BOUNCE":8.0,"ID_NX_COLLIDER_FRICTION":6.0}]}}])
        recipe={"name":"Molten glass landing studies","fps":60,"frame_end":LAST,"objects":objects}
        write("recipe.json",recipe)
        nx.build(recipe)
        scene=bpy.context.scene
        handler=nx.module("handlers.pipeline")
        handler.ensure_pipeline_for_scene(scene)
        handler.sync_all_objects(scene)
        indices=[handler.get_emitter_index(scene,scene.objects[n]) for n in NAMES]
        source=contact_shader(indices)
        (ROOT/"motion.glsl").write_text(source)
        status=nx.script(field,source)
        assert status["applied"],status
        nx.save_scene(ROOT/"scar-contact.blend")
        nexus_snapshot.capture=capture
        nx.start(ROOT/"simulation",frames=(2,LAST),timeout=7200,
                 witness={"objects":NAMES,"frames":list(range(3,LAST+1))})
        if not args.pilot:
            bpy.app.timers.unregister(nx._tick)
            bpy.app.timers.register(advance,first_interval=.25)
        bpy.app.timers.register(finish,first_interval=.5)
    except Exception:
        write("error.json",{"error":traceback.format_exc()})
        bpy.ops.wm.quit_blender()


bpy.app.timers.register(start,first_interval=3)
