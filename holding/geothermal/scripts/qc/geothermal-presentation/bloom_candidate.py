"""Hash-bound organ atlases for a private native review; never promote media."""
import hashlib
import json
import math
from pathlib import Path
import shutil

from PIL import Image

ORGANS=('root','node','siphon','brood-loom','furnace')
PASSES={'Object':'body','Shadow':'shadow','Light A':'glow'}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def resolve(path, parent):
    path=Path(path)
    return (path if path.is_absolute() else parent/path).resolve()


def load(bundle):
    """Validate the entire catalogue before writing anything into the fixture."""
    path=Path(bundle)/'bloom-candidate.json'
    catalogue=json.loads(path.read_text(encoding='utf-8'))
    assert catalogue['schema']==1 and set(catalogue['organs'])==set(ORGANS), 'Need exactly five organs'
    bindings={str(path.resolve()):digest(path)}
    assets=[]
    for name in ORGANS:
        row=catalogue['organs'][name]
        manifest=resolve(row['crop_manifest'],path.parent)
        assert digest(manifest)==row['crop_manifest_sha256'], 'Crop manifest changed: '+name
        bindings[str(manifest)]=row['crop_manifest_sha256']
        crop=json.loads(manifest.read_text(encoding='utf-8'))
        assert crop['asset_role']=='full' and crop['frames']==crop['animation_frames']==32
        assert crop['directions']==1 and crop['columns']==8 and crop['rows']==4
        assert not crop['split_directions'] and not crop['split_groups'] and crop['groups']==1
        assert crop['alpha_placeholder'] is False, 'Require reviewed visibility packing'
        assert set(crop['passes']) in ({'Object','Shadow'},{'Object','Shadow','Light A'})
        width,height=crop['frame_width'],crop['frame_height']
        assert all(type(value) is int and 0<value<=4096 for value in (width,height))
        assert isinstance(crop['scale'],(int,float)) and math.isfinite(crop['scale']) and crop['scale']>0
        assert len(crop['shift'])==2 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in crop['shift'])
        asset={'name':name,**{key:crop[key] for key in ('frame_width','frame_height','scale','shift')},'passes':{}}
        for role,part in crop['passes'].items():
            source=resolve(part['path'],manifest.parent)
            assert digest(source)==part['sha256'], 'Atlas changed: '+name+' '+role
            with Image.open(source) as bitmap:
                assert bitmap.size==(width*8,height*4) and bitmap.mode=='RGBA', 'Atlas dimensions/channels differ'
                bitmap.verify()
            header=source.read_bytes()[:26]
            assert header[:8]==b'\x89PNG\r\n\x1a\n' and header[24]==part['bit_depth'] and header[25]==6
            assert part['bit_depth'] in (8,16)
            bindings[str(source)]=part['sha256']
            asset['passes'][PASSES[role]]={'source':str(source),'sha256':part['sha256'],
                'filename':name+'-'+PASSES[role]+'.png'}
        assets.append(asset)
    return {'catalogue_sha256':bindings[str(path.resolve())],'bindings':bindings,'assets':assets}


def verify_staged(record):
    for path,expected in record['bindings'].items():
        assert digest(path)==expected, 'Bloom candidate input changed during capture'
    for row in record['staged']:
        assert digest(row['path'])==row['sha256'], 'Private Bloom atlas changed during capture'


def stage(bundle, helper, evidence, runner):
    record=load(bundle)
    graphics=helper/'graphics/bloom-draft'
    assert not graphics.exists(), 'Preserve existing private Bloom staging'
    graphics.mkdir(parents=True)
    staged=[]
    settings=[]
    for asset in record['assets']:
        row={key:asset[key] for key in ('name','frame_width','frame_height','scale','shift')}
        row['passes']={}
        for role,part in asset['passes'].items():
            target=graphics/part['filename']
            shutil.copy2(part['source'],target)
            staged.append({'path':str(target),'sha256':part['sha256']})
            row['passes'][role]='__esir-qc-native-tests__/graphics/bloom-draft/'+part['filename']
        settings.append(row)
    record['staged']=staged
    verify_staged(record)
    (helper/'data-final-fixes.lua').write_text('local organs='+runner.lua(settings)+'\n'+
        'local candidate_sha256='+runner.lua(record['catalogue_sha256'])+'\n'+
        Path(__file__).with_name('data-bloom.lua').read_text(encoding='utf-8'),encoding='utf-8')
    shutil.copy2(bundle/'bloom-candidate.json',evidence/'bloom-candidate.json')
    for name in ORGANS:
        row=json.loads((bundle/'bloom-candidate.json').read_text())['organs'][name]
        shutil.copy2(resolve(row['crop_manifest'],bundle),evidence/(name+'-crop-manifest.json'))
    (evidence/'bloom-staged-inputs.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8')
    return record


def verify_log(log, record):
    marker='ESIR_BLOOM_DRAFT '+record['catalogue_sha256']+' organs=5 frames=32'
    assert marker in log, 'Missing resolved five-organ draft witness'
