"""Capture one arrival density from the NeXus PBD solver in an isolated Blender.

Run with Blender's normal event loop and pass -- <nexus-output-root> <1|4|8|16|64000|128000>.
The first four profiles are relative densities. The larger values request an exact live population.
The renderers slice particles.npz at offsets[f-1]:offsets[f] for each authored frame.
Only validated original-bake observations are published at the canonical path.
"""

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback
import uuid

import addon_utils
import bpy
import numpy as np

sys.path.insert(0, str(Path.home() / ".codex/skills/blender-nexus/scripts"))
import nexus_runtime as nx
import nexus_snapshot


FPS = 60
ORIGIN = np.array((0.0, 0.0, 0.35), dtype=np.float32)
EMITTER = "Arrival population"
CHANNELS = {"ids": "ID", "positions": "POSITION", "age": "TIME", "lifetime": "LIFE",
            "density": "DENSITY"}


@dataclass(frozen=True)
class Population:
    folder: str
    births_per_tick: int
    lifetime_ticks: int
    multiplier: int | None = None
    emitter_lifetime_ticks: int | None = None


POPULATIONS = {scale: Population(f"{scale}x", 6 * scale, 90, scale) for scale in (1, 4, 8, 16)}
POPULATIONS[64000] = Population("64000", 800, 80)
POPULATIONS[128000] = Population("128000", 1600, 80)
# Supplemental lid emitter. 245 lower and 148 upper births per tick over 40 ticks.
POPULATIONS[15720] = Population("15720", 393, 40, emitter_lifetime_ticks=41)


def write_json(path, values):
    path.write_text(json.dumps(values, indent=2) + "\n", encoding="utf-8")


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def recipe(population, frames, hanging_tear=False):
    synchronized_births = {"ID_NX_EMITTER_SUBFRAME_EMIT": False} if population.multiplier is None else {}
    spec = {"name": f"Spectral arrival, {population.folder}", "fps": FPS, "frame_start": 1,
            "frame_end": frames, "objects": [
                {"type": "NX_EMITTER", "name": EMITTER, "location": ORIGIN.tolist(),
                 "settings": {"ID_NX_EMITTER_BIRTHRATE": FPS * population.births_per_tick,
                              "ID_NX_EMITTER_SPEED": 0.9, "ID_NX_EMITTER_SHAPE_RECT_W": 0.35,
                              "ID_NX_EMITTER_SHAPE_RECT_H": 0.35, "ID_NX_EMITTER_FULL_LIFETIME": False,
                              "ID_NX_EMITTER_LIFETIME": population.emitter_lifetime_ticks or population.lifetime_ticks,
                              "create_point_cloud": True, "point_cloud_props": "ALL", **synchronized_births}},
                {"type": "NX_GRAVITY", "name": "Arrival gravity"},
                {"type": "PLANE", "name": "Arrival floor", "scale": [2, 2, 2]},
                {"type": "NX_COLLIDER", "name": "Arrival contact", "settings": {
                    "collider_objects": [{"obj": {"object": "Arrival floor"}, "ID_NX_COLLIDER_BOUNCE": 0.0}]}},
                {"type": "NX_FLUIDS", "name": "Arrival liquid", "settings": {
                    "ID_XPFLUIDGPU_SOLVER_CHOICE": "PBD"}},
            ]}
    if hanging_tear:
        spec["name"] = "Black Suture - Hanging Tear"
        emitter, _, floor, contact, _ = spec["objects"]
        emitter.update(location=[0,.18,1.62],rotation_euler=[1.85,0,0])
        emitter["settings"].update(ID_NX_EMITTER_SHAPE_RECT_W=.54,ID_NX_EMITTER_SHAPE_RECT_H=.12)
        floor["scale"]=[4,4,1]
        spec["objects"].append({"type":"CUBE","name":"Loaded near lip","location":[0,-.05,1.38],
            "rotation_euler":[.43,-.16,0],"scale":[.57,.38,.045]})
        contact["settings"]["collider_objects"].append({"obj":{"object":"Loaded near lip"},"ID_NX_COLLIDER_BOUNCE":0.0})
    return spec


