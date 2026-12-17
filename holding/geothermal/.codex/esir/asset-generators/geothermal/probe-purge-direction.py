"""Bind a fresh private orientation fixture to an unchanged compact catalogue."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[4]
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--trace',action='store_true')
    args=parser.parse_args()
    source=args.source.resolve(strict=True);work=args.output.resolve(strict=True)
    if not work.is_relative_to(ROOT/'output') or list(work.iterdir()):
        raise ValueError('Use a new registered empty task dossier')
    catalogue=json.loads(source.read_text())
    for row in catalogue['files']:
        assert sha(ROOT/row['source'])==row['sha256']
    for row in catalogue['sources']:
        assert sha(ROOT/row['path'])==row['sha256']
    allowed={'scripts/qc/geothermal-presentation/render.py',
             'scripts/qc/geothermal-presentation/purge-orientation-data.lua',
             'scripts/qc/geothermal-presentation/visual-purge-orientation.lua'}
    changes=[]
    for row in catalogue['implementation']:
        digest=sha(ROOT/row['path'])
        if digest!=row['sha256']:
            assert row['path'].replace('\\','/') in allowed
            changes.append({'path':row['path'],'before':row['sha256'],'after':digest})
            row['sha256']=digest
    catalogue['sources'].append({'path':str(source.relative_to(ROOT)),'sha256':sha(source)})
    catalogue['native_orientation_probe']['followup']={'source':str(source.relative_to(ROOT)),
        'implementation_changes':changes,'observer':'validated new explosion entity from creation script event'}
    if args.trace:
        from PIL import Image,ImageDraw
        cell=Image.new('RGBA',(512,512));draw=ImageDraw.Draw(cell)
        draw.polygon([(256,10),(226,74),(246,74),(246,210),(266,210),(266,74),(286,74)],fill=(255,0,0,255))
        draw.rectangle((126,440,386,454),fill=(0,90,255,255))
        draw.rectangle((246,246,266,266),fill=(255,0,255,255))
        atlas=Image.new('RGBA',(4096,2048))
        for index in range(32):atlas.paste(cell,((index%8)*512,(index//8)*512))
        axis=work/'purge-axis.png';atlas.save(axis)
        catalogue['files'].append({'source':str(axis.relative_to(ROOT)),'target':'qc/purge-axis.png','sha256':sha(axis)})
        catalogue['native_orientation_probe']['diagnostic_axis']='Red authored top; blue authored bottom; magenta impact pivot. Synthetic QC only.'
    target=work/'turret';target.mkdir()
    (target/'native-catalogue.json').write_text(json.dumps(catalogue,indent=2)+'\n')
    command=[sys.executable,'-B',str(ROOT/'scripts/qc/geothermal-presentation/render.py'),
        '--engine',str(ROOT/'.factorio-qc/engine-2.1.24/bin/x64/factorio.exe'),
        '--draft-bundle',str(target),'--asset','purge','--foam-orientation-probe']
    if args.trace:command.append('--foam-orientation-trace')
    plan=subprocess.run(command+['--plan'],cwd=ROOT,capture_output=True,text=True,check=True)
    (work/'native-plan.json').write_text(plan.stdout)
    (work/'native-command.json').write_text(json.dumps(command,indent=2)+'\n')
    with (work/'native.log').open('x',encoding='utf8') as log:
        result=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    (work/'native-exit.json').write_text(json.dumps({'exit_code':result.returncode})+'\n')
    if result.returncode:raise RuntimeError('Inspect retained native evidence before retry')
    print('Native orientation comparison and managed closeout completed.')


if __name__=='__main__':main()
