"""Stage the compact quench base for a private native connector review."""
import hashlib
from pathlib import Path
import shutil


def stage(bundle, helper, evidence, runner):
    crop = runner.read_json(bundle/'crop-manifest.json')
    assert crop['asset_role']=='base' and crop['frames']==4 and crop['animation_frames']==1
    assert crop['directions']==4 and crop['columns']==1 and not crop['split_directions']
    assert set(crop['passes'])=={'Object','Shadow'}
    graphics = helper/'graphics/quench-draft'
    graphics.mkdir(parents=True, exist_ok=True)
    for role, filename in (('Object','body.png'),('Shadow','shadow.png')):
        part = crop['passes'][role]
        source = Path(part['path'])
        assert hashlib.sha256(source.read_bytes()).hexdigest()==part['sha256']
        shutil.copy2(source, graphics/filename)
    settings = {key:crop[key] for key in ('frame_width','frame_height','scale','shift')}
    (helper/'data-final-fixes.lua').write_text('local crop='+runner.lua(settings)+'\n'+
        Path(__file__).with_name('data-quench.lua').read_text(), encoding='utf-8')
    shutil.copy2(bundle/'crop-manifest.json', evidence/'draft-crop-manifest.json')

