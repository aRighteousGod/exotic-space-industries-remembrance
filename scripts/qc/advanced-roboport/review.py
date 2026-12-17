"""Exercise a pre-mode save, two private local players and real settings input."""
import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts/qc/native-tests"))
from adapters import read, write
from runner import lua, managed, native_path, read_json, write_json


def window(pid):
    handles = []
    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def inspect(hwnd, _):
        owner = wintypes.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        rect = wintypes.RECT()
        ctypes.windll.user32.GetClientRect(hwnd, ctypes.byref(rect))
        if owner.value == pid and rect.right > 800:
            handles.append(hwnd)
        return True
    ctypes.windll.user32.EnumWindows(inspect, 0)
    return handles[0] if handles else None


def physical(hwnd, coord, button):
    # Address only the test client. Leave the real desktop cursor and foreground alone.
    post = ctypes.windll.user32.PostMessageW
    location = (coord[1] << 16) | coord[0]
    post(hwnd, 0x200, 0, location)
    time.sleep(0.4)
    if button == "cycle":
        post(hwnd, 0x100, 0x77, 0x420001)  # F8
        time.sleep(0.1)
        post(hwnd, 0x101, 0x77, 0xC0420001)
        return
    post(hwnd, 0x100, 0x10, 0x2A0001)
    time.sleep(0.1)
    down, up, flag = (0x204, 0x205, 2) if button == "copy" else (0x201, 0x202, 1)
    post(hwnd, down, 4 | flag, location)
    time.sleep(0.1)
    post(hwnd, up, 4, location)
    post(hwnd, 0x101, 0x10, 0xC02A0001)
    time.sleep(0.4)


def desktop_input(hwnd, left, right, folder, wait, reports):
    """Only click after the test peer itself confirms the hovered roboport."""
    ui=ctypes.windll.user32
    desktop = ui.OpenInputDesktop(0, False, 1)
    if not desktop:
        raise RuntimeError("Windows has no accessible input desktop for the graphical test")
    try:
        name = ctypes.create_unicode_buffer(256)
        if not ui.GetUserObjectInformationW(desktop, 2, name, ctypes.sizeof(name), None) or name.value.lower() != "default":
            raise RuntimeError("Physical input unavailable on the current Windows desktop: " + name.value)
    finally:
        ui.CloseDesktop(desktop)
    previous=ui.GetForegroundWindow()
    original=wintypes.POINT()
    ui.GetCursorPos(ctypes.byref(original))
    def focused():
        if ui.GetForegroundWindow()!=hwnd: raise RuntimeError("Test peer lost foreground")
    def hover(point, role):
        for dx,dy in ((0,0),(0,28),(0,-28),(24,0),(-24,0),(0,60)):
            focused()
            pos=wintypes.POINT(point[0]+dx,point[1]+dy)
            ui.ClientToScreen(hwnd,ctypes.byref(pos))
            if ui.WindowFromPoint(pos)!=hwnd: raise RuntimeError("Test point is occluded")
            ui.SetCursorPos(pos.x,pos.y)
            time.sleep(0.5)
            marker=folder/"hover.json"
            if marker.exists() and read_json(marker)["name"]==role: return
        raise RuntimeError("Native cursor did not select "+role)
    def shifted_click(down,up):
        focused()
        ui.keybd_event(0x10,0x2a,0,0)
        try:
            time.sleep(.12);focused()
            ui.mouse_event(down,0,0,0,0)
            try: time.sleep(.08)
            finally: ui.mouse_event(up,0,0,0,0)
        finally: ui.keybd_event(0x10,0x2a,2,0)
    try:
        ui.ShowWindow(hwnd,9)
        ui.SetForegroundWindow(hwnd)
        wait(lambda:ui.GetForegroundWindow()==hwnd,4)
        if not reports("paste"):
            hover(left,"ei-advanced-port-campus")
            shifted_click(0x08,0x10)
            hover(right,"ei-advanced-port")
            shifted_click(0x02,0x04)
            wait(lambda:reports("paste"),8)
        focused()
        ui.keybd_event(0x77,0x42,0,0)
        time.sleep(.1)
        ui.keybd_event(0x77,0x42,2,0)
        wait(lambda:reports("physical"),8)
    finally:
        if ui.GetForegroundWindow()==hwnd:
            ui.ShowWindow(hwnd,0)
            if previous and ui.IsWindow(previous): ui.SetForegroundWindow(previous)
            ui.SetCursorPos(original.x,original.y)


