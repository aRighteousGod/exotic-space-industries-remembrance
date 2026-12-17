"""Capture the four arrival choices in a managed private Factorio game at gameplay zoom."""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zipfile
import zlib
from PIL import ImageGrab

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/"scripts/qc/native-tests"))
sys.path.insert(0,str(ROOT/".codex/esir/asset-generators/arrival-effects"))
from runner import managed, native_path, FATAL_MARKERS
from host_resources import GpuLock, cpu_policy, enforce_child

BRIDGE="""
remote.add_interface("arrival-settings-review",{start=function(index,choice,tick)
    for i,name in ipairs{"witness-engine","palimpsest","black-suture"} do
        settings.global["ei-arrival-"..name.."-enabled"]={value=i==choice}
    end
    ei_echo_codex.cancel_arrival(index)
    ei_echo_codex.youHaveArrived{player_index=index,tick=tick}
    local record=assert(storage.ei.arrival_effects.active[index])
    assert(record.variant==(choice==4 and 0 or choice))
end})
"""

def capture_client(pid, destination):
    """Capture only this private game window, including the transient chat layer."""
    windows = ctypes.windll.user32
    handles = []
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    @callback
    def visit(window, unused):
        owner = wintypes.DWORD()
        windows.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value == pid:
            title = ctypes.create_unicode_buffer(256)
            windows.GetWindowTextW(window, title, len(title))
            if "Factorio" in title.value:
                handles.append(window)
        return True

    windows.EnumWindows(visit, 0)
    if handles:
        frame = ImageGrab.grab(window=handles[0])
        if frame.width >= 640 and frame.height >= 480 and frame.getbbox():
            frame.save(destination)


def main():
    cpu_policy()
    engine_profile=json.loads((ROOT/".codex/esir/factorio-development.json").read_bytes())
    row=managed("stage",dict(engine=None,base_only=False,quality="enabled",test_dependencies=[],
        scenario="arrival-effects/settings-visual",reproduction="python -B scripts/qc/arrival-effects/review_settings.py"))
    evidence=Path(row["evidence"])
    print(evidence,flush=True)
    status="failed"
    worker=None
    lock=None
    try:
        main=Path(row["mutable"]["exotic-space-industries-remembrance"])
        helper=Path(row["mutable"]["esir-qc-native-tests"])
        with (main/"control.lua").open("a",encoding="utf-8") as stream: stream.write(BRIDGE)
        shutil.copyfile(HERE/"review-settings.lua",helper/"control.lua")
        info=json.loads((helper/"info.json").read_bytes())
        info["dependencies"]=["base = "+row["engine_version"],"exotic-space-industries-remembrance"]
        (helper/"info.json").write_text(json.dumps(info),encoding="utf-8")
        out=Path(row["write_data"])/"script-output/arrival-settings"
        client_frames=evidence/"client"
        client_frames.mkdir()
        lock=GpuLock()
        command=[row["engine"],"--config",native_path(row["config"]),"--mod-directory",native_path(row["mods"]),
                 "--load-game",str(ROOT/engine_profile["smoke_save"]),"--disable-migration-window",
                 "--window-size","1280x864","--graphics-quality","medium","--video-memory-usage","low","--single-thread-loading"]
        startup=subprocess.STARTUPINFO()
        startup.dwFlags=subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow=0
        log=evidence/"graphical.log"
        with log.open("w",encoding="utf-8") as stream:
            worker=subprocess.Popen(command,stdout=stream,stderr=subprocess.STDOUT,startupinfo=startup,
                creationflags=subprocess.CREATE_NO_WINDOW,env=dict(os.environ,SteamAppId="427520",SteamGameId="427520"))
            enforce_child(worker)
            deadline=time.monotonic()+900
            captured=set()
            while not (out/"report.json").exists():
                tail=log.read_text(encoding="utf-8",errors="replace")[-5000:]
                if worker.poll() is not None or time.monotonic()>deadline or any(s in tail.lower() for s in FATAL_MARKERS):
                    raise RuntimeError(tail)
                for entry in out.glob("*-day-entry.png"):
                    if entry.name not in captured:
                        capture_client(worker.pid,client_frames/entry.name)
                        captured.add(entry.name)
                time.sleep(0.4)
        files=list(out.glob("*.png"))
        if len(files)!=16: raise RuntimeError(f"Expected sixteen native frames, got {len(files)}")
        chat={}
        for save in (Path(row["write_data"])/"saves").glob("*arrival-entry-*.zip"):
            with zipfile.ZipFile(save) as archive:
                world = []
                for name in archive.namelist():
                    base = Path(name).name
                    if base == "level-init.dat":
                        world.append(archive.read(name))
                    elif base.startswith("level.dat") and base[9:].isdigit():
                        world.append(zlib.decompressobj().decompress(archive.read(name)))
                chat[save.stem.split("arrival-entry-")[1]]=any(b"ei-arrival.stirs" in part for part in world)
        (out/"chat-receipt.json").write_text(json.dumps(chat,indent=2),encoding="utf-8")
        managed("validate",{"run_id":row["run_id"]})
        review=ROOT/"output/arrival-effects/settings-review"/row["run_id"]
        shutil.copytree(out,review)
        shutil.copytree(client_frames,review/"client")
        if len(chat)!=4 or not all(chat.values()):
            raise RuntimeError(f"Missing serialized entry announcement: {chat}. Captures retained in {review}")
        status="ok"
    finally:
        if worker and worker.poll() is None:
            worker.terminate()
            worker.wait(timeout=20)
        if lock: lock.close()
        managed("finish",{"run_id":row["run_id"],"overall_status":status,"result":{"status":status,"frames":16 if status=="ok" else 0}})
    print(review,flush=True)

if __name__=="__main__":
    main()
