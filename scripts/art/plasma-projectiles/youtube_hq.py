"""Capture the six original-resolution passes and join the synchronized native volley."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from night_range import HERE
from spectral_motion import TITLES
from youtube_masters import ART,HOME


def assemble():
    takes=HOME/"script-output/showcase"
    takes.mkdir(parents=True,exist_ok=True)
    fingerprints={}
    volley=[]
    for key in TITLES:
        run=HOME/"passes"/key
        base=run/"script-output/showcase"
        data=json.loads((base/key/"take.json").read_bytes())
        assert data["family"]==data["film_family"]==key and len(data["hit_counts"])==4
        assert all(i>=1 for i in data["hit_counts"])
        (takes/key).mkdir(exist_ok=True)
        for file in (base/key).iterdir():
            target=takes/key/file.name
            if not target.exists():os.link(file,target)
            assert target.samefile(file)
        volley.append(json.loads((base/"volley/take.json").read_bytes()))
        fingerprints[key]=dict(capture=json.loads((run/"inputs.json").read_bytes()),
                               media=json.loads((ART/key/"film-masters.json").read_bytes()))
    first=volley[0]
    def schedule(take):
        return [(r["file"],r["tick"]-take["launch"]) for r in take["rows"]]
    for key,other in zip(TITLES,volley):
        assert other["film_family"]==key and other["settled"] and schedule(other)==schedule(first)
        assert len(set(other["volley_impacts"]))==len(set(other["volley_launch"]))==1
    out=takes/"volley"
    out.mkdir(exist_ok=True)
    # Each column uses its film-quality lane from the same six-turret volley at the same tick.
    # The editor stitches the camera rasters before grading or text, avoiding a second JPEG generation.
    (out/"take.json").write_text(json.dumps(first|{"film_family":"all six synchronized passes",
        "native_lanes":list(TITLES)}))
    (HOME/"inputs.json").write_text(json.dumps(fingerprints,indent=2))


if __name__=="__main__":
    if "--assemble" not in sys.argv:
        # Serialize graphics clients so each pass can use the full texture pool.
        for key in TITLES:
            deadline=time.monotonic()+7200
            while not (ART/key/"film-masters.json").is_file():
                if time.monotonic()>deadline:raise TimeoutError(key)
                time.sleep(3)
            print("Recording",key,flush=True)
            subprocess.run([sys.executable,"-B","-u",HERE/"youtube_capture.py"],check=True,
                env=dict(os.environ,HELIOS_FILM_PROFILE="hq64",HELIOS_FILM_FAMILY=key))
    assemble()
