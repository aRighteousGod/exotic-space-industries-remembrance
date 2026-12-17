"""Create a local playback review from hash-bound native captures, without retiming."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile
import sys

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'scripts/media-review'))
from geothermal import load_native
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--run',required=True)
parser.add_argument('--video',action='store_true',help='Encode a silent lossless review video at the original 60-tick timing')
args=parser.parse_args()
assert len(args.run)==32 and all(c in '0123456789abcdef' for c in args.run)
archive=ROOT/'.factorio-qc/managed'/args.run/'evidence.zip'
output=ROOT/'output/meshy/geothermal/native-review'/args.run
archive,output,receipt,result,frames,hashes=load_native(ROOT,args.run,require_samples=True,verify=False)
ticks=[row['tick'] for row in frames]
terminal_hold_ticks=2
for row in frames:
    row['file']=Path(row['path']).name
    assert hashlib.sha256((output/row['file']).read_bytes()).hexdigest()==hashes[row['file']]
    row['sha256']=hashes[row['file']]
record={'run_id':args.run,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
        'input_hash':receipt['input_hash'],'engine_version':receipt['engine_version'],'simulation_ticks_per_second':60,
        'last_frame_hold_ticks':terminal_hold_ticks,
        'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'frames':frames,'verdict':'unverified: review actual playback and frame transitions'}
(output/'playback-review.json').write_text(json.dumps(record,indent=2)+'\n')
page='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Purge native playback</title>
<style>body{background:#20262a;color:#eee;font:16px system-ui;margin:24px}main{max-width:900px;margin:auto}
img{display:block;max-width:100%;background:#15191c}button,input,select{font:inherit;margin:8px 8px 8px 0}
input{width:65%}p{max-width:820px}code{color:#a8d8d9}</style><main>
<h1>Purge native playback</h1><p>Actual Factorio screenshots in simulation-tick order.
This viewer does not generate or interpolate effect frames. Inspect stream attachment,
overlap, target visibility and clearing at the captured gameplay zoom.</p>
<img id="picture" width="800" height="640" alt="Native purge capture">
<button id="previous" aria-label="Previous captured frame">Previous frame</button>
<button id="play">Pause</button><button id="next" aria-label="Next captured frame">Next frame</button>
<select id="speed" aria-label="Playback speed"><option value="1">Normal speed</option>
<option value="0.25">Quarter speed</option></select><input id="frame" type="range" min="0" value="0">
<div><button id="loop-start">Set loop start</button><button id="loop-end">Set loop end</button>
<button id="loop-reset">Loop full sequence</button><span id="loop-label"></span></div>
<p id="detail"></p><p>Run <code id="run"></code>. Native capture success is separate from appearance acceptance.</p>
<script>const record=RECORD;const frames=record.frames;let index=0,playing=true,last=performance.now(),elapsed=0;
let loopStart=0,loopEnd=frames.length-1;
const images=frames.map(f=>{const image=new Image();image.src=f.file;return image});
const picture=document.querySelector('#picture'),slider=document.querySelector('#frame'),button=document.querySelector('#play');
slider.max=frames.length-1;document.querySelector('#run').textContent=record.run_id;
function show(){const f=frames[index];picture.src=images[index].src;slider.value=index;
document.querySelector('#detail').textContent=`Frame ${index} / tick ${f.tick} / ${f.phase} / fluid ${f.fluid.toFixed(2)}`;
document.querySelector('#loop-label').textContent=`Loop ${loopStart}–${loopEnd}`+(loopEnd===frames.length-1?` / final captured frame held ${record.last_frame_hold_ticks} ticks (chosen hold)`:'');}
button.onclick=()=>{playing=!playing;button.textContent=playing?'Pause':'Play';last=performance.now()};
function seek(next){index=Math.max(0,Math.min(frames.length-1,next));playing=false;button.textContent='Play';elapsed=0;show()}
slider.oninput=()=>seek(Number(slider.value));
document.querySelector('#previous').onclick=()=>seek(index-1);
document.querySelector('#next').onclick=()=>seek(index+1);
document.querySelector('#loop-start').onclick=()=>{loopStart=index;loopEnd=Math.max(loopEnd,index);elapsed=0;show()};
document.querySelector('#loop-end').onclick=()=>{loopEnd=index;loopStart=Math.min(loopStart,index);elapsed=0;show()};
document.querySelector('#loop-reset').onclick=()=>{loopStart=0;loopEnd=frames.length-1;elapsed=0;show()};
function update(now){if(playing){elapsed+=(now-last)*Number(document.querySelector('#speed').value);
if(index<loopStart||index>loopEnd){index=loopStart;elapsed=0;show()}
let changed=false,duration;while(elapsed>=(duration=(index+1<frames.length?frames[index+1].tick-frames[index].tick:record.last_frame_hold_ticks)*1000/60)){
elapsed-=duration;index=index<loopEnd?index+1:loopStart;changed=true}if(changed)show()}last=now;requestAnimationFrame(update)}
Promise.all(images.map(image=>image.decode())).then(()=>{last=performance.now();show();requestAnimationFrame(update)});
</script></main></html>'''
(output/'playback.html').write_text(page.replace('RECORD',json.dumps(record)),encoding='utf8')
if args.video:
    # A review derivative only: repeat captured frames for their observed tick
    # duration, without motion interpolation or changes to the authoritative PNGs.
    from PIL import Image
    import imageio_ffmpeg
    video=output/'playback-lossless.mp4'
    pending=output/'playback-lossless.partial.mp4'
    assert not video.exists() and not pending.exists(), 'Retain the existing video or interrupted output before encoding again'
    durations=[frames[i+1]['tick']-row['tick'] if i+1<len(frames) else terminal_hold_ticks
               for i,row in enumerate(frames)]
    assert all(isinstance(value,int) and 0<value<=6 for value in durations)
    with Image.open(output/frames[0]['file']) as first:
        size=first.size
    executable=Path(imageio_ffmpeg.get_ffmpeg_exe())
    command=[str(executable),'-nostdin','-hide_banner','-loglevel','warning',
             '-f','rawvideo','-pixel_format','rgb24','-video_size',f'{size[0]}x{size[1]}',
             '-framerate','60','-i','pipe:0','-an','-c:v','libx264','-preset','medium',
             '-crf','0','-pix_fmt','yuv444p','-threads','6','-movflags','+faststart',str(pending)]
    with (output/'playback-encode.log').open('wb') as log:
        process=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=log,stderr=log)
        try:
            for row,duration in zip(frames,durations):
                with Image.open(output/row['file']) as source:
                    assert source.size==size
                    pixels=source.convert('RGB').tobytes()
                for _ in range(duration):
                    process.stdin.write(pixels)
        finally:
            process.stdin.close()
            code=process.wait()
    assert code==0, f'Video encode failed ({code}); retain log and partial output'
    pending.rename(video)
    video_record={'run_id':args.run,'source_review_sha256':hashlib.sha256((output/'playback-review.json').read_bytes()).hexdigest(),
        'video_sha256':hashlib.sha256(video.read_bytes()).hexdigest(),
        'encoder_sha256':hashlib.sha256(executable.read_bytes()).hexdigest(),
        'command':command,'size':size,'fps':60,'encoded_frames':sum(durations),
        'source_frame_durations':durations,'last_frame_hold_ticks':terminal_hold_ticks,'audio':False,
        'method':'Original RGB screenshot samples held for observed tick intervals; no interpolation. Lossless YUV444 encode; raw PNGs remain authoritative.',
        'verdict':'Unverified: actual playback still requires inspection'}
    (output/'playback-video.json').write_text(json.dumps(video_record,indent=2)+'\n')
print(json.dumps({'path':str(output/'playback.html'),'frames':len(frames),'ticks':frames[-1]['tick']-frames[0]['tick']}))
