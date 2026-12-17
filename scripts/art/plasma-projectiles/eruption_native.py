"""Bake the three branching soil plumes in a private NeXus GPU session."""
from pathlib import Path
import json
import sys
import traceback

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(Path.home()/".codex/skills/blender-nexus/scripts"),
              str(HERE.parents[2]/".codex/esir/asset-generators/bullet-visuals")]
import nexus_runtime as nx
import nexus_snapshot
from nexus_simulate import emitter

ROOT=Path(sys.argv[sys.argv.index("--")+1]).resolve()
ROOT.mkdir(parents=True,exist_ok=False)
COUNT=65536
POSES=list(range(4,166,2))
NAME="Rupture soil"
prior=nexus_snapshot.capture
identity=None


def field():
    anchors=json.loads((HERE.parents[2]/"output/plasma-projectiles/ground-final/pack.json").read_text())["families"]["fractured-helios"]["anchors"]
    code="float tick=floor(doc.time*60.+.5)-2.;\nuint seed=uint(particle.id), word=0u;\n"
    for letter in "abcdefghijklm":
        code+=("seed=seed*747796405u+2891336453u;word=((seed>>((seed>>28u)+4u))^seed)*277803737u;"
               f"float {letter}=float(((word>>22u)^word)>>8u)/16777216.;\n")
    for i,(x,y) in enumerate(anchors):
        code+=("vec2 axis=" if i==0 else f"if(arm=={i}.) axis=")+f"normalize(vec2({x},{y}));\n"
        if i==0:code+="float arm=floor(a*3.);\n"
    return code+"""
vec2 side=vec2(-axis.y,axis.x);
float branch=b<.47 ? -1. : 1.;
float station=floor(c*15.)/14.;
float cohort=1.+floor(c*15.)+arm*43.+(branch+1.)*13.;
float phase=fract(sin(cohort*72.113)*4189.91);
float cell=fract(sin(cohort*61.174)*739.43);
float age=tick-(4.+arm*6.+27.*station+phase*4.+d*4.);
float life=65.+15.*station+15.*cell+9.*e;
float u=clamp(age/life,0.,1.);
float front=1.-exp(-4.2*u);
float fork=smoothstep(.17,.84,station);
float r=1.+4.5*station+front*(2.+3.6*station+1.25*phase);
float arc=branch*fork*(.3+2.65*front)+.44*sin(4.7*station+arm);
float width=(.31+.74*front+.23*station)*(.78+.42*cell);
float roll=6.28318*f+u*(3.4+1.5*phase);
float localx=(g+h+i-1.5)*width*1.55;
float localy=(j+k+l-1.5)*width*1.95;
float cloud=sin(3.14159*min(1.,u*1.06));
float vortex=(.15+width*.65)*(.4+.60*e);
vec2 pos=axis*(r+localx+.45*vortex*cos(roll))+side*(arc+localy+vortex*sin(roll));
float z=max(.025, (.14+.52*phase+1.65*cloud)*(.34+.94*g)
              +vortex*.8*(1.+cos(roll))*(1.-u)+.4*(d-.5))*(1.-.82*smoothstep(.5,1.,u));
// A thinner overturning lip precedes the turbulent body. Break the lip at the fork.
if(m>.68){
    float fan=(g-.5)*(.6+station*2.8)*front;
    float ridge=roll*.75+fan*1.4+cell;
    pos=axis*(r+1.0*front+.42*width*cos(ridge)+localx*.34)
        +side*(arc+fan+localy*.45);
    z=max(.035,(.30+1.7*cloud+.88*width*sin(ridge)+.24*(j-.5))*(1.-.82*u));
}
float envelope=smoothstep(0.,8.,age)*(1.-smoothstep(.35,1.,u));
float size=(.058+.083*h+.055*cloud)*sqrt(max(envelope,0.));
particle.velocity=(vec3(pos,z)-particle.position)*60.;
particle.radius=size;
particle.color=vec3(.6+.4*cell,.56+.44*e,.40+.6*cloud);
"""


def capture(scene,names):
    global identity
    api=nx.module("libs.theron")
    handler=nx.module("handlers.pipeline")
    state=handler._scenes[handler.scene_key(scene)]
    assert state.copy_mode=="GPU_CPU" and state.executed_for_frame==handler._blender_to_theron_frame(scene)
    handle=handler.get_nexus_obj_handle(scene,scene.objects[NAME])
    assert api.get_emitter_particle_count(handle)==COUNT
    def channel(name):
        prop=getattr(api.TrParticleProperty,"TR_PARTICLE_PROPERTY_"+name)
        dtype=np.dtype(api.PARTICLE_PROPERTY_TYPES[prop])
        ptr=api.get_emitter_particle_data(handle,prop)
        assert ptr and ptr.value
        return api.address_to_ndarray(ptr.value,dtype.base,(COUNT,*dtype.shape))
    ids=channel("ID").ravel()
    order=np.argsort(ids)
    if identity is None:identity=ids[order].copy()
    assert np.unique(identity).size==COUNT and np.array_equal(ids[order],identity)
    radius=channel("RADIUS").ravel()
    use=order[radius[order]>.001]
    values=np.column_stack((channel("POSITION")[use,:3],radius[use],channel("COLOR")[use,0]))
    assert np.isfinite(values).all()
    t=scene.frame_current-POSES[0]
    np.save(ROOT/f"{t:03}.npy",values.astype(np.float16))
    return {"tick":t,"visible":len(use)}


def fail():
    (ROOT/"error.txt").write_text(traceback.format_exc())
    nexus_snapshot.capture=prior
    bpy.ops.wm.quit_blender()


def finish():
    if nx._ACTIVE:return .5
    try:
        job=nx.status(ROOT/"simulation")
        assert job["state"]=="complete" and job["resources_restored"],job.get("error")
        samples=[f["native_witness"] for f in job["frames"] if f.get("native_witness")]
        assert len(samples)==len(POSES) and samples[-1]["visible"]==0
        assert max(s["visible"] for s in samples)>.9*COUNT
        (ROOT/"complete.json").write_text(json.dumps(dict(particles=COUNT,poses=samples),indent=2))
        nexus_snapshot.capture=prior
        bpy.ops.wm.quit_blender()
    except Exception:fail()


def start():
    try:
        (ROOT/"environment.json").write_text(json.dumps(nx.doctor(),default=str,indent=2))
        nx.require_backend()
        obj=emitter(NAME,(0,0,0),life=180)
        obj["settings"].update(ID_NX_EMITTER_EMITTYPE="SHOT",ID_NX_EMITTER_SHOT_COUNT=COUNT,
            ID_NX_EMITTER_SHOT_START=2,ID_NX_EMITTER_SHOT_DURATION=1,create_point_cloud=False)
        nx.build(dict(name="Threefold soil eruption",fps=60,frame_end=POSES[-1],
                      objects=[obj,{"name":"Rolling fracture fronts","type":"NX_QUESTION"}]))
        script=field()
        (ROOT/"motion.glsl").write_text(script)
        result=nx.script("Rolling fracture fronts",script)
        assert result["applied"],result
        nx.save_scene(ROOT/"threefold-dust.blend")
        nexus_snapshot.capture=capture
        nx.start(ROOT/"simulation",frames=(2,POSES[-1]),timeout=360,witness={"objects":[NAME],"frames":POSES})
        bpy.app.timers.register(finish,first_interval=.5)
    except Exception:fail()


bpy.app.timers.register(start,first_interval=4.)
