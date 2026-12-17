"""Prepare a posed Blender working copy from a role-correct steam-bot GLB."""
import hashlib
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix


def ramp(value):
    weight = np.clip(value, 0, 1)
    return weight * weight * (3 - 2 * weight)


def pitch(vertices, angle, pivot, weight=1):
    """Rotate in the vertical plane around a transverse mechanical pivot."""
    out = vertices.copy()
    x = vertices[:, 0] - pivot[0]
    z = vertices[:, 2] - pivot[1]
    angle = np.deg2rad(angle) * weight
    out[:, 0] = pivot[0] + x * np.cos(angle) - z * np.sin(angle)
    out[:, 2] = pivot[1] + x * np.sin(angle) + z * np.cos(angle)
    return out


def pose_key(obj, name, coords, expression):
    key = obj.shape_key_add(name=name, from_mix=False)
    key.data.foreach_set("co", np.ascontiguousarray(coords, dtype=np.float32).ravel())
    key.driver_add("value").driver.expression = expression


def prepare(source, destination):
    hashes = {
        "steam-construction-robot": "1c31b1bce13474e4b535dd05fd8b71ded19de6f5a97c2b5127670878b7b7724d",
        "steam-logistic-robot": "9ff244aef1f3e4aef700495631a899cf03d7c90a3c40b0f26c58cc8b538159ae",
    }
    if hashlib.sha256(source.read_bytes()).hexdigest() != hashes[source.stem]:
        raise ValueError(f"Unexpected model for {source.stem}")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
    obj, = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    obj.data.transform(obj.matrix_world.copy())
    obj.matrix_world = Matrix.Identity(4)
    obj.name = source.stem
    coords = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
    obj.data.vertices.foreach_get("co", coords)
    base = coords.reshape(-1, 3)
    x, y, z = base.T
    obj.shape_key_add(name="Rest")
    if source.stem == "steam-logistic-robot":
        lowered = base.copy()
        lowered[:, 2] -= 0.13 * ramp((-z - 0.04) / 0.27)
        poses = [base, pitch(base, 9, (0, 0.1)), lowered, pitch(lowered, 9, (0, 0.1))]
        names = ["Hover", "Travel", "Loaded hover", "Loaded travel"]
    else:
        # The claw projects along -X, offset towards -Y from the boiler axis.
        arm = ramp((-x - 0.32) / 0.17) * ramp((-z + 0.02) / 0.12)
        fingers = ramp((-x - 0.71) / 0.11)
        def tool_pose(angle, jaw):
            moved = base.copy()
            moved[:, 1] -= (y + 0.15) * fingers * jaw
            return pitch(moved, angle, (-0.39, -0.13), arm)
        poses = [base, pitch(tool_pose(-18, 0.35), 9, (0, 0)),
                 tool_pose(18, 0), tool_pose(30, 0.75),
                 tool_pose(2, 0.55), tool_pose(-10, 0)]
        names = ["Hover", "Travel", "Reach", "Contact", "Recoil", "Reopen"]
    for phase in range(1, len(poses)):
        pose_key(obj, names[phase], poses[phase], f"(frame - 1) % {len(poses)} == {phase}")
    obj.location.z = 0.72
    bpy.context.scene.frame_end = 16 * len(poses)
    bpy.context.preferences.filepaths.save_version = 0
    destination.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(destination.resolve()), compress=True)


if __name__ == "__main__":
    source, destination = map(Path, sys.argv[sys.argv.index("--") + 1:])
    prepare(source, destination)
