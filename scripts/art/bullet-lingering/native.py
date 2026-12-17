"""Bake target-attached particle anchors with NeXus in a private Blender window."""
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

import addon_utils
import bpy
import numpy as np

ROOT = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
ROOT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(Path.home() / ".codex/skills/blender-nexus/scripts"))
import nexus_runtime as nx
import nexus_snapshot

PERIODS = {"cryo": 72, "arc": 48, "hexafluoride": 96, "compound": 48,
           "corrosive": 72, "oxyfluoride": 48, "morphium": 96, "neutron": 72}
SNOWFALL = "--cryo-snowfall" in sys.argv
INK = "--corrosive-ink" in sys.argv
VARIANTS = "--particle-variants" in sys.argv
ARC_DENSITY = "--november-arc-density" in sys.argv
DETAIL = "--selected-detail" in sys.argv
KINETIC = "--kinetic" in sys.argv
TEAL = "--teal-folds" in sys.argv
DISCHARGE = "--compound-discharge" in sys.argv
REACTIONS = "--material-reactions" in sys.argv or KINETIC or TEAL or DISCHARGE
SELECTED = "--selected-motion" in sys.argv or DETAIL
SLOTS = 1024 if VARIANTS or ARC_DENSITY or SELECTED else 32
if DISCHARGE:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    import compound_volleys
    PERIODS={"compound":compound_volleys.PERIOD}
elif TEAL:
    PERIODS=dict.fromkeys(("roll","split","veil"),84)
elif KINETIC:
    PERIODS={"compound":72,"neutron":144,"morphium":144}
elif REACTIONS:
    PERIODS={"hexafluoride":96,"compound":72,"neutron":72,"morphium":96}
elif SELECTED:
    PERIODS = {"hexafluoride":96,"compound":48,"neutron":72,"oxyfluoride":96,"morphium":96,"arc":48}
    if DETAIL: PERIODS={key:PERIODS[key] for key in ("compound","oxyfluoride","arc")}
elif ARC_DENSITY:
    PERIODS = {"arc":48}
elif VARIANTS:
    PERIODS = {f"{name}-{v}":period for name,period in
               (("hexafluoride",96),("compound",48),("neutron",72),
                ("oxyfluoride",48),("morphium",96),("arc",48)) for v in ("a","b")}
elif SNOWFALL:
    PERIODS = {"cryo": 216}
elif INK:
    PERIODS = {"corrosive": 240}
WARM = 24
TOTAL = WARM + (54 if ARC_DENSITY else max(PERIODS.values()) if VARIANTS or SELECTED or REACTIONS else max(181,max(PERIODS.values())))
poses = {k: [] for k in PERIODS}
GROUPS={"hexafluoride":3072,"compound":1024,"neutron":1024,"morphium":1024} if REACTIONS else dict.fromkeys(PERIODS,SLOTS)
if KINETIC: GROUPS={"compound":2048,"neutron":1024,"morphium":1024}
if TEAL: GROUPS=dict.fromkeys(PERIODS,2048)
if DISCHARGE: GROUPS={"compound":compound_volleys.PARTICLES}
EMITTERS = {"selected media":sum(GROUPS.values())} if SELECTED or REACTIONS else dict.fromkeys(PERIODS,SLOTS)
started = time.monotonic()
original_capture = nexus_snapshot.capture


def capture(scene, names):
    handler, native = nx.module("handlers.pipeline"), nx.module("libs.theron")
    compact=(VARIANTS or SELECTED or REACTIONS) and scene.frame_current not in (WARM,TOTAL)
    if compact:
        state=handler._scenes.get(handler.scene_key(scene))
        expected=handler._blender_to_theron_frame(scene)
        assert state and state.executed_for_frame==expected and state.copy_mode=="GPU_CPU"
        row={"frame":scene.frame_current,"native_frame":expected,"objects":{}}
    else:
        row=original_capture(scene,names)
    for key in names:
        handle = handler.get_nexus_obj_handle(scene, scene.objects[key])
        count = native.get_emitter_particle_count(handle)
        assert count == EMITTERS[key], (key, count)
        def channel(name):
            prop = getattr(native.TrParticleProperty, "TR_PARTICLE_PROPERTY_" + name)
            dtype = np.dtype(native.PARTICLE_PROPERTY_TYPES[prop])
            ptr = native.get_emitter_particle_data(handle, prop)
            return native.address_to_ndarray(ptr.value, dtype.base, (count, *dtype.shape)).copy()
        ids = channel("ID").ravel()
        if SELECTED or REACTIONS:
            local=ids.astype(np.int64)%count
            order=np.argsort(local)
            assert np.array_equal(local[order],np.arange(count))
            groups=channel("POSITION")[order,:3]
            if DISCHARGE and scene.frame_current==WARM+compound_volleys.VOLLEYS[0].start:
                assert groups[944:1024,2].min()>.9, "Compound field did not fire at the first contact"
            offset=0
            for family,length in GROUPS.items():
                poses[family].append(groups[offset:offset+length])
                offset+=length
            if compact:
                row["objects"][key]={"count":count,"xyz_sha256":hashlib.sha256(groups.tobytes()).hexdigest()}
            continue
        if ARC_DENSITY:
            slots=(ids.astype(np.int64)-1)%SLOTS
            order=np.argsort(slots)
            assert np.array_equal(slots[order],np.arange(SLOTS))
        else:
            order = np.argsort(ids % SLOTS if SNOWFALL or INK or VARIANTS else ids)
        if VARIANTS:
            assert np.array_equal(ids[order] % SLOTS, np.arange(SLOTS)), key
        coords=channel("POSITION")[order,:3]
        poses[key].append(coords)
        if compact:
            row["objects"][key]={"count":count,"xyz_sha256":hashlib.sha256(coords.tobytes()).hexdigest()}
    return row


