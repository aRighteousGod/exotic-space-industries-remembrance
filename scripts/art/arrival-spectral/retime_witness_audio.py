"""Extend only the underlying Witness Engine bed ahead of the late drag and final lock."""
import argparse
import hashlib
import json
import shutil
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

FF=imageio_ffmpeg.get_ffmpeg_exe()
RATE=48000
TICK=800
INSERT=48*TICK
CUT=195*TICK
FADE=3600


def sha(path):
    with path.open("rb") as handle:return hashlib.file_digest(handle,"sha256").hexdigest()


def wav(path):
    with wave.open(str(path),"rb") as stream:
        if (stream.getframerate(),stream.getnchannels(),stream.getsampwidth())!=(RATE,1,2):
            raise ValueError("Expected 48kHz mono PCM16 at "+str(path))
        return np.frombuffer(stream.readframes(stream.getnframes()),"<i2").copy()


def write(path,data):
    if np.max(np.abs(data.astype(float)))>32767:raise ValueError("Audio clips a PCM sample")
    with wave.open(str(path),"wb") as stream:
        stream.setparams((1,2,RATE,len(data),"NONE","not compressed"));stream.writeframes(data.astype("<i2").tobytes())


def decoded(path):
    pcm=subprocess.check_output([FF,"-v","error","-i",str(path),"-map","0:a:0","-ac","1","-ar",str(RATE),"-f","f32le","pipe:1"])
    return np.frombuffer(pcm,"<f4").astype(float)


def rms(v):
    return float(np.sqrt(np.mean(v.astype(float)**2)))


def correlation(a,b):
    return float(np.dot(a,b)/np.sqrt(np.dot(a,a)*np.dot(b,b)))


def donor(pressure):
    # Search the original unpitched pressure stem only. Match local energy at both joins,
    # without copying the recognition sound or either of the last two ceramic drags.
    v=pressure.astype(float)
    def log_power(segment):
        blocks=segment.reshape(4,-1)
        return np.log(1+np.sqrt(np.mean(blocks**2,axis=1)))
    lead=log_power(v[CUT:CUT+FADE]);tail=log_power(v[CUT-FADE:CUT])
    def score(start):
        take=v[start:start+INSERT]
        edges=np.mean((log_power(take[:FADE])-lead)**2)+np.mean((log_power(take[-FADE:])-tail)**2)
        # Favor like-phase entry when two candidates carry equally well.
        return edges-.07*(correlation(v[CUT:CUT+FADE],take[:FADE])+correlation(v[CUT-FADE:CUT],take[-FADE:]))
    return min(range(int(RATE*.75),CUT-INSERT-FADE,96),key=score)


