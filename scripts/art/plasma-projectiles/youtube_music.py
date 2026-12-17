"""Layer a supplied music WAV under the synchronized game effects of the finished film."""
import argparse
import json
from pathlib import Path
import subprocess
import time

import numpy as np
from scipy.io.wavfile import write

import youtube_film as film


def publish_json(path,value):
    temp=path.with_suffix(".pending.json")
    temp.write_text(json.dumps(value,indent=2)+"\n",encoding="utf8")
    temp.replace(path)


def rms(signal):
    return float(np.sqrt(np.mean(np.square(signal,dtype=np.float64))))


def prepare(source,dry,frames,cues,folder):
    size=frames*film.RATE//film.FPS
    fx=film.decode(dry)
    music=film.decode(source)[:size].copy()
    assert len(fx)==len(music)==size
    cues_by_frame={}
    for cue in cues:
        event=(cue["kind"],cue["frame"])
        cues_by_frame[event]=cues_by_frame.get(event,0)+1
    solo=[frame for (kind,frame),count in cues_by_frame.items() if kind=="impact" and count==1 and frame>0]
    window=film.RATE//2
    anchor=float(np.median([rms(fx[f*800:f*800+window]) for f in solo]))
    reference=float(np.percentile([rms(music[i:i+window]) for i in range(0,size-window,window)],75))
    gain=anchor/reference*10**(-6/20)
    envelope=np.ones(size,dtype=np.float32)
    for (kind,frame),count in cues_by_frame.items():
        pos=frame*film.RATE//film.FPS
        attack=int(.095*film.RATE)
        hold=int((.19 if kind=="fire" else .39)*film.RATE)
        tail=int((.58 if kind=="fire" else 1.05)*film.RATE)
        lower=10**(-(7 if count==6 else 5 if kind=="impact" else 4)/20)
        a,b=max(0,pos-attack),min(size,pos+hold+tail)
        curve=np.interp(np.arange(a,b),[pos-attack,pos,pos+hold,pos+hold+tail],[1,lower,lower,1])
        envelope[a:b]=np.minimum(envelope[a:b],curve)
    fade_in=int(.12*film.RATE)
    fade_out=int(2.4*film.RATE)
    envelope[:fade_in]*=np.linspace(0,1,fade_in,dtype=np.float32)
    envelope[-fade_out:]*=np.linspace(1,0,fade_out,dtype=np.float32)
    music*=gain*envelope[:,None]
    cue_levels=[]
    for kind,frame in cues_by_frame:
        i=frame*film.RATE//film.FPS
        lead=20*np.log10(max(1e-9,rms(fx[i:i+window]))/max(1e-9,rms(music[i:i+window])))
        cue_levels.append(dict(frame=frame,kind=kind,game_over_music_db=round(float(lead),2)))
    assert min(v["game_over_music_db"] for v in cue_levels if v["kind"]=="impact")>3,cue_levels
    mix=fx+music
    mix*=.93/max(1e-9,float(np.max(abs(mix))))
    wave=folder/"scored-mix.wav"
    write(wave,film.RATE,mix)
    return wave,dict(title=source.stem,credit="Star Sonata — StreamBeats (Midnight)",source=str(source),
        sha256=film.digest(source),start_seconds=0,end_seconds=size/film.RATE,fade_out_seconds=2.4,
        gain_db=round(float(20*np.log10(gain)),2),ducking_db={"fire":4,"impact":5,"six_together":7},cue_levels=cue_levels)


def run(source):
    assert film.HQ and source.is_file()
    folder=film.MEDIA/"edit/score"
    folder.mkdir(parents=True,exist_ok=True)
    identity=film.digest(source)
    publish_json(folder/"request.json",dict(source=str(source),sha256=identity))
    # Picture capture and encoding can proceed while the score is prepared against the shooting script.
    reference=film.MEDIA.parent/"helios-youtube-4k60-r1/script-output/showcase"
    frames,chapters,cues,_=film.edit(lambda key:film.take(key,reference))
    film.SCRATCH=folder
    dry,files=film.audio(frames,chapters,cues)
    expected={"world_base_wind.ogg","waterlap.ogg",*(f"plasma_turret_firing_{i}.ogg" for i in range(1,7)),
              *(f"plasma_bullet_explosion_{i}.ogg" for i in range(1,7))}
    assert set(files)==expected
    wave,music=prepare(source,dry,len(frames),cues,folder)
    print("Score ready",music["gain_db"],"dB; minimum impact lead",
          min(v["game_over_music_db"] for v in music["cue_levels"] if v["kind"]=="impact"),"dB",flush=True)
    report_path=film.OUT/"production.json"
    deadline=time.monotonic()+10800
    while not report_path.exists():
        if time.monotonic()>deadline:raise TimeoutError("Waiting for 4K picture")
        time.sleep(2)
    report=json.loads(report_path.read_bytes())
    assert report["source_px_per_tile"]==64 and report["fps"]==60 and report["game_sound_files"]==files
    if report.get("music",{}).get("sha256")==identity and report["sha256"]==film.digest(film.MP4):return
    if report["frames"]!=len(frames) or report["cues"]!=cues:
        frames,chapters,cues,_=film.edit()
        dry,files=film.audio(frames,chapters,cues)
        wave,music=prepare(source,dry,len(frames),cues,folder)
    assert len(frames)==report["frames"] and cues==report["cues"]
    stats=film.loudness(wave)
    adjust="loudnorm=I=-17:TP=-1.5:LRA=12:linear=true"+''.join(
        ':'+key+'='+stats[field] for key,field in
        (("measured_I","input_i"),("measured_TP","input_tp"),("measured_LRA","input_lra"),
         ("measured_thresh","input_thresh"),("offset","target_offset")))
    adjust+=f",aresample=48000,apad,atrim=end_sample={len(frames)*800},asetpts=N/SR/TB"
    pending=film.MP4.with_suffix(".scored.mp4")
    film.run_ff(["-loglevel","error","-i",film.MP4,"-i",wave,"-map","0:v:0","-map","1:a:0",
        "-map_metadata","0","-map_chapters","0","-c:v","copy","-af",adjust,"-ar","48000",
        "-c:a","aac","-b:a","320k","-metadata","comment="+music["credit"],"-movflags","+faststart",pending])
    # Hash the encoded elementary stream, independent of MP4 metadata and the replacement audio.
    def video_hash(path):
        return subprocess.check_output([film.FF,"-v","error","-i",path,"-map","0:v:0","-c","copy",
            "-f","hash","-hash","sha256","-"],text=True).strip()
    picture_hash=video_hash(film.MP4)
    assert picture_hash==video_hash(pending)
    actual=film.loudness(pending)
    assert -19<float(actual["input_i"])<-15 and float(actual["input_tp"])<-.2,actual
    pending.replace(film.MP4)
    credit="Music: "+music["credit"]+"."
    for path in (film.OUT/"youtube-description.txt",film.MP4.parent/"youtube-description.txt"):
        body=path.read_text(encoding="utf8").rstrip()
        if credit not in body:path.write_text(body+"\n"+credit+"\n",encoding="utf8")
    report.update(music=music,game_music=False,game_audio_method="Twelve original weapon cues plus wind and water",
                  audio_method="Star Sonata mixed with the synchronized ESIR weapon sounds and Factorio terrain ambience",
                  video_stream_sha256=picture_hash.split("=")[-1],loudness=actual,bytes=film.MP4.stat().st_size,
                  sha256=film.digest(film.MP4))
    publish_json(report_path,report)
    print("Scored master",film.MP4,actual,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("source",type=Path)
    run(parser.parse_args().source.resolve(strict=True))
