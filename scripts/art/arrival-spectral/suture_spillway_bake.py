"""NeXus spillway revision. Contain rear backwash and expose the hanging drop."""
import argparse
from pathlib import Path
import sys
import bpy
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from suture_liquid_bake import FluidBake, shape
from suture_layout import bank, smooth


class Spillway(FluidBake):
    body_lift=.53
    last_emission=380

    def delivery(self):
        return tuple((f,n) for f,n in super().delivery() if f<324)+(
            (321,59000),(335,38000),(347,17000),(358,7300),(367,0),(371,0),
            (375,5400),(378,3300),(380,500))

    def configure_outlet(self,props):
        for frame,radius in ((1,.143),(313,.143),(338,.118),(355,.085),(370,.052),(380,.042)):
            props.ID_NX_EMITTER_SHAPE_RADIUS=radius
            props.keyframe_insert(data_path="ID_NX_EMITTER_SHAPE_RADIUS",frame=frame)

    def specification(self):
        spec=super().specification()
        by_name={item["name"]:item for item in spec["objects"]}
        for name in ("Tissue sill","Low asymmetric crown"):
            if name in by_name:
                by_name[name]["location"][2]+=self.body_lift
        by_name["Blood APIC"]["location"][2]+=.30
        # A rounded ramp catches the fluid behind the torn bank. The rear baffle and
        # flanks keep pressurized parcels from escaping backward behind the wound.
        guides=[
            shape("CUBE","Concealed collecting ramp",[.03,.58,1.21+self.body_lift],[.87,.55,.055],[.29,-.19,0]),
            shape("CUBE","Posterior tissue",[-.02,1.38,2.13+self.body_lift],[.96,.08,.74],[-.13,-.08,0]),
            shape("CUBE","Left tissue flank",[-.77,.62,1.79+self.body_lift],[.055,.63,.34],[.12,-.14,-.25]),
            shape("CUBE","Right tissue flank",[.79,.65,1.99+self.body_lift],[.055,.61,.45],[.18,-.13,.23]),
            # The floor rises behind the landing zone. The lowest route follows
            # the hardstand joint towards the camera, with room for an asymmetric fan.
            shape("CUBE","Sloped receiving apron",[0,.40,.22],[2.7,1.39,.075],[.25,-.045,.04]),
            shape("CUBE","Offside paving curb",[-1.2,.55,.24],[.12,1.17,.23],[.13,-.12,-.23]),
        ]
        collision=by_name["Hidden contacts"]["settings"]["collider_objects"]
        for guide in guides:
            spec["objects"].insert(2,guide)
            collision.append({"obj":{"object":guide["name"]},"ID_NX_COLLIDER_BOUNCE":0.0,"ID_NX_COLLIDER_FRICTION":3})
        return spec


class OutwardSpill(Spillway):
    """Direct local +Y out of the near bank, not straight up behind the cut."""
    crown_offset=(-.075,-.24,-.112)
    def lip(self,tick):
        station=29/96+(61/96-29/96)*smooth(139,278,tick)
        point=bank(station,-1,tick,.10).copy()
        point[2]+=self.body_lift
        return point

    def inlet(self,tick):
        return self.lip(tick)+np.array([-.030,.36,.072])

    def specification(self):
        spec=super().specification()
        items={item["name"]:item for item in spec["objects"]}
        emitter=next(item for item in spec["objects"] if item["type"]=="NX_EMITTER")
        # NeXus emits along local +Y. A 155-degree X rotation creates
        # forward momentum at birth, then gravity folds the jet over the rim.
        emitter["rotation_euler"]=[2.702,0.,-.04]
        emitter["location"]=self.inlet(18).tolist()
        items["Tissue sill"]["scale"]=[.48,.23,.12]
        if "Low asymmetric crown" in items:
            items["Low asymmetric crown"]["scale"]=[.095,.14,.145]
        items["Concealed collecting ramp"]["location"][2]=1.06+self.body_lift
        return spec

    def animate_guides(self):
        guides={"Tissue sill":np.array([-.01,-.11,-.18]),
                "Low asymmetric crown":np.array(self.crown_offset)}
        for name,displacement in guides.items():
            guide=bpy.context.scene.objects.get(name)
            if guide:
                for tick in range(self.frames):
                    guide.location=(self.lip(tick)+displacement).tolist()
                    guide.keyframe_insert(data_path="location",frame=tick+1)


