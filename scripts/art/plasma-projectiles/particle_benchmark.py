"""Compare two HELIOS ZIPs in the same six-lane headless UPS fixture."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import statistics
import subprocess
from zipfile import ZipFile

from night_range import ENGINE, HERE
from spectral_motion import TITLES

PROBE="helios-ups-fixture"
PARITY="helios-particle-parity"
PACK="esir-plasma-effect-assets"
TICKS=1800


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def stage(root,archive,fixture):
    mods=root/"mods"
    write=root/"write"
    mods.mkdir(parents=True,exist_ok=True)
    write.mkdir(exist_ok=True)
    target=mods/archive.name
    if not target.exists():
        if target.drive==archive.drive: os.link(archive,target)
        else: shutil.copyfile(archive,target)
    assert digest(target)==digest(archive)
    probe=mods/(PROBE+"_0.1.0")
    shutil.copytree(fixture/"mods"/probe.name,probe,dirs_exist_ok=True)
    shutil.copyfile(fixture/"mods/mod-list.json",mods/"mod-list.json")
    config=root/"config.ini"
    config.write_text(f"[path]\nread-data={(ENGINE.parents[2]/'data').as_posix()}\nwrite-data={write.as_posix()}\n")
    return [str(ENGINE),"--config",str(config),"--mod-directory",str(mods),"--disable-audio"]


def run(root,cli,args,label):
    log=root/(label+".log")
    with log.open("wb") as stream:
        cp=subprocess.run(cli+args,cwd=root,stdout=stream,stderr=subprocess.STDOUT,timeout=180)
    text=log.read_text(errors="replace")
    if cp.returncode: raise RuntimeError(text[-2600:])
    return text


def parity(root,reference,candidate,fixture,output):
    cli=stage(root,candidate,fixture)
    mods=root/"mods"
    probe=mods/(PARITY+"_0.1.0")
    scenario=probe/"scenarios/check"
    scenario.mkdir(parents=True,exist_ok=True)
    (scenario/"control.lua").write_text("-- The parity fixture owns playback.\n")
    (probe/"info.json").write_text(json.dumps(dict(name=PARITY,title="HELIOS particle parity",version="0.1.0",
        author="ESIR",factorio_version="2.1",dependencies=["base",PACK])))
    (mods/"mod-list.json").write_text(json.dumps({"mods":[dict(name=n,enabled=n in ("base",PACK,PARITY))
        for n in ("base","space-age","quality","elevated-rails",PARITY,PACK,PROBE)]}))
    (probe/"data.lua").write_text('local metal=table.deepcopy(data.raw.tile["refined-concrete"]);metal.name="range-metal-plate";data:extend({metal})')
    (probe/"keys.lua").write_text("return {"+",".join(json.dumps(k) for k in TITLES)+"}")
    with ZipFile(reference) as z:
        for src,dst in (("lib/ground_motion.lua","prior_motion.lua"),("lib/ground_shockwave.lua","prior_wave.lua")):
            (probe/dst).write_bytes(z.read(reference.stem+"/"+src))
    shutil.copyfile(HERE/"shockwave_parity.lua",probe/"control.lua")
    proof=root/"write/script-output/parity.json"
    proof.unlink(missing_ok=True)
    run(root,cli,["--test-scenario",PARITY+"/check","--test-ticks","180"],"parity")
    report=json.loads(proof.read_text())
    output.write_text(json.dumps(dict(reference=digest(reference),candidate=digest(candidate),cases=report),indent=2))
    print({k:(v["before_reads"],v["after_reads"]) for k,v in report.items()},flush=True)


def benchmark(args):
    cli={v:stage(args.work/v,p,args.fixture) for v,p in (("before",args.reference),("after",args.candidate))}
    seed=args.fixture/"seed.zip"
    blocks=[]
    periods=(180,30,30,180)
    for i,period in enumerate(periods):
        cases=[("before","control"),("after","control"),("before","active"),("after","active")]
        if i>=2: cases.reverse()
        for version,mode in cases:
            root=args.work/version
            mod=root/"mods"/(PROBE+"_0.1.0")
            (mod/"cadence.lua").write_text(f'return {{mode="{mode}",period={period}}}')
            if i==0 and mode=="active":
                proof=root/"write/script-output/witness.json"
                proof.unlink(missing_ok=True)
                run(root,cli[version],["--instrument-mod",PROBE,"--test-save",str(seed),"--test-ticks","250",
                    "--test-arg","ground-witness"],"witness")
                witness=json.loads(proof.read_text())
                assert witness["peak"]["births"]==6912 and not witness["idle"]["ticking"]
            log=run(root,cli[version],["--benchmark",str(seed),"--benchmark-ticks",str(TICKS),
                "--benchmark-runs","3","--benchmark-verbose","all"],f"block-{i}-{mode}")
            assert f"UPS fixture first volley {mode} {period}" in log
            times=[float(ms)/TICKS for ms in re.findall(r"Performed 1800 updates in ([\d.]+) ms",log)]
            assert len(times)==3
            scripts=[]
            for line in log.splitlines():
                if line.startswith("tick,timestamp,"): col=line.split(",").index("scriptUpdate")
                elif re.match(r"^t\d+,",line): scripts.append(int(line.split(",")[col])/1e6)
            assert len(scripts)==TICKS*3
            blocks.append(dict(version=version,mode=mode,period=period,mean_ms=times,script_ms=scripts))
            print(period,version,mode,[round(t,4) for t in times],flush=True)
    results={}
    for period in set(periods):
        row={}
        for version in cli:
            samples=[b for b in blocks if b["period"]==period and b["version"]==version]
            timings={mode:statistics.median(t for b in samples if b["mode"]==mode for t in b["mean_ms"])
                     for mode in ("control","active")}
            scripts=sorted(t for b in samples if b["mode"]=="active" for t in b["script_ms"])
            row[version]=dict(timings,increment=timings["active"]-timings["control"],
                script_avg=statistics.mean(scripts),script_p99=scripts[int(.99*len(scripts))-1])
        results[period]=row
    for b in blocks: del b["script_ms"]
    report=dict(reference=digest(args.reference),candidate=digest(args.candidate),seed_sha256=digest(seed),
        engine="2.1.25",ticks_per_run=TICKS,runs_per_condition=6,unit="ms/tick",blocks=blocks,results=results)
    (args.output/"particle-ups.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("parity","benchmark"))
    for arg in ("reference","candidate","fixture","work","output"):
        parser.add_argument("--"+arg,type=lambda s:Path(s).resolve(),required=True)
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    if args.action=="benchmark": benchmark(args)
    else: parity(args.work/"parity",args.reference,args.candidate,args.fixture,args.output/"particle-parity.json")