def simulate():
    objects = []
    for key,count in EMITTERS.items():
        objects.append(dict(name=key, type="NX_EMITTER", settings={
            "ID_NX_EMITTER_EMITTYPE":"SHOT", "ID_NX_EMITTER_SHOT_START":2,
            "ID_NX_EMITTER_SHOT_DURATION":1, "ID_NX_EMITTER_SHOT_COUNT":count,
            "ID_NX_EMITTER_FULL_LIFETIME":True, "ID_NX_EMITTER_SPEED":0,
            "ID_NX_EMITTER_SHAPE_RECT_W":0.002, "ID_NX_EMITTER_SHAPE_RECT_H":0.002,
            "create_point_cloud":True, "point_cloud_props":"ALL"}))
    objects.append(dict(name="Attached material motion",type="NX_QUESTION",
                        settings={"ID_NX_QUESTION_ITERATIONS":1,"ID_NX_QUESTION_ITERATION_WEIGHT":100.}))
    nx.build(dict(name="Attached magazine reactions",fps=60,frame_start=1,frame_end=TOTAL,objects=objects))
    scene = bpy.context.scene
    handler = nx.module("handlers.pipeline")
    timing, rate = nx.module("libs.nexus_time"), nx.module("libs.nexus_rate")
    timing.update_fps_cache(scene)
    for key in EMITTERS:
        p=scene.objects[key].nexus_modifier
        for field in ("ID_NX_EMITTER_SHOT_START","ID_NX_EMITTER_SHOT_DURATION"):
            timing.set_prop_time_mode(p,field,"FRAMES")
        rate.set_rate_mode(p,"ID_NX_EMITTER_SHOT_COUNT","PER_FRAME")
    assert handler.ensure_pipeline_for_scene(scene)
    handler.sync_all_objects(scene)
    clauses = []
    for i,(key,period) in enumerate(PERIODS.items()):
        if SELECTED or REACTIONS: break
        index = handler.get_emitter_index(scene,scene.objects[key])
        clauses.append(f"if(particle.emitter=={index}){{ family={i}; period={period}.0; }}")
    code = "int family=0;float period=48.0;\n"+"\n".join(clauses)+"""
float t=6.2831853*(doc.time*60.0-24.0)/period;
float n=mod(float(particle.id),32.0);
float h=fract(n*.618034+.172);
float a=n*2.399963;
float r=.14+.56*sqrt((n+.5)/32.0);
vec2 peg=r*vec2(cos(a),.75*sin(a));
vec2 p=peg;
if(family==0) p=peg*(.86+.14*cos(t+a))+vec2(.025*sin(t+n),.02*cos(t+n));
if(family==1) p=peg+vec2(.08*sin(3.0*t+a),.06*cos(4.0*t-n));
if(family==2) p=vec2(.80*(h-.5)+.17*sin(t+a),.16*sin(a)+.24*sin(t+a*.5));
if(family==3) p=peg+vec2(.018*cos(t+a),.014*sin(t-n));
if(family==4) p=peg+vec2(.045*sin(t+a),.08*cos(t+a));
if(family==5) p=vec2(peg.x,.68*peg.y)+.06*vec2(cos(t+a),sin(2.0*t+n));
if(family==6) p=vec2(.57*cos(a+t+.25*sin(2.0*t)),.38*sin(2.0*a+2.0*t+.52*sin(t)));
if(family==7) p=peg+.06*vec2(cos(t+n),sin(2.0*t+n));
particle.velocity=vec3(p-particle.position.xy,-particle.position.z)*min(60.0,1.0/max(doc.delta,.00001));
"""
    if DISCHARGE:
        code=Path(__file__).with_name("compound-discharge.glsl").read_text()
        code=code.replace("/* VOLLEY_PARAMETERS */",compound_volleys.shader_parameters())
    elif TEAL:
        code=Path(__file__).with_name("teal-folds.glsl").read_text()
    elif REACTIONS:
        code=Path(__file__).with_name("material-reactions.glsl").read_text()
        if KINETIC:
            code=("int rank=int(mod(float(particle.id),4096.));\n"
                  "int family=rank<2048?1:(rank<3072?2:3);\n"
                  "int id=rank<2048?rank:rank%1024;\n"+code[code.index("float n="):])
            kinetic=Path(__file__).with_name("kinetic.glsl").read_text()
            code=code.replace("particle.velocity=",kinetic+"\nparticle.velocity=")
    elif ARC_DENSITY or SELECTED:
        sys.path.insert(0,str(Path(__file__).resolve().parent))
        from forms import ARC_HOPS
        hops="\n".join(f"if(tick>={start}){{ hop={i};start={start};source={a};target={b};pilot={pilot};travel={travel};bend={bend}; }}"
                       for i,(start,a,b,pilot,travel,bend) in enumerate(ARC_HOPS))
        code=Path(__file__).with_name("november-arc-density.glsl").read_text().replace("/* HOPS */",hops)
        if SELECTED:
            here=Path(__file__).parent
            # All materials share one point cloud and one native readback per tick.
            # Only include the archived code actually used by the selected motifs.
            arc=code.replace("float(particle.id)-1.0","float(particle.id)")
            arc=arc[:arc.index("    int strand=id%6;")]+(here/"plasma-forks.glsl").read_text()+arc[arc.index("\n}\nparticle.velocity="):]
            original=(here/"particle-variants.glsl").read_text()
            intro=original[original.index("int slot="):original.index("    if(freeGroup){")]
            intro=intro.replace("if(family==0){","if(family==0 && !freeGroup){").replace("alt?.63:.47",".47")
            other=intro+"\n}\n"+(here/"selected-motion.glsl").read_text()+original[original.index("particle.velocity="):]
            periods=",".join(str(p)+"." for p in PERIODS.values())
            families=("hexafluoride","compound","neutron","oxyfluoride","morphium","arc")
            types=",".join(str(families.index(key)) for key in PERIODS)
            code=(f"int group=int(mod(float(particle.id),{len(PERIODS)*SLOTS}.))/{SLOTS};\n"
                  f"int families[{len(PERIODS)}]=int[{len(PERIODS)}]({types});int family=families[group];\n"
                  f"float periods[{len(PERIODS)}]=float[{len(PERIODS)}]({periods});\nfloat period=periods[group];\n"
                  +"if(family==5){\n"+arc+"\n}else{\n"+other+"\n}")
    elif VARIANTS:
        code = "int kind=0;float period=48.0;\n" + "\n".join(
            clause.replace("family=", "kind=") for clause in clauses)
        code += "\n" + Path(__file__).with_name("particle-variants.glsl").read_text()
    elif SNOWFALL:
        code = Path(__file__).with_name("snowfall.glsl").read_text()
    elif INK:
        code = Path(__file__).with_name("corrosive-ink.glsl").read_text()
    assert nx.script("Attached material motion",code)["applied"]
    (ROOT/"field.glsl").write_text(code)
    nx.save_scene(str(ROOT/"source.blend"))
    nexus_snapshot.capture=capture
    nx.start(str(ROOT/"simulation"),timeout=3600 if SELECTED or REACTIONS else 1200,
             witness={"objects":list(EMITTERS),"frames":list(range(WARM,TOTAL+1))})