def run(r, peer_count, use_desktop):
    ctypes.windll.user32.SetProcessDPIAware()
    record = read_json(ROOT / ".factorio-qc/housekeeping" / (r["run_id"] + ".json"))
    assert r["workflow"] == "qc-test" and record["scenario"] == "advanced-roboport/interactive"
    assert record["task_open"] and record["status"] == "running"
    main = Path(r["mutable"]["exotic-space-industries-remembrance"])
    helper = Path(r["mutable"]["esir-qc-native-tests"])
    assert main.resolve() != (ROOT / "exotic-space-industries-remembrance").resolve()
    work, evidence = Path(r["write_data"]), Path(r["evidence"])
    source = ROOT / "exotic-space-industries-remembrance"
    data = read(source / "data-final-fixes.lua")
    gameplay = read(source / "control.lua")
    prefix = "roboport-review-" + str(time.time_ns())
    write(helper/"port-review-config.lua", "return "+lua({"folder":prefix, "peers":peer_count})+"\n")
    write(helper/"settings-updates.lua",'data.raw["bool-setting"]["informatron-show-at-start"].default_value=false\n')
    seed = work / (prefix + ".zip")
    # Restore the original Freight-only data for creation. The current control calls are dormant
    # until the feature is installed; strip its input registration because the prototype is absent.
    hook = 'require("scripts/data-final-updates/advanced-roboport-modes")'
    assert data.count(hook) == 1
    write(main / "data-final-fixes.lua", data.replace(hook, ""))
    write(main / "control.lua", gameplay.replace('script.on_event(advanced_port.input, advanced_port.on_input)', ''))
    write(helper / "data-final-fixes.lua", "-- private compatibility seed\n")
    write(helper / "control.lua", read(HERE / "legacy-setup.lua"))
    base = [r["engine"], "--mod-directory", native_path(r["mods"]), "--disable-audio", "--disable-migration-window"]
    config = ["--config", native_path(r["config"])]
    env = dict(os.environ, SteamAppId="427520", SteamGameId="427520")
    startup = subprocess.STARTUPINFO()
    startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    processes, streams, logs = [], [], []
    def launch(name, args):
        path = evidence / (prefix + "-" + name + ".log")
        stream = path.open("w", encoding="utf-8")
        child = subprocess.Popen(base + args, stdout=stream, stderr=subprocess.STDOUT, env=env, startupinfo=startup)
        processes.append(child); streams.append(stream); logs.append(path)
        return child
    def wait(test, seconds):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            for child, path in zip(processes, logs):
                tail = path.read_text(errors="replace")[-5000:]
                if child.poll() is not None or any(msg in tail for msg in ("Error while running", "non-recoverable error", "Desynchronization", "Error AtlasBuilder.cpp")):
                    raise RuntimeError(tail)
            result = test()
            if result: return result
            time.sleep(0.4)
        raise TimeoutError("Timed out waiting for " + str(test))
    results = {}
    try:
        creator = launch("legacy", config + ["--create", str(seed)])
        if creator.wait(timeout=180) or not seed.exists(): raise RuntimeError(logs[0].read_text(errors="replace")[-3000:])
        processes.clear(); logs.clear()
        write(main / "data-final-fixes.lua",data)
        for file in ("lib/advanced-roboport-modes.lua","scripts/control/advanced-roboport.lua","scripts/data-final-updates/advanced-roboport-modes.lua"):
            write(main/file,read(source/file))
        for file in (source/"locale").glob("*/advanced-roboport.cfg"):
            shutil.copyfile(file, main/file.relative_to(source))
        write(main / "control.lua", gameplay + '''
remote.add_interface("ei-roboport-review",{switch_with_viewers=function(entity)
    for _,player in pairs(game.connected_players) do
        assert(player.opened==entity and player.gui.relative[advanced_port.gui],"original native viewer")
    end
    local player=game.connected_players[1]
    local root=player.gui.relative[advanced_port.gui]
    local click=script.get_event_handler(defines.events.on_gui_click)
    click{element=root.body.choices.campus,player_index=player.index,tick=game.tick}
    click{element=root.body.apply,player_index=player.index,tick=game.tick}
    for _,viewer in pairs(game.connected_players) do
        assert(viewer.gui.relative[advanced_port.gui].body.choices.campus.toggled,"updated native panel")
    end
end})
''')
        write(helper / "control.lua", read(HERE / "review.lua"))
        server_settings = work / "roboport-server.json"
        write_json(server_settings,dict(name="Private roboport test",description="Loopback test",visibility=dict(public=False,lan=False),
                  require_user_verification=False,auto_pause=True,autosave_interval=0))
        launch("server",config+["--start-server",str(seed),"--server-settings",str(server_settings),"--bind","127.0.0.1","--port","34468"])
        wait(lambda: "Hosting game at" in logs[0].read_text(errors="replace"),180)
        player_roots=[]; peers=[]
        for i in range(1,peer_count+1):
            directory=work/f"{prefix}-peer-{i}"
            directory.mkdir(exist_ok=True)
            player_roots.append(directory)
            write_json(directory/"player-data.json",{"service-username":f"ESIR.Port.QC.{i}"})
            client_ini=directory/"config.ini"
            client_ini.write_text(f"[path]\nread-data={(Path(r['engine']).parents[2]/'data').as_posix()}\nwrite-data={directory.as_posix()}\n[general]\nlocale=en\ncheck-updates=false\n[graphics]\nfull-screen=false\nmax-sprite-loading-threads=2\nvideo-memory-usage=low\ncache-sprite-atlas=false\nhalt-rendering-when-minimized=false\n[controls]\nei-cycle-advanced-roboport=F8\n",encoding="utf-8")
            peer=launch(f"peer-{i}",["--config",str(client_ini),"--window-size","1280x720","--graphics-quality","low","--video-memory-usage","low","--mp-connect","127.0.0.1:34468"])
            peers.append(peer)
            wait(lambda: f"ESIR.Port.QC.{i} joined the game" in logs[0].read_text(errors="replace"),300)
        server_dir=work/"script-output"/prefix
        def reports(name):
            paths=[p/"script-output"/prefix/(name+".json") for p in [work,*player_roots]]
            if not all(p.exists() for p in paths): return False
            values=[read_json(p) for p in paths]
            assert values[0]["passed"] and all(x==values[0] for x in values)
            write_json(evidence/(prefix+"-"+name+".json"),values[0])
            return values[0]
        results["multiplayer"]=wait(lambda:reports("ready"),90)
        for name in ("day","night","selector","controls"):
            frame=player_roots[0]/"script-output"/prefix/(name+".png")
            wait(lambda:frame.exists() and frame.stat().st_size>1000,30)
            shutil.copyfile(frame,evidence/(name+".png"))
        hwnd=wait(lambda:window(peers[0].pid),15)
        rect=wintypes.RECT();ctypes.windll.user32.GetClientRect(hwnd,ctypes.byref(rect))
        # Character and controller are centered at (0,8), with both ports on y=0.
        left=(round(rect.right/2-8*32*.9),round(rect.bottom/2-8*32*.9))
        right=(round(rect.right/2+8*32*.9),left[1])
        def point_at(point, name):
            marker=server_dir/"hover.json"
            for dx,dy in ((0,0),(0,32),(0,-32),(32,0),(-32,0)):
                x,y=point[0]+dx,point[1]+dy
                ctypes.windll.user32.PostMessageW(hwnd,0x200,0,(y<<16)|x)
                time.sleep(.6)
                if marker.exists() and read_json(marker)["name"]==name:
                    return (x,y)
        source_point=point_at(left,"ei-advanced-port-campus")
        if source_point:
            physical(hwnd,source_point,"copy")
            time.sleep(.5)
        target_point=point_at(right,"ei-advanced-port")
        if target_point and reports("copy"):
            physical(hwnd,target_point,"paste")
            time.sleep(1)
        results["background_input"]={"size":[rect.right,rect.bottom],"source":source_point,
                                     "target":target_point,"copied":bool(reports("copy"))}
        if reports("paste"):
            physical(hwnd,target_point or right,"cycle")
            time.sleep(1)
        if use_desktop and not reports("physical"):
            desktop_input(hwnd,left,right,server_dir,wait,reports)
        results["paste"]=wait(lambda:reports("paste"),8)
        results["input"]=wait(lambda:reports("physical"),30)
    finally:
        for child in reversed(processes):
            if child.poll() is None: child.terminate();child.wait(timeout=20)
        for stream in streams:stream.close()
        write_json(evidence/(prefix+"-result.json"),results)
        print("Review evidence:",evidence,results,flush=True)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--context",type=Path,help="Reuse an active advanced-roboport/interactive private stage")
    parser.add_argument("--peers",choices=(1,2),type=int,default=2)
    parser.add_argument("--desktop-input",action="store_true",help="Allow OS input only over native-confirmed entities in the test peer")
    args=parser.parse_args()
    record = read_json(args.context) if args.context else managed("stage",{
        "scenario":"advanced-roboport/interactive","engine":None,"base_only":False,"quality":"enabled",
        "scratch_estimate_bytes":1073741824,
        "reproduction":"python -B scripts/qc/advanced-roboport/review.py --peers "+str(args.peers)})
    status="failed"
    try:
        run(record,args.peers,args.desktop_input)
        status="ok"
    finally:
        if not args.context:
            managed("finish",{"run_id":record["run_id"],"overall_status":status,"result":{"review":status}})
