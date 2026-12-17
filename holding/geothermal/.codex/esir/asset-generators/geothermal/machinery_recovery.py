"""Qualify source-bound recovery of interrupted mechanical motion renders."""
import ast
import hashlib
import json
from pathlib import Path
import struct

FOLDERS=('Object','Shadow','Light A')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_receipt(path):
    path=Path(path)
    receipt=json.loads(path.read_text())
    frozen=Path(receipt['frozen_renderer'])
    assert digest(frozen)==receipt['frozen_renderer_sha256'], 'Frozen renderer changed'
    original_renderers=[value for name,value in receipt['bindings'].items() if Path(name).name=='render-geothermal.py']
    assert original_renderers==[receipt['frozen_renderer_sha256']], 'Frozen renderer is not the interrupted implementation'
    # The batch only launches the renderer. Recovery deliberately replaces that
    # orchestration; every dependency used to reconstruct the scene stays pinned.
    for name,expected in receipt['bindings'].items():
        if Path(name).name not in ('render-machinery-batch.py','render-geothermal.py'):
            assert digest(name)==expected, 'Scene dependency changed: '+name
    assert digest(receipt['prepared'])==receipt['prepared_sha256'], 'Prepared source changed'
    assert digest(receipt['completed_base_manifest'])==receipt['completed_base_manifest_sha256'], 'Base manifest changed'
    base=json.loads(Path(receipt['completed_base_manifest']).read_text())
    assert base['geothermal_source_sha256']==receipt['prepared_sha256']
    assert base['asset_name']=='thermal-lance-rig' and base['geothermal_asset_role']=='base'
    assert base['directions']==4 and base['preflight']['passed']
    complete=receipt['complete_motion_frames'];missing=receipt['missing_motion_frames']
    assert complete and complete==list(range(1,len(complete)+1)), 'Completed frames must be an exact prefix'
    assert missing and missing==list(range(len(complete)+1,129)), 'Recovery must cover exactly the missing poses'
    assert set(receipt['frames'])==set(FOLDERS), 'Incomplete pass set'
    log_path=Path(receipt['role_log'])
    assert digest(log_path)==receipt['role_log_sha256'], 'Original completion log changed'
    log=log_path.read_text()
    if receipt.get('recovery_parent'):
        validate_recovery_chain(receipt,base,log)
        return receipt,base
    for folder in FOLDERS:
        rows=receipt['frames'][folder]
        assert set(rows)=={str(frame) for frame in complete}, 'Incomplete witnessed frame inventory'
        for frame in complete:
            row=rows[str(frame)];source=Path(row['path'])
            assert source.resolve()==(log_path.parent/folder/f'{frame:04d}.png').resolve(), 'Frame mapping changed'
            assert digest(source)==row['sha256'], 'Retained frame changed'
            assert "Saved: '"+str(source)+"'" in log, 'Missing native pass-save witness'
    for frame in complete:
        assert "Saved: '"+str(log_path.parent/f'Composite{frame:04d}.png')+"'" in log, 'Missing final compositor witness'
    return receipt,base


