"""Pack complete foam cycles with declared disappearance and exact RGBA checks."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image,ImageChops,ImageDraw

HERE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--visibility-review',type=Path,help='Explicit revision-bound per-pass exceptions independently inspected before packing')
parser.add_argument('--reuse-splash',type=Path,help='Reuse an unchanged previously rendered splash with its own immutable source bindings')
parser.add_argument('--reuse-particle',type=Path,help='Reuse an unchanged packet with its own immutable source bindings')
args=parser.parse_args();reports=[]
exceptions=json.loads(args.visibility_review.read_text()) if args.visibility_review else []
for family in ('spine','particle','splash'):
    render=args.reuse_splash if family=='splash' and args.reuse_splash else args.reuse_particle if family=='particle' and args.reuse_particle else args.source
    sources=Path(json.loads((render/'render-source.json').read_text())['sources'])
    source=render/family;output=args.output/family;output.mkdir(parents=True,exist_ok=True)
    manifest=source/'factorio-preset-render-manifest.json'
    declaration=json.loads((sources/(family+'.json')).read_text())
    binding=json.loads((render/(family+'-source.json')).read_text())
    assert binding['declaration_sha256']==hashlib.sha256((sources/(family+'.json')).read_bytes()).hexdigest(), 'Preparation declaration changed after render admission'
    assert binding['blend_sha256']==declaration['output_sha256']
    rendered=json.loads(manifest.read_text())
    assert rendered['geothermal_source_sha256']==declaration['output_sha256'], 'Render belongs to another preparation'
    assert declaration['output_sha256']==hashlib.sha256((sources/(family+'.blend')).read_bytes()).hexdigest()
    empty=declaration['empty_frames'];visibility={}
    for role in ('Object','Shadow'):
        visibility[role]={f'{i:04d}':{'state':'not-present' if i in empty else 'visible',
            'reason':'Declared transparent presentation endpoint; see component inventory for solver-empty versus authored hiding' if i in empty else
            'Solver surface and realized foam/spray instances; see frame-specific component inventory; appearance unverified'} for i in range(1,33)}
        for i in empty:
            with Image.open(source/role/f'{i:04d}.png') as image:assert image.getchannel('A').getbbox() is None
            view=source/role/('0016.png' if family=='splash' else '0001.png')
            proof=output/f'endpoint-{role}-{i}.json'
            proof.write_text(json.dumps({'render_manifest_sha256':hashlib.sha256(manifest.read_bytes()).hexdigest(),
                'pass':role,'frame':i,'component':family+' declared FLIP presentation endpoint','verdict':'pass',
                'reviewer':'automated empty-alpha check; not appearance approval',
                'reason':('Authored hidden presentation endpoint; geometry remains in the declared pose'
                    if any(component.get('vertices',0) for component in declaration['poses'][i-1]['components']) else
                    'Empty evaluated solver pose; exact alpha is empty'),
                'component_inventory':declaration['poses'][i-1],
                'source_manifest_sha256':hashlib.sha256((sources/(family+'.json')).read_bytes()).hexdigest(),
                'visibility_view':{'path':str(view),'sha256':hashlib.sha256(view.read_bytes()).hexdigest()}},indent=2)+'\n')
            visibility[role][f'{i:04d}']['evidence']={'path':str(proof),'sha256':hashlib.sha256(proof.read_bytes()).hexdigest()}
    for entry in exceptions:
        if entry['family']!=family:continue
        proof=Path(entry['evidence']['path'])
        assert hashlib.sha256(proof.read_bytes()).hexdigest()==entry['evidence']['sha256']
        receipt=json.loads(proof.read_text())
        visibility[receipt['pass']][f"{receipt['frame']:04d}"]={'state':'not-present',
            'reason':receipt['reason'],'evidence':entry['evidence']}
    file=output/'visibility.json';file.write_text(json.dumps({'render_manifest_sha256':hashlib.sha256(manifest.read_bytes()).hexdigest(),
        'passes':visibility},indent=2)+'\n')
    run=subprocess.run([sys.executable,'-B',str(HERE/'pack-render.py'),'--source',str(source),'--output',str(output),
        '--columns','8','--visibility',str(file)],capture_output=True,text=True)
    if run.returncode:raise RuntimeError(run.stdout+run.stderr)
    crop=json.loads((output/'crop-manifest.json').read_text());comparisons=0
    for role,entry in crop['passes'].items():
        with Image.open(entry['path']) as sheet:
            for i in range(32):
                with Image.open(source/role/f'{i+1:04d}.png') as raw:original=raw.crop(crop['crop'])
                x=(i%8)*original.width;y=(i//8)*original.height
                assert ImageChops.difference(original,sheet.crop((x,y,x+original.width,y+original.height))).getbbox(alpha_only=False) is None
                comparisons+=1
    contact=Image.new('RGB',(8*180,4*180),(40,47,51));draw=ImageDraw.Draw(contact)
    for i in range(32):
        with Image.open(source/'Object'/f'{i+1:04d}.png') as raw:
            thumb=raw.copy();thumb.thumbnail((160,155));x=(i%8)*180;y=(i//8)*180
            contact.paste(thumb,(x+(180-thumb.width)//2,y+15+(155-thumb.height)//2),thumb)
            draw.text((x+6,y+3),str(i+1),fill='white')
    contact.save(output/'contact.png')
    reports.append({'family':family,'raw_rgba_comparisons':comparisons,'source_manifest_sha256':hashlib.sha256(manifest.read_bytes()).hexdigest(),
        'crop_manifest_sha256':hashlib.sha256((output/'crop-manifest.json').read_bytes()).hexdigest(),
        'raw_appearance':'unverified','native_appearance':'unverified'})
(args.output/'raw-review.json').write_text(json.dumps(reports,indent=2)+'\n')
print(json.dumps(reports))