class Bake:
    def __init__(self, root, population, frames, hanging_tear=False):
        self.frames = frames
        self.population = population
        self.hanging_tear = hanging_tear
        self.origin = np.array([0,.18,1.62],dtype=np.float32) if hanging_tear else ORIGIN
        self.root = root / population.folder
        if (self.root / "receipt.json").exists() or (self.root / "particles.npz").exists():
            raise FileExistsError(f"Published output already exists in {self.root}")
        self.run = self.root / ("run-" + uuid.uuid4().hex)
        self.run.mkdir(parents=True)
        self.job = self.run / "simulation"
        self.started = time.monotonic()
        self.original_capture = nexus_snapshot.capture
        self.arrays = {key: [] for key in CHANNELS}
        self.counts = [0]
        self.last_ids = np.empty(0, dtype=np.int32)
        self.greatest_id = -1
        self.actual_births = [0]

    def capture(self, scene, names):
        frame = scene.frame_current
        if frame != len(self.counts) + 1 or list(names) != [EMITTER]:
            raise RuntimeError(f"Unexpected native capture frame or source at {frame}")
        # Reuse the installed guard for evaluated GPU/CPU frame identity and spatial validity.
        record = self.original_capture(scene, names)
        handler = nx.module("handlers.pipeline")
        native = nx.module("libs.theron")
        handle = handler.get_nexus_obj_handle(scene, scene.objects[EMITTER])
        count = native.get_emitter_particle_count(handle)
        fields = {}
        for name, token in CHANNELS.items():
            prop = getattr(native.TrParticleProperty, "TR_PARTICLE_PROPERTY_" + token)
            dtype = np.dtype(native.PARTICLE_PROPERTY_TYPES[prop])
            pointer = native.get_emitter_particle_data(handle, prop)
            if not pointer or not pointer.value:
                raise ValueError(f"Missing native channel {token} at {frame}")
            array = native.address_to_ndarray(pointer.value, dtype.base, (count, *dtype.shape))
            fields[name] = array[:, :3] if name == "positions" else array.reshape(count)
        expected_count = min(frame - 1, self.population.lifetime_ticks) * self.population.births_per_tick
        if count != expected_count:
            born = np.setdiff1d(fields["ids"], self.last_ids)
            expired = np.setdiff1d(self.last_ids, fields["ids"])
            raise RuntimeError(f"Population {count} at frame {frame}, expected {expected_count}; "
                               f"born={len(born)}, expired={len(expired)}, "
                               f"observed age seconds={fields['age'].min():.9f}..{fields['age'].max():.9f}")
        order = np.argsort(fields["ids"], kind="stable")
        for name, array in fields.items():
            sorted_array = array[order].astype(np.int32 if name == "ids" else np.float32, copy=False)
            if name == "positions":
                sorted_array -= self.origin
            if not np.isfinite(sorted_array).all():
                raise ValueError(f"Nonfinite {name} at frame {frame}")
            self.arrays[name].append(sorted_array)
        current_ids = self.arrays["ids"][-1]
        born = np.setdiff1d(current_ids, self.last_ids, assume_unique=True)
        births = len(born)
        if births != self.population.births_per_tick or not np.all(np.diff(current_ids) > 0):
            raise RuntimeError(f"Native identity/birth discontinuity at {frame}: {births} births")
        if born[0] <= self.greatest_id:
            raise RuntimeError(f"Native particle identity reused across cohorts at {frame}")
        self.greatest_id = int(born[-1])
        self.last_ids = current_ids
        self.actual_births.append(births)
        self.counts.append(count)
        return record

    def start(self):
        spec = recipe(self.population,self.frames,self.hanging_tear)
        write_json(self.run / "recipe.json", spec)
        nx.build(spec)
        if self.hanging_tear:
            lip=bpy.context.scene.objects["Loaded near lip"]
            for frame,tilt,height in ((1,-.16,1.38),(138,-.16,1.38),(282,.35,1.46),
                                      (336,.35,1.46),(394,.08,1.61),(480,.08,1.61)):
                lip.rotation_euler.y=tilt
                lip.location.z=height
                lip.keyframe_insert(data_path="rotation_euler",frame=frame)
                lip.keyframe_insert(data_path="location",frame=frame)
            bpy.context.scene.frame_set(1)
        nx.save_scene(str(self.run / "source.blend"))
        nexus_snapshot.capture = self.capture
        nx.start(str(self.job), frames=[2, self.frames], timeout=1800,
                 witness={"objects": [EMITTER], "frames": list(range(2, self.frames + 1))})

    def publish(self, job):
        if len(self.counts) != self.frames or len(job["frames"]) != self.frames - 1:
            raise RuntimeError("Incomplete source frames")
        arrays = {key: np.concatenate(frames) for key, frames in self.arrays.items()}
        ages = arrays["age"]
        lifetime_seconds = self.population.lifetime_ticks / FPS
        if np.min(ages) < -0.001 or np.max(ages) > lifetime_seconds + 0.03:
            raise RuntimeError("Native ages exceed the expected lifetime")
        authored_life = (self.population.emitter_lifetime_ticks or self.population.lifetime_ticks)/FPS
        if not np.allclose(arrays["lifetime"], authored_life, atol=0.001):
            raise RuntimeError(f"Native lifetimes disagree with the {self.population.lifetime_ticks}-tick contract")
        # The renderer's 'life' field is elapsed particle life; lifetime is the full duration.
        arrays["life"] = ages
        arrays["offsets"] = np.concatenate(([0], np.cumsum(self.counts, dtype=np.int64)))
        artifact = self.run / "particles.npz"
        np.savez_compressed(artifact, **arrays)
        digest = sha256(artifact)
        with np.load(artifact, allow_pickle=False) as check:
            for key, expected in arrays.items():
                if not np.array_equal(check[key], expected):
                    raise ValueError(f"Archive round-trip failed for {key}")
        receipt = {"version": 1, "state": "complete", "multiplier": self.population.multiplier, "fps": FPS,
                   "frames": self.frames, "lifespan_ticks": self.population.lifetime_ticks,
                   "emitter_lifetime_ticks": self.population.emitter_lifetime_ticks or self.population.lifetime_ticks,
                   "births_per_second": FPS * self.population.births_per_tick,
                   "expected_peak": self.population.births_per_tick * self.population.lifetime_ticks,
                   "births_per_tick": self.population.births_per_tick,
                   "unique_native_ids": sum(self.actual_births),
                   "plateau_first_frame": self.population.lifetime_ticks + 1,
                   "peak": max(self.counts), "counts": self.counts, "new_ids": self.actual_births,
                   "coordinate_system": "Blender XYZ world axes, emitter origin subtracted",
                   "emitter_origin_world": self.origin.tolist(), "age_and_lifetime_units": "seconds",
                   "recipe":spec_name(self.hanging_tear),
                   "life": "alias of age (elapsed seconds), lifetime is the full native duration",
                   "native_channels": CHANNELS, "first_frame": "empty native reset pose",
                   "native_source": "GPU/CPU synchronized original NeXus PBD solver buffers",
                   "run": self.run.name, "solver": "PBD", "source_sha256": sha256(Path(__file__)),
                   "scene_sha256": sha256(self.run / "source.blend"),
                   "resources_restored": job["resources_restored"], "sha256": digest}
        write_json(self.run / "receipt.json", receipt)
        artifact.rename(self.root / "particles.npz")
        (self.run / "receipt.json").rename(self.root / "receipt.json")

    def tick(self):
        try:
            if not self.job.exists():
                if not addon_utils.check(nx.MODULE)[1]:
                    addon_utils.enable(nx.MODULE, default_set=False, persistent=False)
                if not nx.module("libs.theron").is_initialized():
                    if time.monotonic() - self.started > 90:
                        raise TimeoutError("NeXus did not initialize")
                    return 1.0
                if not nx.doctor()["version_supported"]:
                    raise RuntimeError("Unqualified NeXus version")
                self.start()
                return 1.0
            job = nx.status(str(self.job))
            if job["state"] == "running":
                return 1.0
            if job["state"] != "complete" or not job["resources_restored"]:
                raise RuntimeError(job.get("traceback") or job.get("error") or job["state"])
            self.publish(job)
        except Exception:
            (self.run / "failure.txt").write_text(traceback.format_exc(), encoding="utf-8")
        finally:
            if (self.run / "failure.txt").exists() or (self.root / "receipt.json").exists():
                nexus_snapshot.capture = self.original_capture
                bpy.ops.wm.quit_blender()
        return None


def spec_name(hanging_tear):
    return "hanging-tear-lip-and-floor" if hanging_tear else "arrival-floor"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("density", type=int, choices=POPULATIONS)
    parser.add_argument("--frames",type=int,choices=(288,336,480),default=288)
    parser.add_argument("--hanging-tear",action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.context.preferences.use_preferences_save = False
    bpy.context.preferences.filepaths.use_auto_save_temporary_files = False
    if args.hanging_tear and (args.density,args.frames)!=(128000,480):
        parser.error("The Hanging Tear needs its 128,000-particle, 480-frame source.")
    bake = Bake(args.root.resolve(), POPULATIONS[args.density],args.frames,args.hanging_tear)
    bpy.app.timers.register(bake.tick, first_interval=1.0)


if __name__ == "__main__":
    main()
