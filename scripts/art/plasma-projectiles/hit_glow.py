"""Registered 16-bit emission exports from the approved plasma color masters."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

import imageio_ffmpeg
import numpy as np
from PIL import Image

from batch import REPO
from hit_motion import FAMILIES
from spectral_motion import NEW
from spectral_preview import path_for_flight

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
VALUES = np.arange(65536,dtype=np.float32)/65535
LINEAR = np.rint(65535*np.where(VALUES<=.04045,VALUES/12.92,((VALUES+.055)/1.055)**2.4)).astype(np.uint32)
RAMP = np.clip((VALUES-.018)/.78,0,1)
GAIN = np.rint(65535*RAMP*RAMP*(3-2*RAMP)).astype(np.uint32)


def emission(rgba):
    # A saturated line emits even when its photopic luminance is low. Use
    # both the dominant wavelength and the eye-weighted linear intensity.
    r,g,b = (LINEAR[rgba[:,:,i]] for i in range(3))
    luma = (54*r+183*g+19*b)>>8
    energy = (3*np.maximum(np.maximum(r,g),b)+luma)>>2
    result = rgba.copy()
    result[:,:,3] = (rgba[:,:,3].astype(np.uint32)*GAIN[energy]+32767)//65535
    result[result[:,:,3]==0] = 0
    return result


def read_rows(path,width,height,rows=48):
    command = [FFMPEG,"-v","error","-threads","1","-i",str(path),"-threads","1",
               "-pix_fmt","rgba64le","-f","rawvideo","pipe:1"]
    with subprocess.Popen(command,stdout=subprocess.PIPE) as process:
        for y in range(0,height,rows):
            count = min(rows,height-y)
            raw = process.stdout.read(width*count*8)
            if len(raw)!=width*count*8:
                raise ValueError(f"Incomplete PNG at row {y} of {path}")
            yield y,np.frombuffer(raw,"<u2").reshape(count,width,4)
        assert not process.stdout.read(1) and process.wait()==0


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def export_page(source,dest,cell,columns,expected_sha=None):
    receipt = dest.with_suffix(".json")
    source_sha = digest(source)
    if expected_sha and source_sha!=expected_sha:
        raise ValueError(f"Source identity differs from its approved receipt: {source}")
    if dest.exists() and receipt.exists():
        old = json.loads(receipt.read_text())
        if old["source_sha256"]==source_sha and old["sha256"]==digest(dest):
            return old
    with Image.open(source) as im:
        width,height = im.size
    with source.open("rb") as stream:
        assert stream.read(26)[24:26]==bytes((16,6)),source
    assert width==cell*columns and height%cell==0
    frames = (height//cell)*columns
    light = np.zeros(frames,dtype=np.float64)
    coverage = light.copy()
    raw_hash = hashlib.sha256()
    temporary = dest.with_suffix(".working.png")
    cmd = [FFMPEG,"-v","error","-y","-f","rawvideo","-pix_fmt","rgba64le","-s",f"{width}x{height}",
           "-i","pipe:0","-frames:v","1","-threads","1","-pred","sub","-compression_level","3",
           "-pix_fmt","rgba64be","-update","1",str(temporary)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for y,chunk in read_rows(source,width,height):
            mapped = emission(chunk)
            assert np.all(mapped[:,:,3]<=chunk[:,:,3])
            payload = mapped.tobytes()
            raw_hash.update(payload)
            encoder.stdin.write(payload)
            cursor=0
            while cursor<len(chunk):
                row=(y+cursor)//cell
                n=min(len(chunk)-cursor,(row+1)*cell-y-cursor)
                for alpha,acc in ((mapped,light),(chunk,coverage)):
                    acc[row*columns:(row+1)*columns] += alpha[cursor:cursor+n,:,3].reshape(n,columns,cell).sum(axis=(0,2))
                cursor+=n
        encoder.stdin.close()
        assert encoder.wait()==0, dest
    check = hashlib.sha256()
    for _,pixels in read_rows(temporary,width,height):
        check.update(pixels.tobytes())
    assert check.digest()==raw_hash.digest(), dest
    temporary.replace(dest)
    result={"source":source.name,"source_sha256":source_sha,"file":dest.name,"sha256":digest(dest),
            "rgba16_sha256":check.hexdigest(),"dimensions":[width,height],"cell":cell,"columns":columns,
            "frames":frames,"coverage":coverage.astype(np.int64).tolist(),"emission":light.astype(np.int64).tolist()}
    receipt.write_text(json.dumps(result,indent=2))
    return result


def place(source,destination):
    if destination.exists():
        if source.samefile(destination) or digest(source)==digest(destination):
            return
        raise ValueError(f"Different source already staged at {destination}")
    try:
        os.link(source,destination)
    except OSError:
        shutil.copyfile(source,destination)


def single_layer(record,flight=True):
    playback="direction_count=1" if flight else 'run_mode="forward", repeat_count=1'
    return f'''local function single(light)
    return {{
        filename=root .. (light and "{record["file"]}" or "{record["source"]}"),
        width={record["cell"]}, height={record["cell"]}, line_length={record["columns"]}, frame_count={record["frames"]},
        {playback}, animation_speed=1, scale=0.5, shift={{0,0}}, priority="high", draw_as_light=light,
    }}
end
'''


def blast_layer(family):
    return f'''local function blast(light)
    local files={{}}
    for index=1,24 do
        files[index]=root .. "{family}-impact-" .. string.format("%02d",index) .. (light and "-glow.png" or ".png")
    end
    return {{
        filenames=files, width=1760, height=1760, lines_per_file=2, line_length=4,
        frame_count=192, animation_speed=1, scale=0.5, shift={{0,0}},
        run_mode="forward", repeat_count=1, draw_as_light=light,
    }}
end
'''


SINGLE='{layers={single(false),single(true)}}'
BLAST='''{animations={{layers={blast(false),blast(true)}}}, height=0,
    scale=1, scale_initial=1, scale_end=1, scale_deviation=0,
    scale_in_duration=0, scale_out_duration=0, scale_animation_speed=false}'''


def standalone_single(path,record,flight):
    path.write_text("local root=ei_graphics_other_path\n"+single_layer(record,flight)+"return "+SINGLE+"\n")


def standalone_blast(path,family):
    path.write_text("local root=ei_graphics_other_path\n"+blast_layer(family)+"return "+BLAST+"\n")


def layers(folder,family,flight):
    (folder/"layers.lua").write_text("return function(root)\n"+single_layer(flight)+blast_layer(family)+
        "return {flight="+SINGLE+",explosion="+BLAST+"}\nend\n",encoding="utf8")


def family_maps(root,source,family):
    folder=root/family
    folder.mkdir(parents=True,exist_ok=True)
    flight=path_for_flight(REPO/"output/plasma-projectiles/spectral",family)
    flight_qa=flight.with_suffix(".qa.json") if family in NEW else flight.parent/"qa.json"
    identity=json.loads(flight_qa.read_text())["sha256" if family in NEW else "atlas_sha256"]
    place(flight,folder/flight.name)
    first=export_page(flight,folder/(flight.stem+"-glow.png"),128,16 if family in NEW else 12,identity)
    assert all(first["emission"]) and min(first["emission"])>0
    original=source/family
    qa=json.loads((original/"qa.json").read_text())
    blasts=[]
    for page in qa["sheets"]:
        path=original/page["filename"]
        place(path,folder/path.name)
        blasts.append(export_page(path,folder/(path.stem+"-glow.png"),1760,4,page["sha256"]))
    power=[v for page in blasts for v in page["emission"]]
    assert len(power)==192 and power[0]==power[-1]==0 and max(power)>0
    layers(folder,family,first)
    result={"family":family,"flight":first,"explosion":blasts}
    (folder/"emission.json").write_text(json.dumps(result,indent=2))
    print(family,"verified",first["frames"],"flight and",len(power),"blast glow frames",flush=True)
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("--source",type=Path,default=Path("D:/ESIR/plasma-turret-27t-64px/final"))
    parser.add_argument("--jobs",type=int,default=2)
    args=parser.parse_args()
    with ThreadPoolExecutor(args.jobs) as pool:
        records=list(pool.map(lambda family:family_maps(args.root,args.source,family),FAMILIES))
    (args.root/"emission.json").write_text(json.dumps(records,indent=2))
