"""Verify and render native ammunition components through the maintained preset."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
BLENDER=r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
sys.path.insert(0,str(Path.home()/'.codex/skills/blender-nexus/scripts'))
from nexus_common import GpuLock,gpu_memory,verify_inventory


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(source,visited=None):
    visited=set() if visited is None else visited
    assert source not in visited,'Native component provenance cycle'
    visited.add(source)
    bundle=json.loads((source/'components.json').read_text())
    for additional in bundle.get('additional_native_sources',[]):
        origin=(source/additional['path']).resolve()
        assert additional['manifest_sha256']==sha(origin/'components.json')
        verify(origin,visited)
        native=json.loads((origin/'components.json').read_text())
        for key in ['frames','family','kind']:assert native[key]==bundle[key]
        if bundle['kind']=='impact':
            primary_session=json.loads((source/'session.json').read_text())
            extra_session=json.loads((origin/'session.json').read_text())
            assert all(primary_session[k]==extra_session[k] for k in ('tier','variant'))
        a=json.loads((source/'particles.json').read_text());b=json.loads((origin/'particles.json').read_text())
        for key in ['fps','fps_base','unit_scale']:assert a[key]==b[key]
        assert a['fps']/a['fps_base']==60
        for name in additional['components']:
            for field in ['file','manifest']:
                assert sha(source/bundle['components'][name][field])==sha(origin/native['components'][name][field])
            for obj in native['components'][name]['objects']:
                assert bundle.get('roles',{}).get(obj)==native.get('roles',{}).get(obj)
    job=json.loads((source/'cache/job.json').read_text())
    assert job['state']=='complete' and job['resources_restored'] and job['cache_inventory']
    errors=verify_inventory(source/'cache/cache',job['cache_inventory'])
    if 'trails' in bundle['components']:
        publication=json.loads((source/'trail-export-publication.json').read_text())
        assert publication['restored'] and publication['native_positions_modified'] is False
        assert publication['exporter_sha256']==sha(source/'trail-export-source.py')
        recorded={r['frame']:r for r in publication['frames']}
        for row in job['frames']:
            witness=row.get('native_witness',{}).get('trails',{})
            if witness.get('file'):
                assert sha(source/witness['file'])==witness['sha256']
                assert recorded[row['frame']]['native_buffer_sha256']==witness['sha256']
    (source/'cache-verification.json').write_text(json.dumps({'passed':not errors,'errors':errors,
        'job_sha256':sha(source/'cache/job.json')},indent=2)+'\n')
    assert not errors,errors
    for component,item in bundle['components'].items():
        receipt=source/(component+'-verification.json')
        if receipt.exists():
            result=json.loads(receipt.read_text())
            if (result['passed'] and result['input_sha256']==sha(source/item['file'])
                and result.get('manifest_sha256')==sha(source/item['manifest'])
                and result.get('verifier_sha256')==sha(HERE/'nexus_verify.py')):continue
        cmd=[BLENDER,'--background','--factory-startup','--disable-autoexec',str(source/item['file']),
            '--threads','14','--python-exit-code','1','--python',str(HERE/'nexus_verify.py'),
            '--',str(source),component]
        with (source/(component+'-verification.log')).open('w') as log:
            subprocess.run(cmd,cwd=REPO,stdout=log,stderr=subprocess.STDOUT,check=True)
        assert json.loads(receipt.read_text())['passed']
    imported_meshes=any('meshes' in item['components'] for item in bundle.get('additional_native_sources',[]))
    if bundle.get('kind') in {'flight','body'} and 'meshes' in bundle['components'] and not imported_meshes:
        path=source/'native-cycle-diagnostics.json'
        cycle=json.loads(path.read_text()) if path.exists() else {}
        if (cycle.get('component_sha256')!=sha(source/'particles.blend')
            or cycle.get('manifest_sha256')!=sha(source/'particles.json')
            or cycle.get('script_sha256')!=sha(HERE/'nexus_cycle.py')):
            cmd=[BLENDER,'--background','--factory-startup','--disable-autoexec','--threads','14',
                '--python-exit-code','1','--python',str(HERE/'nexus_cycle.py'),'--',str(source)]
            with (source/'cycle-verification.log').open('w') as log:
                subprocess.run(cmd,cwd=REPO,stdout=log,stderr=subprocess.STDOUT,check=True)
            cycle=json.loads(path.read_text())
        assert cycle['neXus_loaded'] is False
        assert cycle['source_frames']==[bundle['frames'][0],bundle['seam_evidence_frame']]
        recipe=json.loads((source/'recipe.json').read_text())
        rotating_sources={item['obj']['object'] for obj in recipe['objects'] if obj['type']=='NX_GENERATOR'
            and any(layer.get('rotation_source','PARTICLE')=='PARTICLE' for layer in obj['settings']['generator_layers'])
            for item in obj['settings']['source_emitters']}
        for row in cycle['objects']:
            first,last=row['poses']
            assert len(first['time'])==len(last['time']),'Native loop population differs'
            # Reborn particles repeat their ages. Long-lived orbit leaders keep
            # their IDs and advance by one period while their poses recur.
            elapsed=(cycle['source_frames'][1]-cycle['source_frames'][0])/60.
            persistent=(first.get('nx_id')==last.get('nx_id') and bool(first['time'])
                and all(abs((b-a)-elapsed)<1e-5 for a,b in zip(first['time'],last['time'])))
            if first['time']:
                assert row['time_max_abs_difference']<1e-5 or persistent,'Native mesh loop birth ages differ'
                assert row['radius_max_abs_difference']<1e-5,'Native mesh loop radii differ'
                assert row['position_max_abs_difference']<.01,'Native mesh loop positions differ'
                if row['source'].removesuffix('_PointCloud') in rotating_sources:
                    assert 'nx_rotation' in first and 'nx_rotation' in last,'Native mesh rotations missing'
                    assert row['rotation_matrix_max_abs_difference']<.02,'Native mesh loop orientations differ'
    print(json.dumps({'verified':str(source),'components':list(bundle['components'])}),flush=True)


def render(source,output,poses):
    verify(source)
    bundle=json.loads((source/'components.json').read_text());key=bundle['family']
    assert not output.exists(),'Render output must be a fresh revision'
    output.mkdir(parents=True)
    snapshots=output/'source-snapshots';snapshots.mkdir()
    for path in [Path(__file__),HERE/'nexus_render.py',HERE/'render.py',
                 REPO/'.codex/skills/meshy-blender-spritesheet/scripts/render_factorio_preset.py']:
        (snapshots/path.name).write_bytes(path.read_bytes())
    poses=poses or list(range(len(bundle['frames'])+(1 if bundle.get('seam_evidence_frame') and bundle.get('kind','flight') in {'flight','body'} else 0)))
    count=len(poses)
    component=next(c for c in ['trails','volumes','meshes'] if c in bundle['components'])
    command=[BLENDER,'--background','--factory-startup','--disable-autoexec','--threads','14',
        '--python-exit-code','1','--python',str(HERE/'nexus_render.py'),'--',
        '--preset-blend',str(REPO/'factorioRenderingPreset_v4.blend'),
        '--input',str(source/bundle['components'][component]['file']),
        '--asset-name',key,'--output-dir',str(output/'Render'),'--frames',str(count*2),
        '--animation-frames',str(count*2),'--directions','1','--passes','object','--quality','ultra',
        '--no-normalize','--fail-framing-risk','--fps','60','--initial-angle','0','--ortho-scale','3.2',
        '--resolution','256','--cpu-threads','14','--cpu-reserve-percent','10','--cycles-compute-device','auto']
    environment=dict(os.environ,ESIR_NATIVE_POSES=','.join(map(str,poses)))
    while any(g['free']<1280*1024**2 for g in gpu_memory()):time.sleep(5)
    started=time.time();record={'command':command,'started_at':started,'gpu_before':gpu_memory(),'source':str(source),
        'source_sha256':sha(source/'components.json'),'renderer_sha256':sha(HERE/'nexus_render.py'),
        'quality':'ultra','native_motion':True,'poses':poses or list(range(count))}
    lock=GpuLock()
    try:
        with (output/'render.log').open('w') as log:
            process=subprocess.Popen(command,cwd=REPO,env=environment,stdout=log,stderr=subprocess.STDOUT)
            try:
                (output/'launch.json').write_text(json.dumps({'pid':process.pid,'command':command,
                    'started_at':started,'source':str(source)},indent=2)+'\n')
                result=subprocess.CompletedProcess(command,process.wait())
            except BaseException:
                if process.poll() is None:process.terminate();process.wait()
                raise
    finally:lock.close()
    record.update(exit_code=result.returncode,elapsed_seconds=time.time()-started,gpu_after=gpu_memory())
    (output/'receipt.json').write_text(json.dumps(record,indent=2)+'\n')
    assert result.returncode==0,'Render failed; inspect retained log'
    manifest=json.loads((output/'Render/factorio-preset-render-manifest.json').read_text())
    assert manifest['preflight']['passed']
    print(json.dumps({'rendered':key,'passes':count*2,'seconds':record['elapsed_seconds']}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--poses',default='')
    parser.add_argument('--verify-only',action='store_true')
    args=parser.parse_args()
    if args.verify_only:verify(args.source.resolve())
    else:render(args.source.resolve(),args.output.resolve(),[int(v) for v in args.poses.split(',') if v])