def retime(original, output):
    record=json.loads((original/"manifest.json").read_bytes())
    prev=next(row for row in record["variants"] if row["variant"]=="witness-engine")
    original_stems={name:wav(original/"witness-engine"/(name+".wav")) for name in prev["stems"]}
    master=wav(original/"witness-engine/master.wav")
    if any(len(x)!=288*TICK for x in [master,*original_stems.values()]):raise ValueError("Source timeline changed")
    if sha(original/"witness-engine.ogg")!=prev["sha256"]:raise ValueError("Original approved cue changed")
    back=donor(original_stems["buried-pressure"])
    # Half-cosine/half-sine equal-power crossfades begin and end on exact source samples.
    ramp=np.linspace(0,np.pi/2,FADE); cos=np.cos(ramp);sin=np.sin(ramp)
    stems={};inserts={};out=output/"witness-engine";out.mkdir(parents=True,exist_ok=True)
    for name,shorts in original_stems.items():
        src=shorts.astype(float)
        z=src[back:back+INSERT].copy() if name=="buried-pressure" else np.zeros(INSERT)
        z[:FADE]=cos*src[CUT:CUT+FADE]+sin*z[:FADE]
        z[-FADE:]=cos*z[-FADE:]+sin*src[CUT-FADE:CUT]
        inserts[name]=z
        stems[name]=np.concatenate((shorts[:CUT],np.rint(z),shorts[CUT:]))
        write(out/(name+".wav"),stems[name])
    # The source master was quantized separately from the independent PCM stems.
    # Restore its sub-LSB rounding residual at both joins as well as its complete flanks.
    rounding=master.astype(float)-sum(v.astype(float) for v in original_stems.values())
    bridge=sum(inserts.values())
    bridge[:FADE]+=cos*rounding[CUT:CUT+FADE]
    bridge[-FADE:]+=sin*rounding[CUT-FADE:CUT]
    extended=np.concatenate((master[:CUT],np.rint(bridge),master[CUT:])).astype("<i2")
    if (len(extended)!=336*TICK or not np.array_equal(extended[:CUT],master[:CUT]) or
            not np.array_equal(extended[CUT+INSERT:],master[CUT:])):raise ValueError("The cue clock or original transients changed")
    write(out/"master.wav",extended)
    target=output/"witness-engine.ogg"
    subprocess.run([FF,"-v","error","-y","-i",str(out/"master.wav"),"-c:a","libvorbis","-q:a","5",str(target)],check=True)
    export=decoded(target);old=decoded(original/"witness-engine.ogg")
    if len(old)!=230400 or len(export)!=268800:raise ValueError("OGG playback clock differs from the selected master")
    natural=int(master[CUT])-int(master[CUT-1])
    steps=[int(extended[p])-int(extended[p-1]) for p in (CUT,CUT+INSERT)]
    if steps != [natural,natural]:raise ValueError("A new discontinuity appeared at a splice")
    low=min(rms(block)/32768 for block in extended[CUT:CUT+INSERT].reshape(-1,960))
    if low<.0001:raise ValueError("The added bed contains a silent 20ms window")
    terminal=slice(round(4.30*RATE),round(4.70*RATE))
    onset=float(correlation(old[:CUT-2048],export[:CUT-2048]))
    late=float(correlation(old[terminal],export[terminal.start+INSERT:terminal.stop+INSERT]))
    if min(onset,late)<.995:raise ValueError(f"OGG timing changed: attack={onset}, lock={late}")
    outputs=[]
    for origin in record["variants"]:
        row=dict(origin);name=row["variant"]
        if name!="witness-engine":
            dest=output/(name+".ogg");src=original/(name+".ogg")
            if sha(src)!=row["sha256"]:raise ValueError(f"Approved {name} cue changed")
            shutil.copyfile(src,dest)
            if sha(dest)!=row["sha256"] or len(decoded(dest))!=288*TICK:raise ValueError("Other arrival cue changed")
        else:
            row.update(samples=len(extended),seconds=5.6,peak=float(np.max(np.abs(extended.astype(float)))/32768),
                       rms=rms(extended)/32768,sha256=sha(target),bytes=target.stat().st_size)
        outputs.append(row)
    receipt=dict(source="Approved audio-dark-v2 Witness master and its four 48kHz mono stems",
                 fps=60,original_ticks=288,selected_ticks=336,inserted_ticks=48,original_sha256=prev["sha256"],
                 original_master_sha256=sha(original/"witness-engine/master.wav"),
                 original_stems_sha256={n:sha(original/"witness-engine"/(n+".wav")) for n in original_stems},
                 insertion_after_ticks=CUT//TICK,insert_48khz_span=[CUT,CUT+INSERT],
                 inserted_seconds=INSERT/RATE,pressure_donor_source_seconds=[back/RATE,(back+INSERT)/RATE],
                 crossfade_ms=1000*FADE/RATE,master_original_prefix_and_shifted_suffix_bit_exact=True,
                 join_steps_pcm16=steps,natural_source_step_pcm16=natural,added_bed_worst_20ms_rms_dbfs=20*np.log10(low),
                 onset_pcm_and_last_lock_stem_preserved=True,authored_final_lock_onset_seconds=[4.39,5.19],
                 final_lock_offset_samples=INSERT,decoded_old_vs_new_attack_correlation=onset,
                 decoded_old_vs_shifted_new_lock_correlation=late,decoded_ogg_samples=len(export),
                 decoded_ogg_peak=float(np.max(abs(export))),lossless_master_peak=float(np.max(abs(extended.astype(float)))/32768),
                 master_sha256=sha(out/"master.wav"),ogg_sha256=sha(target),lossless_master_rms=rms(extended)/32768,
                 original_unchanged_ogg=[row["variant"] for row in outputs if row["variant"]!="witness-engine"])
    (output/"retime-verification.json").write_text(json.dumps(receipt,indent=2),encoding="utf8")
    (output/"manifest.json").write_text(json.dumps(dict(source="Original dark-v2 plus a stem-level Witness ambience extension",
         style="dark",variants=outputs,runtime_volume=record["runtime_volume"],retime_receipt="retime-verification.json"),indent=2),encoding="utf8")
    print(json.dumps({k:receipt[k] for k in ("decoded_ogg_samples","join_steps_pcm16","decoded_ogg_peak","decoded_old_vs_new_attack_correlation","decoded_old_vs_shifted_new_lock_correlation")}))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",required=True,type=Path,help="Dark-v2 OGG files and individual Witness WAV stems")
    parser.add_argument("--output",required=True,type=Path)
    args=parser.parse_args()
    retime(args.source,args.output)
