"""Capture original NeXus APIC particles and the native mesher over hidden obstacles."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import uuid

import bpy
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from nexus_bake import Bake, CHANNELS, EMITTER, POPULATIONS, nx, nexus_snapshot, sha256, write_json
from suture_layout import bank,nozzle,station

SURFACE="Native blood isosurface"
FLUID_CHANNELS = {key:token for key,token in CHANNELS.items() if key != "density"}
FLUID_CHANNELS["velocity"] = "VELOCITY"


def shape(kind,name,xyz,size,rotation=(0,0,0)):
    return dict(type=kind,name=name,location=list(xyz),scale=list(size),rotation_euler=list(rotation))


def recipe(frames,no_crown):
    inlet=nozzle(18)
    emitter={"type":"NX_EMITTER","name":EMITTER,"location":inlet.tolist(),"rotation_euler":[1.69,0,-.09],
        "settings":{"ID_NX_EMITTER_SHAPE":"DISC","ID_NX_EMITTER_SHAPE_RADIUS":.143,
        "ID_NX_EMITTER_SUBFRAME_EMIT":False,"ID_NX_EMITTER_SHAPE_ANGLE":.09,"ID_NX_EMITTER_RADIUS":.0095,
        "ID_NX_EMITTER_BIRTHRATE":96000,"ID_NX_EMITTER_SPEED":2.85,"ID_NX_EMITTER_SPEED_VAR":.23,
        "ID_NX_EMITTER_FULL_LIFETIME":False,
        "ID_NX_EMITTER_LIFETIME":80,"ID_NX_EMITTER_EMIT_ALL":False,"create_point_cloud":True,"point_cloud_props":"ALL"}}
    sill=shape("UV_SPHERE","Tissue sill",[-.03,.20,1.40],[.88,.40,.115],[.31,-.31,.03])
    crown=shape("UV_SPHERE","Low asymmetric crown",[-.30,-.055,1.38],[.10,.155,.155],[.20,.12,.33])
    floor=shape("CUBE","Receiving paving",[0,-1.2,-.15],[5,5,.15],[.013,-.012,0])
    paver=shape("UV_SPHERE","Raised paving joint",[-.44,-.70,.017],[.12,.39,.068],[0,0,-.45])
    obstacles=[sill,floor,paver] if no_crown else [sill,crown,floor,paver]
    collision={"type":"NX_COLLIDER","name":"Hidden contacts","settings":{"collider_objects":[
        {"obj":{"object":o["name"]},"ID_NX_COLLIDER_BOUNCE":0.0,"ID_NX_COLLIDER_FRICTION":7} for o in obstacles]}}
    fluid={"type":"NX_FLUIDS","name":"Blood APIC","location":[0,-.6,1.52],"settings":{
        "ID_XPFLUIDGPU_SOLVER_CHOICE":"APIC","ID_NX_FLIPFLUIDS_VOXELSIZE":.042,
        "ID_NX_FLIPFLUIDS_VISCOSITY":.72,"ID_NX_FLIPFLUIDS_SURFACETENSION":.94,
        "ID_NX_FLIPFLUIDS_MAXSUBSTEPS":6,"fluids_flip_domain_size":[8,8,4.4],
        **{"ID_NX_FLIPFLUIDS_WALLS_"+axis+side:"OPEN" for axis in "XYZ" for side in ("PLUS","MINUS")}}}
    mesher={"type":"NX_MESHER","name":SURFACE,"settings":{"ID_NX_MESHER_GRID_SIZE":.026,
        "ID_NX_MESHER_SURFACE_SIZE_MODE":"ID_NX_MESHER_SURFACE_SIZE_MODE_FIXED","ID_NX_MESHER_SURFACE_SIZE":.036,
        "ID_NX_MESHER_POLY_TYPE":"ID_NX_MESHER_POLY_TYPE_TRIS",
        "mesher_layers":[{"item_type":"ID_NX_MESHER_LAYER_TYPE_EMITTER","obj":{"object":EMITTER}}]}}
    return {"name":"Hanging Tear - physically solved blood","fps":60,"frame_start":1,"frame_end":frames,
        "objects":[emitter,{"type":"NX_GRAVITY","name":"Gravity"},*obstacles,collision,fluid,mesher]}


class FluidBake(Bake):
    body_lift=0.
    last_emission=394

    def delivery(self):
        return ((1,96000),(113,96000),(125,64500),(144,92000),(169,57000),
                (194,89500),(212,71500),(243,94000),(272,63000),(294,89800),
                (324,59500),(342,83000),(361,58000),(380,16000),(394,1300))

    def configure_outlet(self,props):
        pass

    def animate_guides(self):
        pass

    def speed(self,tick):
        return 2.55+.68*np.sin(.091*tick+.5*np.sin(.063*tick))+.41*np.sin(.193*tick+1.)

    def inlet(self,tick):
        position=nozzle(tick)
        position[2]+=self.body_lift
        return position

    def specification(self):
        return recipe(self.frames,self.no_crown)

    def __init__(self,root,frames,no_crown):
        super().__init__(root,POPULATIONS[128000],frames)
        self.no_crown=no_crown
        self.arrays={key:[] for key in FLUID_CHANNELS}
        self.origin=self.inlet(18).astype(np.float32)
        self.meshdir=self.run/"liquid"
        self.meshdir.mkdir()
        self.meshrows={}
        self.capture_hash=sha256(Path(sys.modules[type(self).__module__].__file__))
        self.layout_hash=sha256(HERE/"suture_layout.py")

    def start(self):
        spec=self.specification()
        write_json(self.run/"recipe.json",spec)
        nx.build(spec)
        emitter=bpy.context.scene.objects[EMITTER]
        props=emitter.nexus_modifier
        for key,value in {"ID_NX_EMITTER_EMIT_START":16,"ID_NX_EMITTER_EMIT_END":self.last_emission,"ID_NX_EMITTER_LIFETIME":80}.items():
            nx.module("libs.nexus_time").set_prop_time_mode(props,key,"FRAMES")
            nx.assign(props,{key:value})
        for tick in range(self.frames):
            emitter.location=self.inlet(tick).tolist()
            emitter.keyframe_insert(data_path="location",frame=tick+1)
            props.ID_NX_EMITTER_SPEED=float(self.speed(tick))
            props.keyframe_insert(data_path="ID_NX_EMITTER_SPEED",frame=tick+1)
        self.configure_outlet(props)
        self.animate_guides()
        for f,rate in self.delivery():
            props.ID_NX_EMITTER_BIRTHRATE=rate
            props.keyframe_insert(data_path="ID_NX_EMITTER_BIRTHRATE",frame=f)
        bpy.context.scene.frame_set(1)
        nx.save_scene(str(self.run/"source.blend"))
        nexus_snapshot.capture=self.capture
        nx.start(str(self.job),frames=[2,self.frames],timeout=5400,
                 witness={"objects":[EMITTER,SURFACE],"frames":list(range(2,self.frames+1))})

    def capture(self,scene,names):
        record=self.original_capture(scene,names)
        f=scene.frame_current
        if f!=len(self.counts)+1: raise RuntimeError("Lost native pose")
        handler=nx.module("handlers.pipeline"); native=nx.module("libs.theron")
        handle=handler.get_nexus_obj_handle(scene,scene.objects[EMITTER])
        count=native.get_emitter_particle_count(handle)
        values={}
        for key,token in FLUID_CHANNELS.items():
            prop=getattr(native.TrParticleProperty,"TR_PARTICLE_PROPERTY_"+token)
            dtype=np.dtype(native.PARTICLE_PROPERTY_TYPES[prop])
            raw=native.get_emitter_particle_data(handle,prop) if count else None
            if count and (not raw or not raw.value):
                raise ValueError(f"Native APIC channel {token} missing at frame {f}")
            arr=(native.address_to_ndarray(raw.value,dtype.base,(count,*dtype.shape)).copy()
                 if count else np.empty((0,*dtype.shape),dtype=dtype.base))
            values[key]=arr[:,:3] if key in ("positions","velocity") else arr.reshape(-1)
        order=np.argsort(values["ids"])
        for key,a in values.items():
            arr=a[order].astype(np.int32 if key=="ids" else np.float32,copy=False)
            if key=="positions":arr-=self.origin
            if not np.isfinite(arr).all():raise ValueError(f"Invalid {key} at {f}")
            self.arrays[key].append(arr)
        ids=self.arrays["ids"][-1]
        if len(np.unique(ids))!=count or count>128000: raise ValueError(f"Invalid native population at {f}: {count}")
        born=np.setdiff1d(ids,self.last_ids,assume_unique=True); self.last_ids=ids
        self.actual_births.append(len(born));self.counts.append(count)
        mesh=scene.objects[SURFACE]
        container=native.get_modifier_container(handler.get_nexus_obj_handle(scene,mesh))
        info=record["objects"][SURFACE]["buffers"]
        arrays={}
        for label,token,dtype,c in (("vertices","VERTICES",np.float32,3),("polygons","POLYGONS",np.int32,4)):
            data=native.get_memory(container,nx.module("libs.theron_ids").get("ID_NX_MESHER_"+token+"_OUT"))
            arr=(native.address_to_ndarray(data[0],dtype,(data[1]//(c*4),c)).copy() if data and data[1]
                 else np.empty((0,c),dtype=dtype))
            if len(arr) and hashlib.sha256(arr.tobytes()).hexdigest()!=info[label]["sha256"]:
                raise ValueError("Native mesher/witness disagree")
            arrays[label]=arr
        vertices=arrays["vertices"];faces=arrays["polygons"][:,:3].copy()
        assert not len(faces) or (len(vertices)>0 and faces.min()>=0 and faces.max()<len(vertices))
        filename=self.meshdir/f"{f:04d}.npz"
        np.savez(filename,vertices=vertices,faces=faces)
        self.meshrows[str(f)]=dict(file=filename.name,sha256=sha256(filename),vertices=len(vertices),faces=len(faces),
            bounds=[vertices.min(0).tolist(),vertices.max(0).tolist()] if len(vertices) else None)
        if f%20==0: print(f"NATIVE_FLUID frame={f} particles={count} triangles={len(faces)}",flush=True)
        return record

    def publish(self,job):
        if max(self.counts)!=128000 or (self.frames==480 and any(self.actual_births[self.last_emission:])):
            raise ValueError("The solver failed the peak or inlet-shutoff witness.")
        if not any(r["faces"]>0 for r in self.meshrows.values()):raise ValueError("Empty native surface")
        np.savez(self.meshdir/"0001.npz",vertices=np.empty((0,3),np.float32),faces=np.empty((0,3),np.int32))
        self.meshrows["1"]=dict(file="0001.npz",sha256=sha256(self.meshdir/"0001.npz"),faces=0,vertices=0,bounds=None)
        # Native buffers are already in unwarped Blender world coordinates, mesher transform identity.
        self.meshdir.rename(self.root/"liquid")
        write_json(self.root/"liquid.json",dict(frames=self.meshrows,solver="APIC",native_mesh=True,
            controls={"crown":not self.no_crown},body_lift=self.body_lift,
            capture_source=self.capture_hash,layout_source=self.layout_hash))
        super().publish(job)
        path=self.root/"receipt.json";q=json.loads(path.read_bytes())
        q.update(recipe="hanging-tear-native-fluid",solver="APIC",native_channels=FLUID_CHANNELS,
                 native_source="Original NeXus APIC solver + native NxMesher triangle buffers",liquid_sha256=sha256(self.root/"liquid.json"),
                 plateau_first_frame=self.counts.index(128000)+1)
        write_json(path,q)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path);parser.add_argument("--frames",type=int,choices=(120,480),default=480)
    parser.add_argument("--no-crown",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    bpy.context.preferences.use_preferences_save=False
    bpy.context.preferences.filepaths.use_auto_save_temporary_files=False
    bake=FluidBake(args.root.resolve(),args.frames,args.no_crown)
    bpy.app.timers.register(bake.tick,first_interval=1.)