def tick():
    try:
        if not (ROOT/"simulation/job.json").exists():
            if not addon_utils.check(nx.MODULE)[1]:
                addon_utils.enable(nx.MODULE,default_set=False,persistent=False)
            if not nx.module("libs.theron").is_initialized():
                if time.monotonic()-started>90: raise RuntimeError("NeXus did not initialize")
                return 1.
            assert nx.doctor()["version_supported"]
            simulate()
            return 1.
        job=nx.status(str(ROOT/"simulation"))
        if job["state"]=="running": return 1.
        assert job["state"]=="complete" and job["resources_restored"], job.get("error")
        for key,frames in poses.items():
            arr=np.asarray(frames)
            assert arr.shape==(TOTAL-WARM+1,GROUPS[key],3) and np.isfinite(arr).all()
            assert np.max(np.abs(arr[8]-arr[9]))>0.0005
            np.save(ROOT/(key+".npy"),arr)
        if TEAL:
            # Three solver banks run in parallel. Their surface particles share
            # a rest pose, so successive passages join in one game animation.
            ordered=[np.asarray(poses[key]) for key in PERIODS]
            for i,bank in enumerate(ordered):
                assert np.max(np.abs(bank[-1,:768]-ordered[(i+1)%3][0,:768]))<.001
            np.save(ROOT/"hexafluoride.npy",np.concatenate([b[:-1] for b in ordered]+[ordered[0][:1]]))
        (ROOT/"periods.json").write_text(json.dumps(PERIODS))
    except Exception:
        (ROOT/"failure.txt").write_text(traceback.format_exc())
    nexus_snapshot.capture=original_capture
    bpy.ops.wm.quit_blender()
    return None


bpy.context.preferences.use_preferences_save=False
bpy.context.preferences.filepaths.use_auto_save_temporary_files=False
bpy.app.timers.register(tick,first_interval=1.)
