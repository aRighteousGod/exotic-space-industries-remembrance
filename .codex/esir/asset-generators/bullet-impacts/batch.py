"""Sequential Ultra pilot renders with a 1 GiB GPU reserve and no CPU co-render."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(Path.home()/'.codex/skills/blender-nexus/scripts'))
from nexus_common import GpuLock, gpu_memory


def run(root, keys, catalogue_path=None, source=None):
    catalogue_path = (catalogue_path or HERE/'catalogue.json').resolve()
    catalogue = json.loads(catalogue_path.read_text())
    if (root/'catalogue.json').read_bytes() != catalogue_path.read_bytes():
        raise ValueError('Use a fresh root for a changed catalogue')
    source = (source or root/'source/independent.blend').resolve()
    environment = dict(os.environ, ESIR_IMPACT_CATALOGUE=str(catalogue_path))
    frames = sum(t['frames'] for t in catalogue['tiers'])*len(catalogue['variants'])*2
    for key in keys:
        assert key in {f['key'] for f in catalogue['families']}
        output = root/'renders'/key
        if output.exists():
            raise FileExistsError('Use a fresh render root: '+str(output))
        while True:
            observed = gpu_memory()
            ready = bool(observed) and all(g['free'] >= 1280*1024**2 for g in observed)
            (root/'gpu-wait.json').write_text(json.dumps({'family': key, 'time': time.time(),
                'state': 'ready' if ready else 'waiting', 'gpu': observed}, indent=2)+'\n')
            if ready:
                break
            time.sleep(5)
        command = [r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe',
            '--background', '--factory-startup', '--disable-autoexec', '--threads', '14', '--python-exit-code', '1',
            '--python', str(HERE/'render_pilot.py'), '--', '--preset-blend', str(ROOT/'factorioRenderingPreset_v4.blend'),
            '--input', str(source), '--asset-name', key, '--output-dir', str(output),
            '--frames', str(frames), '--animation-frames', str(frames), '--directions', '1', '--passes', 'object',
            '--quality', 'ultra', '--no-normalize', '--fail-framing-risk', '--fps', '60', '--initial-angle', '0',
            '--ortho-scale', str(catalogue['ortho_scale']), '--resolution', str(catalogue['render_resolution']),
            '--cpu-threads', '14', '--cpu-reserve-percent', '10', '--cycles-compute-device', 'auto']
        lock = GpuLock()
        record = {'family': key, 'command': command, 'started': time.time(), 'gpu_before': gpu_memory(),
            'cpu_corender': False, 'quality': 'ultra', 'generator_sha256': hashlib.sha256((HERE/'render_pilot.py').read_bytes()).hexdigest()}
        record['catalogue_sha256'] = hashlib.sha256(catalogue_path.read_bytes()).hexdigest()
        record['effect_generator_sha256'] = hashlib.sha256((HERE.parent/'bullet-visuals/vivid_effects.py').read_bytes()).hexdigest()
        try:
            if any(g['free'] < 1024**3 for g in record['gpu_before']):
                raise RuntimeError('VRAM headroom below 1 GiB')
            with (root/(key+'-render.log')).open('w') as log:
                result = subprocess.run(command, cwd=ROOT, env=environment, stdout=log, stderr=subprocess.STDOUT)
            record.update(exit_code=result.returncode, elapsed_seconds=time.time()-record['started'], gpu_after=gpu_memory())
        finally:
            lock.close()
        (root/(key+'-render-receipt.json')).write_text(json.dumps(record, indent=2)+'\n')
        if result.returncode:
            raise RuntimeError('Render failed: '+key)
        manifest = json.loads((output/'factorio-preset-render-manifest.json').read_text())
        assert manifest['preflight']['passed'] and manifest['quality'] == 'ultra'
        print(json.dumps({'family': key, 'frames': frames, 'seconds': record['elapsed_seconds']}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--families', default='piercing,uranium,compound,cryo,oxyfluoride,hexafluoride,arc,neutron')
    parser.add_argument('--catalogue', type=Path)
    parser.add_argument('--source', type=Path)
    args = parser.parse_args()
    run(args.root.resolve(), args.families.split(','), args.catalogue, args.source)