def validate_recovery_chain(receipt,base,log):
    """Retain original witnesses through a second interruption, without merged logs."""
    chain=receipt['recovery_parent']
    for name in ('receipt','journal','contract','qualification'):
        assert digest(chain[name])==chain[name+'_sha256'], 'Recovery evidence changed: '+name
    parent,parent_base=validate_receipt(chain['receipt'])
    for key in ('prepared_sha256','completed_base_manifest_sha256','frozen_renderer_sha256','bindings'):
        assert receipt[key]==parent[key], 'Recovery scene lineage changed: '+key
    assert base==parent_base
    journal=json.loads(Path(chain['journal']).read_text())
    contract=json.loads(Path(chain['contract']).read_text())
    assert journal['contract']==contract and contract['receipt_sha256']==chain['receipt_sha256']
    assert Path(contract['receipt']).resolve()==Path(chain['receipt']).resolve()
    assert contract['original_run']==parent['run_id'] and contract['frozen_renderer_sha256']==parent['frozen_renderer_sha256']
    assert contract['blender']=='5.3.0' and contract['build']=='02f0899d78e3'
    for name,field in (('wrapper','wrapper_sha256'),('helper','helper_sha256'),('journal_helper','journal_sha256')):
        assert digest(chain[name])==contract[field], 'Historical recovery implementation changed'
    qualified=json.loads(Path(chain['qualification']).read_text())
    assert qualified['preflight']['passed'] and qualified['preflight']['framing_checked_poses']==128
    assert qualified['geothermal_source_sha256']==parent['prepared_sha256']
    assert qualified['geothermal_render_generator_sha256']==parent['frozen_renderer_sha256']
    assert qualified['scene']['render_quality']==base['scene']['render_quality']
    assert qualified['ortho_scale']==base['ortho_scale'] and qualified['animation_frames']==32 and qualified['directions']==4
    args=contract['argv']
    argument=lambda name:args[args.index(name)+1]
    assert Path(argument('--input')).resolve()==Path(parent['prepared']).resolve()
    assert Path(argument('--preset-blend')).resolve()==Path(base['preset_blend']).resolve()
    assert float(argument('--ortho-scale'))==base['ortho_scale']
    assert '--no-normalize' in args and '--no-auto-ortho-scale' in args
    for name,value in {'--asset-role':'motion','--asset-name':'thermal-lance-rig','--frames':'128','--directions':'4',
        '--animation-frames':'32','--initial-angle':'0','--passes':'object,shadow,light-alpha','--quality':'ultra',
        '--cycles-compute-device':'cuda','--tile-size':'64','--preset-world-strength-scale':'3','--preset-sun-energy-scale':'1.15'}.items():
        assert argument(name)==value, 'Recovery render setting changed: '+name
    resources=qualified['scene']['render_resources']
    assert resources['cycles_device']['selected']=='CUDA' and resources['cycles_device']['scene_device']=='GPU'
    assert not resources['cycles_device']['include_cpu'] and resources['cpu']['threads']==int(argument('--cpu-threads'))
    assert int(argument('--cpu-threads')) in (6,14)
    assert contract['camera_ortho_stored']==struct.unpack('f',struct.pack('f',base['ortho_scale']))[0]
    assert journal['folders']==list(FOLDERS) and journal['frames']==list(range(1,129))
    complete=receipt['complete_motion_frames'];adopted=parent['complete_motion_frames']
    assert set(journal['complete'])=={str(frame) for frame in complete}
    assert set(journal['adopted'])=={str(frame) for frame in adopted}
    output=Path(chain['journal']).parent
    assert Path(argument('--output-dir')).resolve()==output.resolve()
    new=[frame for frame in complete if frame not in adopted]
    assert new and new==list(range(len(adopted)+1,len(complete)+1))
    progress=[json.loads(line) for line in log.splitlines() if line.startswith('{"recovered_frame"')]
    assert [row['recovered_frame'] for row in progress]==new and all(row['remaining']==128-row['recovered_frame'] for row in progress)
    for folder in FOLDERS:
        assert set(receipt['frames'][folder])==set(journal['complete'])
        for frame in complete:
            row=receipt['frames'][folder][str(frame)];source=Path(row['path'])
            assert source.resolve()==(output/folder/f'{frame:04d}.png').resolve()
            assert digest(source)==row['sha256']==journal['complete'][str(frame)][folder]['sha256']
            if frame in adopted:
                prior=parent['frames'][folder][str(frame)]
                assert row['sha256']==prior['sha256']
                assert journal['adopted'][str(frame)]['sources'][folder]==prior, 'Adopted provenance changed'
                assert journal['adopted'][str(frame)]['evidence']['receipt_sha256']==chain['receipt_sha256']
            else:
                assert "Saved: '"+str(source)+"'" in log, 'Missing recovered pass witness'
    for frame in new:
        assert "Saved: '"+str(output/f'Composite{frame:04d}.png')+"'" in log, 'Missing recovered compositor witness'


def frozen_program(path):
    """Expose the exact frozen functions before calling their normal entrypoint."""
    path=Path(path)
    tree=ast.parse(path.read_text(),filename=str(path))
    expected=ast.parse('preset.main()').body[0]
    assert ast.dump(tree.body[-1])==ast.dump(expected), 'Unexpected frozen entrypoint'
    tree.body.pop()
    return compile(tree,str(path),'exec')


def inspect_png(path,dimensions):
    from PIL import Image
    path=Path(path)
    header=path.read_bytes()[:26]
    assert header[:8]==b'\x89PNG\r\n\x1a\n', 'Not a PNG'
    width,height,depth,color=struct.unpack('>IIBB',header[16:26])
    assert [width,height]==list(dimensions) and depth==16 and color==6, 'Frame dimensions or channels changed'
    with Image.open(path) as bitmap:bitmap.verify()
    return {'width':width,'height':height,'depth':depth}
