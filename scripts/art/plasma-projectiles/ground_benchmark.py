"""Compare the 96-particle and Option B controllers on the same saved three-volley sequence."""
import argparse
import csv
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
import time

from night_range import ENGINE,NAME,RANGE_HOME,ROOT,link_range_media

MARKER="script.on_event(defines.events.on_tick,function(event)\n"
PERF='''
    if not storage.perf_origin and game.get_player(1) and game.get_player(1).connected then
        storage.perf_origin=event.tick+60
        game.auto_save("ground-volley-benchmark")
    end
    if storage.perf_origin then
        local age=event.tick-storage.perf_origin
        if age==0 or age==560 or age==1120 then
            assert(fire_all(event.tick),"benchmark volley busy")
            log("ground-benchmark volley "..age)
        end
    end
'''
RELOAD='''
    if script.test_arg=="ground-reload" then
        local elapsed=event.tick-storage.lanes[1].impact
        if not storage.reload_checked then
            assert(elapsed>=24 and elapsed<36 and storage.ground_active==6)
            for _,l in ipairs(storage.lanes) do assert(l.ground.light.valid and l.ground.births>0) end
            storage.reload_checked=true
        elseif elapsed==490 then
            assert(storage.ground_active==0)
            for i,l in ipairs(storage.lanes) do
                assert(not l.ground and l.last_ground.births==1152 and l.phase=="ready")
                for j=1,4 do assert(l.hits[j]==1) end
                assert(surface().count_entities_filtered{name="ei-plasma-"..families[i].key.."-scar-cold",position=origin(i),radius=1}==1)
            end
            helpers.write_file("reload-result.json",helpers.table_to_json({resumed=true,lanes=6,births_per_lane=1152,settled=true}),false)
            script.finish_test(true)
        end
    end
'''


def stage(root,original,hook):
    mods=root/"mods"
    mods.mkdir(parents=True,exist_ok=True)
    mod=mods/(NAME+"_0.1.0")
    shutil.copytree(original/mod.name,mod,dirs_exist_ok=True)
    if (mod/"range_capture_mode.lua").exists():
        (mod/"range_capture_mode.lua").write_text("return true\n")
    shutil.copyfile(original/"mod-list.json",mods/"mod-list.json")
    link_range_media(mods)
    for pack in original.glob("*.zip"):
        if not (mods/pack.name).exists():os.link(pack,mods/pack.name)
    control=mod/"control.lua"
    text=control.read_text(encoding="utf8")
    assert text.count(MARKER)==1
    control.write_text(text.replace(MARKER,MARKER+hook),encoding="utf8")
    write=root/"write"
    write.mkdir(exist_ok=True)
    ini=root/"config.ini"
    ini.write_text(f"[path]\nread-data={(ENGINE.parents[2]/'data').as_posix()}\nwrite-data={write.as_posix()}\n"+
        "[graphics]\nfull-screen=false\ngraphics-quality=high\ntexture-compression-level=high-quality\nvideo-memory-usage=high\n"+
        "[sound]\nmaster-volume=0\n")
    return [str(ENGINE),"--config",str(ini),"--mod-directory",str(mods),"--disable-audio","--disable-migration-window"]


def run(args,path,wait_for=None):
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=subprocess.SW_HIDE
    with path.open("wb") as log:
        p=subprocess.Popen(args,cwd=path.parent,stdout=log,stderr=subprocess.STDOUT,
            startupinfo=si,env=dict(os.environ,SteamAppId="427520",SteamGameId="427520"))
        try:
            if wait_for:
                start=time.monotonic()
                while not wait_for.is_file() and time.monotonic()-start<100:
                    if p.poll() is not None:break
                    time.sleep(.5)
                assert wait_for.is_file(),path
                time.sleep(.5)
            elif p.wait(timeout=240)!=0:
                raise RuntimeError(path.read_text(errors="replace")[-1400:])
        finally:
            if p.poll() is None:p.terminate()
            p.wait(timeout=20)
    return path.read_text(errors="replace")


def summarize(root):
    report={"ticks_per_run":1660,"volleys_per_run":3,"lanes_per_volley":6,
            "graphics_window":[1280,720],"graphics_initial_frames_excluded":30,"profiles":{}}
    current=root/"after/mods"/(NAME+"_0.1.0")/"ground_shockwave.lua"
    labels=("96 particles on soil","1152 particles on soil") if current.is_file() else ("0.1.1","0.1.2")
    for name,version in zip(("before","after"),labels,strict=True):
        path=root/name
        updates=(path/"update.log").read_text(errors="replace")
        graphics=(path/"graphics.log").read_text(errors="replace")
        assert updates.count("ground-benchmark volley 1120")==3
        times=[float(v) for v in re.findall(r"Performed 1660 updates in ([\d.]+) ms",updates)]
        marks=re.findall(r"([\d.]+) Script [^\n]*ground-benchmark volley (\d+)",graphics)
        assert len(times)==3 and [n for _,n in marks]==["0","560","1120"]
        with (path/"render-stats.txt").open(newline="") as stream:
            frames=list(csv.DictReader(stream))[30:]
        assert len(frames)>1500
        cpu=[float(row["cpu-frame"]) for row in frames]
        mean=statistics.mean(cpu)
        report["profiles"][version]={
            "mean_update_ms_per_tick":round(statistics.mean(times)/1660,4),
            "update_run_totals_ms":times,"frame_count_after_warmup":len(cpu),
            "mean_frame_ms":round(mean,4),"mean_fps":round(1000/mean,2),
            "p95_frame_ms":round(statistics.quantiles(cpu,n=100)[94],3),
            "observed_ups_between_volleys":round(1120/(float(marks[-1][0])-float(marks[0][0])),2)}
    receipt=root/"timings.json"
    receipt.write_text(json.dumps(report,indent=2))
    print(receipt.read_text(),flush=True)


def main(root,review):
    args=stage(root/"reload",review/"ground-mods",RELOAD)
    save=review/"ground-player/saves/_autosave-plasma-ground-active.zip"
    log=run(args+["--test-save",str(save),"--test-ticks","620","--test-arg","ground-reload"],root/"reload/run.log")
    assert "Test passed" in log and (root/"reload/write/script-output/reload-result.json").exists()
    baseline=stage(root/"before",RANGE_HOME/"pre-shockwave-mods-v012",PERF)
    after=stage(root/"after",ROOT/"ground-mods",PERF)
    seed=root/"before/write/saves/_autosave-ground-volley-benchmark.zip"
    if not seed.exists():
        run(baseline+["--load-scenario",NAME+"/night-range","--window-size","1280x720"],root/"before/seed.log",seed)
    for name,cli in (("before",baseline),("after",after)):
        path=root/name
        for mode in ("update","graphics"):
            options=(["--benchmark",str(seed),"--benchmark-runs","3"] if mode=="update" else
                ["--benchmark-graphics",str(seed),"--window-size","1280x720","--output-perf-stats",str(path/"render-stats.txt")])
            file=path/(mode+".log")
            text=run(cli+options+["--benchmark-ticks","1660"],file)
            assert "ground-benchmark volley 1120" in text or "ground-benchmark volley 1120" in (path/"write/factorio-current.log").read_text(errors="replace"),file
            print(name,mode,"finished",flush=True)
    summarize(root)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("work",type=Path)
    parser.add_argument("review",type=Path)
    parser.add_argument("--summarize",action="store_true",help="Read the existing native benchmark logs.")
    a=parser.parse_args()
    if a.summarize:
        summarize(a.work.resolve())
    else:
        main(a.work.resolve(),a.review.resolve())
