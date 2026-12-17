"""Measure shipped Ogg files and build an isolated audition page.

Numerical checks cannot establish timbre, fatigue or in-game masking. The report
keeps listening acceptance pending even when waveform checks pass.
"""
import argparse
import base64
import hashlib
import html
import json
from pathlib import Path
import subprocess
import imageio_ffmpeg
import numpy as np

ROOT=Path(__file__).resolve().parents[4]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output",type=Path,required=True)
parser.add_argument("--sound-root",type=Path,help="Staged complete three-clip folder; defaults to shipping")
parser.add_argument("--compare-to",type=Path,help="Optional retained originals for isolated A/B listening")
parser.add_argument("--compare-label",default="Original",help="Display label for the comparison source")
parser.add_argument("--max-rms",type=float,default=.085,help="Explicit decoded RMS ceiling for this review")
args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
sound_root=args.sound_root or ROOT/"exotic-space-industries-remembrance-graphics-7/sounds/geothermal"

def decode(path):
    raw=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-nostdin","-i",str(path),
        "-f","f32le","-ac","1","-ar","48000","pipe:1"],capture_output=True,check=True).stdout
    return np.frombuffer(raw,dtype="<f4").astype(np.float64)

def player(path,identity,label,loop):
    encoded=base64.b64encode(path.read_bytes()).decode()
    repeat=(f'<label><input type="checkbox" onchange="document.getElementById(\'{identity}\').loop=this.checked"> Loop while listening</label>' if loop else '')
    return f'<div><h3>{html.escape(label)}</h3><audio id="{identity}" aria-label="{html.escape(label)}" controls preload="metadata" src="data:audio/ogg;base64,{encoded}"></audio>{repeat}</div>'

rows=[];controls=[];bounds=[]
for name,seconds,loop in (("geological-rumble",5,True),("mantle-pulse",6,True),("mantle-collapse",1.2,False)):
    path=sound_root/(name+".ogg")
    signal=decode(path)
    peak=float(np.max(np.abs(signal)));rms=float(np.sqrt(np.mean(signal**2)))
    differences=np.diff(signal);wrap=float(abs(signal[0]-signal[-1]))
    checks={"finite":bool(np.isfinite(signal).all()),"duration":abs(len(signal)/48000-seconds)<.05,
        "headroom":peak<.35,"rms":.02<rms<args.max_rms,"dc":abs(float(np.mean(signal)))<.003,
        "loop_boundary":not loop or wrap<max(.001,float(np.max(np.abs(differences))))}
    rows.append({"name":name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"duration":len(signal)/48000,
        "decoded_peak":peak,"decoded_rms":rms,"dc":float(np.mean(signal)),"wrap_step":wrap,
        "native_volume":.45,"checks":checks,"passed":all(checks.values()),"listening":"unverified"})
    bounds.append(peak*.45*(2 if loop else 1))
    label={"geological-rumble":"Geological rumble","mantle-pulse":"Mantle pulse","mantle-collapse":"Bloom collapse"}[name]
    original=''
    if args.compare_to:
        baseline=args.compare_to/(name+".ogg")
        baseline_signal=decode(baseline)
        rows[-1]["baseline"]={"path":str(baseline),"sha256":hashlib.sha256(baseline.read_bytes()).hexdigest(),
            "decoded_rms":float(np.sqrt(np.mean(baseline_signal**2))),"decoded_peak":float(np.max(np.abs(baseline_signal)))}
        rows[-1]["unchanged_from_baseline"]=rows[-1]["sha256"]==rows[-1]["baseline"]["sha256"]
        original=player(baseline,name+'-original',args.compare_label,loop)
    title='Revised' if args.compare_to else label
    if args.compare_to and rows[-1]["unchanged_from_baseline"]:title='Unchanged reference'
    controls.append(f'<section><h2>{label}</h2><p>{seconds:g} seconds</p><div class="comparison">{original}{player(path,name,title,loop)}</div></section>')
report={"sounds":rows,"passed":all(row["passed"] for row in rows),"listening":"unverified",
    "sound_root":str(sound_root),"decoded_rms_ceiling":args.max_rms,
    "maximum_same_phase_peak_bound":sum(bounds),"mix_assumption":"Two rumble voices, two pulse voices, one collapse at native volume .45; excludes other game sounds"}
(args.output/"sound-analysis.json").write_text(json.dumps(report,indent=2)+"\n")
page='''<!doctype html><meta charset="utf-8"><title>Geothermal sound audition</title>
<style>body{max-width:1000px;margin:40px auto;padding:0 24px;background:#202324;color:#eee;font:17px system-ui}section{margin:26px 0}button{padding:10px 18px}p{line-height:1.5}audio{display:block;width:100%;max-width:520px;margin:12px 0}label{display:block;font-size:15px}.comparison{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:24px}h3{font-size:17px}</style>
<h1>Geothermal sound audition</h1><p>Listen to each clip. Where a revision is present, compare the original on the left with the candidate on the right. The rumble and pulse can be looped to check their joins and repetition.</p>
<p>This isolated browser review covers the character of each sound. In-game volume, spatial mixing, factory masking and machine activity are reviewed separately in Factorio.</p>
'''+''.join(controls)+'''
<button id="stop">Stop all</button>
<p>Listen for loop clicks, excessive bass pressure, harsh collapse transients, and whether the pulse and geological rumble remain distinguishable. Report any requested changes in the conversation.</p>
<script>const clips=[...document.querySelectorAll('audio')];clips.forEach(a=>a.onplay=()=>clips.forEach(b=>{if(a!==b)b.pause()}));document.querySelector('#stop').onclick=()=>clips.forEach(a=>{a.pause();a.currentTime=0})</script>'''
(args.output/"audition.html").write_text(page,encoding="utf-8")
print(json.dumps({"passed":report["passed"],"peak_bound":sum(bounds),"listening":"unverified"}))
raise SystemExit(0 if report["passed"] else 1)
