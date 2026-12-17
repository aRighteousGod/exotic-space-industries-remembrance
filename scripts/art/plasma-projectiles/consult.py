"""Run one generic NeXus Quill consultation in a dedicated Blender UI worker.

Inputs are the non-sensitive technique question, a new output directory and
the verified Codex CLI executable. No asset, scene file, or attachment is loaded.
Native terms acceptance and the existing CLI provider are checked by the adapter.
"""
import json
import sys
import traceback
from pathlib import Path

import bpy

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(REPO/".codex/esir/asset-generators/bullet-visuals"))
import quill_dialogue

arguments = sys.argv[sys.argv.index("--")+1:]
revise_diagnostics = arguments[:1] == ["--revise-diagnostics"]
root, executable, question, *followup = arguments[int(revise_diagnostics):]
if len(followup)>1:
    raise ValueError("Supply at most one generic follow-up")
root = Path(root).resolve()
status = root.with_suffix(".status.json")


def report(**values):
    status.write_text(json.dumps(values,indent=2),encoding="utf-8")


def poll():
    try:
        reply = quill_dialogue.poll()
        if not reply.get("done"):
            return 1.0
        response = reply["response"]
        nodes = (response.get("graph") or {}).get("nodes") or []
        revisable = response.get("clean") or (revise_diagnostics and not response.get("error") and not response.get("aborted"))
        if followup and reply["turn"]==1 and nodes and revisable:
            quill_dialogue.challenge()
            return 1.0
        report(done=True,usable=bool(nodes) and not response.get("error") and not response.get("aborted"),
               turn=reply["turn"],clean=response.get("clean"),diagnostics=response.get("diagnostics"),error=response.get("error"))
    except Exception:
        report(done=True,usable=False,error=traceback.format_exc())
    bpy.ops.wm.quit_blender()


def start():
    try:
        if bpy.data.filepath:
            raise RuntimeError("Start the consultation from the default empty file")
        bpy.context.window.scene = bpy.data.scenes.new("Generic particle study")
        quill_dialogue.begin_generic(root,executable,question,
                    followup[0] if followup else "Which part of that general idea makes its motion easiest to follow?")
        report(done=False)
        bpy.app.timers.register(poll,first_interval=1.0)
    except Exception:
        report(done=True,usable=False,error=traceback.format_exc())
        bpy.ops.wm.quit_blender()


bpy.app.timers.register(start,first_interval=4.0)
