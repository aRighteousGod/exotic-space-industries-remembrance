"""Round-trip every atlas cell against its authored frame and registration."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageChops


def verify(packed,renders):
    manifest=json.loads((packed/'manifest.json').read_text())
    checks=[]; costs={'png_bytes':0,'decoded_bytes':0}; counts={}
    def check(name,condition,detail=None):
        checks.append({'name':name,'passed':bool(condition),'detail':detail})
        if not condition: raise AssertionError(name+': '+str(detail))
    check('master-timing',manifest['fps']==60 and manifest['master_frames']==288 and manifest['seconds']==4.8)
    for variant in manifest['variants']:
        name=variant['name']; occupied={}; count=0
        for layer in variant['layers']:
            role=layer['role']; width,height=layer['width'],layer['height']; box=tuple(layer['source_bbox'])
            check(name+'/'+layer['name']+'/frame-limit',0<layer['frames']<=255)
            check(name+'/'+layer['name']+'/registration',layer['shift']==[(box[0]+width/2-168)/32,(box[1]+height/2-168)/32])
            decoded_frames=[]
            for stripe in layer['stripes']:
                path=packed/stripe['file']
                check(stripe['file']+'/hash',hashlib.sha256(path.read_bytes()).hexdigest()==stripe['sha256'])
                with Image.open(path) as atlas:
                    check(stripe['file']+'/dimensions',atlas.size==(width*stripe['width_in_frames'],height*stripe['height_in_frames']))
                    costs['decoded_bytes']+=atlas.width*atlas.height*4;costs['png_bytes']+=path.stat().st_size
                    for i in range(stripe['frames_used']):
                        x=i%stripe['width_in_frames']*width;y=i//stripe['width_in_frames']*height
                        decoded_frames.append(atlas.crop((x,y,x+width,y+height)))
            check(name+'/'+layer['name']+'/stripe-frame-count',len(decoded_frames)==layer['frames'])
            for i,cell in enumerate(decoded_frames):
                frame=layer['offset']+i+1
                occupied.setdefault(role,set())
                check(name+'/'+layer['name']+f'/{frame}/unique-tick',frame not in occupied[role])
                occupied[role].add(frame)
                with Image.open(renders/name/role/f'{frame:04d}.png') as src:
                    expected=src.resize((336,336),Image.Resampling.LANCZOS)
                check(name+'/'+layer['name']+f'/{frame}/frame-hash',hashlib.sha256(expected.tobytes()).hexdigest()==layer['frame_sha256'][i])
                check(name+'/'+layer['name']+f'/{frame}/atlas-pixels',ImageChops.difference(cell,expected.crop(box)).getbbox(alpha_only=False) is None)
                count+=1
        for role,ticks in occupied.items():
            check(name+'/'+role+'/continuous-segments',sorted(ticks)==list(range(min(ticks),max(ticks)+1)))
            for frame in set(range(1,289))-ticks:
                with Image.open(renders/name/role/f'{frame:04d}.png') as src:
                    check(name+'/'+role+f'/{frame}/trimmed-empty',src.resize((336,336),Image.Resampling.LANCZOS).getchannel('A').getbbox() is None)
        counts[name]=count
    check('measured-costs',costs=={k:manifest[k] for k in costs},costs)
    result={'passed':all(c['passed'] for c in checks),'checks':len(checks),'atlas_frames_verified':counts,'costs':costs,
            'scope':'All atlas cells, temporal segment boundaries, layer registration and empty trims; native playback is separate.'}
    (packed/'roundtrip-verification.json').write_text(json.dumps(result,indent=2))
    return result


if __name__=='__main__':
    from host_resources import cpu_policy
    cpu_policy()
    p=argparse.ArgumentParser();p.add_argument('--packed',type=Path,required=True);p.add_argument('--renders',type=Path,required=True)
    args=p.parse_args();print(json.dumps(verify(args.packed,args.renders),indent=2))
