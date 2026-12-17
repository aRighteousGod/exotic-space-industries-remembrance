"""Render and package the four final-quality candidates sequentially on Windows."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
KINDS = ("captive-sun","eclipse-engine","shear-star","fractured-helios")


def blender_job(command, log, environment):
    with log.open("w",encoding="utf-8") as stream:
        result = subprocess.run(command,cwd=REPO,stdout=stream,stderr=subprocess.STDOUT,env=environment,
                                creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
    if result.returncode:
        raise RuntimeError(log.read_text(encoding="utf-8",errors="replace")[-2400:])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--native",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--review",type=Path,required=True)
    parser.add_argument("--revision",type=int,choices=[1,2],required=True)
    parser.add_argument("--variant",choices=KINDS,action="append")
    parser.add_argument("--blender",type=Path,default=Path("C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"))
    args = parser.parse_args()
    native, output, review = (p.resolve() for p in (args.native,args.output,args.review))
    output.mkdir(parents=True,exist_ok=True)
    cache = output/"optix-cache"
    cache.mkdir(exist_ok=True)
    environment = dict(os.environ, OPTIX_CACHE_PATH=str(cache))
    # A GPU bake that failed or stalled is reported, never consumed as complete.
    limit = time.monotonic()+1200
    while not (native/"complete.json").exists():
        if (native/"error.json").exists() or time.monotonic()>limit:
            raise RuntimeError("Native batch did not finish: "+str(native))
        time.sleep(3)
    for kind in args.variant or KINDS:
        log = output/(kind+".log")
        cmd = [str(args.blender),"--background","--factory-startup","--disable-autoexec",
               str(REPO/"factorioRenderingPreset_v4.blend"),"--threads","8","--python-exit-code","1",
               "--python",str(HERE/"render.py"),"--","--native",str(native),"--out",str(output),
               "--quality","final","--revision",str(args.revision),"--variant",kind]
        print("Rendering",kind,flush=True)
        blender_job(cmd,log,environment)
        print("Packing",kind,flush=True)
        subprocess.run([sys.executable,str(HERE/"stage.py"),"--render",str(output),
                        "--out",str(review),"--variant",kind],check=True)
        if args.revision==2:
            source=native/kind
            presentation=source/"presentation.blend"
            base=[str(args.blender),"--background","--factory-startup","--disable-autoexec"]
            flags=["--threads","2","--python-exit-code","1","--python",str(HERE/"presentation.py"),"--","--variant",kind]
            if not presentation.exists():
                blender_job(base+[str(REPO/"factorioRenderingPreset_v4.blend")]+flags+
                            ["--native",str(source),"--out",str(presentation),"--quality","final"],
                            source/"presentation-build.log",environment)
            blender_job(base+[str(presentation)]+flags+
                        ["--verify","--out",str(source/"presentation-reopen.json")],
                        source/"presentation-reopen.log",environment)
            from verify import verify
            verify(review,kind)
    (output/"batch.json").write_text(json.dumps({"complete":True,"revision":args.revision,
          "variants":args.variant or KINDS,"quality":"final"},indent=2))
    if args.revision==2 and all((review/k/"volley.mp4").is_file() for k in KINDS):
        from gallery import gallery
        gallery(review)


if __name__=="__main__":
    main()