class CrossingSpill(OutwardSpill):
    crown_offset=(-.075,.28,.19)
    def inlet(self,tick):
        # A deeper inlet is screened by the recessed inner wall. Its trajectory
        # gains camera-facing depth before gravity carries it below the near rim.
        return self.lip(tick)+np.array([.035,.70,-.035])

    def speed(self,tick):
        return 4.12+.50*np.sin(.086*tick+.43*np.sin(.062*tick))+.29*np.sin(.179*tick+1.)

    def specification(self):
        spec=super().specification()
        emitter=next(item for item in spec["objects"] if item["type"]=="NX_EMITTER")
        emitter["rotation_euler"]=[2.356,0.,-.19]
        emitter["settings"].update(ID_NX_EMITTER_SHAPE="RECT",ID_NX_EMITTER_SHAPE_RECT_W=.36,
                                   ID_NX_EMITTER_SHAPE_RECT_H=.075,ID_NX_EMITTER_SHAPE_ANGLE=.075)
        return spec

    def configure_outlet(self,props):
        for f,w,h in ((1,.36,.075),(313,.36,.075),(338,.30,.065),(355,.18,.05),(372,.061,.045),(380,.054,.03)):
            props.ID_NX_EMITTER_SHAPE_RECT_W=w
            props.ID_NX_EMITTER_SHAPE_RECT_H=h
            props.keyframe_insert(data_path="ID_NX_EMITTER_SHAPE_RECT_W",frame=f)
            props.keyframe_insert(data_path="ID_NX_EMITTER_SHAPE_RECT_H",frame=f)

    def animate_guides(self):
        super().animate_guides()
        emitter=next(o for o in bpy.context.scene.objects if o.get("nexus_modifier_type")=="NX_EMITTER")
        for tick in range(self.frames):
            emitter.rotation_euler=(2.356,0.,-.22+.36*smooth(140,280,tick))
            emitter.keyframe_insert(data_path="rotation_euler",frame=tick+1)


class MeniscusSpill(CrossingSpill):
    """Grow a rounded first shoulder inside the tear before loading the full slit."""
    def inlet(self,tick):
        point=super().inlet(tick)
        point[0]-=.064*(1-smooth(16,51,tick))
        return point

    def delivery(self):
        return ((1,4800),(16,4800),(23,12500),(30,35000),(38,72000),(46,96000),
                (146,96000),(164,62000),(194,89500),(212,71500),(243,94000),
                (272,63000),(292,79000),(307,51000),(321,26500),(336,13100),
                (348,6600),(358,2800),(367,0),(371,0),(375,3300),(378,2100),(380,400))

    def specification(self):
        spec=super().specification()
        emitter=next(item for item in spec["objects"] if item["type"]=="NX_EMITTER")
        emitter["scale"]=[1.38,1.,.65]
        emitter["settings"].update(ID_NX_EMITTER_SHAPE="DISC",ID_NX_EMITTER_SHAPE_RADIUS=.037)
        return spec

    def configure_outlet(self,props):
        for frame,radius in ((1,.036),(18,.037),(26,.061),(35,.105),(49,.143),
                             (292,.143),(330,.111),(353,.072),(368,.041),(380,.034)):
            props.ID_NX_EMITTER_SHAPE_RADIUS=radius
            props.keyframe_insert(data_path="ID_NX_EMITTER_SHAPE_RADIUS",frame=frame)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--frames",type=int,choices=(120,150,480),default=480)
    parser.add_argument("--no-crown",action="store_true")
    parser.add_argument("--viewer-facing",action="store_true")
    parser.add_argument("--cross-stitch",action="store_true")
    parser.add_argument("--meniscus",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    bpy.context.preferences.use_preferences_save=False
    bpy.context.preferences.filepaths.use_auto_save_temporary_files=False
    cls=MeniscusSpill if args.meniscus else CrossingSpill if args.cross_stitch else OutwardSpill if args.viewer_facing else Spillway
    bake=cls(args.root.resolve(),args.frames,args.no_crown)
    bpy.app.timers.register(bake.tick,first_interval=1.)
