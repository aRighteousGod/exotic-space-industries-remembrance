"""Mux full-cadence rendered previews with the selected original sound cues."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import imageio_ffmpeg
from PIL import Image
from host_resources import cpu_policy


def export(renders,audio,output,variants):
    policy=cpu_policy();output.mkdir(parents=True,exist_ok=True)
    for variant in variants:
        manifest=json.loads((renders/variant/'render-manifest.json').read_text())
        if manifest['state']!='complete' or len(manifest['rendered'])!=288:raise ValueError('Incomplete source render')
        target=output/(variant+'.mp4')
        command=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-y','-f','rawvideo','-pixel_format','rgb24',
            '-video_size','672x672','-framerate','60','-i','pipe:0','-i',str(audio/(variant+'.ogg')),
            '-map','0:v:0','-map','1:a:0','-c:v','libx264','-threads',str(policy['threads']),'-preset','medium',
            '-crf','18','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-movflags','+faststart','-t','4.8',str(target)]
        with (output/(variant+'.log')).open('wb') as log:
            worker=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                for frame in range(1,289):
                    composite=Image.new('RGBA',(672,672),(48,51,57,255))
                    for layer in ('ground','rear','front','luminous'):
                        with Image.open(renders/variant/layer/f'{frame:04d}.png') as source:composite.alpha_composite(source)
                    worker.stdin.write(composite.convert('RGB').tobytes())
                worker.stdin.close()
                if worker.wait(timeout=120):raise RuntimeError('Preview encoder failed')
            finally:
                if worker.poll() is None:worker.terminate();worker.wait(timeout=15)
        # Decode the final file to verify the expected 288 video frames and duration.
        decoded=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-i',str(target),'-map','0:v:0',
            '-f','null','-'],capture_output=True,text=True,creationflags=subprocess.CREATE_NO_WINDOW)
        text=decoded.stderr
        if decoded.returncode or 'frame=  288' not in text or '00:00:04.80' not in text:
            raise RuntimeError('Muxed preview verification failed: '+text[-1000:])
        record={'variant':variant,'file':target.name,'frames':288,'fps':60,'duration_seconds':4.8,
            'audio_source':str((audio/(variant+'.ogg')).resolve()),'bytes':target.stat().st_size,
            'cpu_policy':policy,'verified':True,'command':command}
        (output/(variant+'.json')).write_text(json.dumps(record,indent=2))
        print(json.dumps({k:v for k,v in record.items() if k not in ('command','cpu_policy')}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--renders',type=Path,required=True);parser.add_argument('--audio',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--variant',choices=('witness-engine','palimpsest','black-suture'))
    args=parser.parse_args();export(args.renders,args.audio,args.output,[args.variant] if args.variant else ['witness-engine','palimpsest','black-suture'])
