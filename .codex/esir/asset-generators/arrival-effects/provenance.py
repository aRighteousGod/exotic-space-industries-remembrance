"""Retain the tool versions and source hashes needed to reproduce this local build."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tomllib
import PIL
import numpy
import imageio_ffmpeg

HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]


def sha(path):
    digest=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()


def record(output):
    blender=Path('C:/Program Files/Blender Foundation/Blender 5.3/blender.exe')
    extension=Path(os.environ['APPDATA'])/'Blender Foundation/Blender/5.3/extensions/extensions_insydium_ltd/insydium_nexus'
    manifest=extension/'blender_manifest.toml'
    profile=json.loads((REPO/'.codex/esir/factorio-development.json').read_text())
    factorio=REPO/profile['engine_path']
    flags={'capture_output':True,'text':True,'check':True,'creationflags':subprocess.CREATE_NO_WINDOW}
    sources=list(HERE.glob('*'))+list((REPO/'scripts/qc/arrival-effects').glob('*'))
    sources+=[REPO/'exotic-space-industries-remembrance'/p for p in ('control.lua','data.lua','lib/echo-codex.lua',
        'lib/arrival-effects.lua','lib/arrival-effects-manifest.lua','prototypes/arrival-effects.lua')]
    result={'blender':{'path':str(blender),'sha256':sha(blender),'version':subprocess.run([str(blender),'--version'],**flags).stdout},
        'factorio':{'version':profile['engine_version'],'sha256':sha(factorio),'profile':profile},
        'nexus':{'manifest':tomllib.loads(manifest.read_text()),'manifest_sha256':sha(manifest),
                 'native_binary_hashes':{p.relative_to(extension).as_posix():sha(p) for p in extension.rglob('*.pyd')},
                 'note':'Installed licensed extension used locally. Its binaries and licensed content are not redistributed.'},
        'python':sys.version,'pillow':PIL.__version__,'numpy':numpy.__version__,
        'ffmpeg':{'version':imageio_ffmpeg.get_ffmpeg_version(),'sha256':sha(Path(imageio_ffmpeg.get_ffmpeg_exe()))},
        'gpu':subprocess.run(['nvidia-smi','--query-gpu=name,driver_version,memory.total','--format=csv,noheader'],**flags).stdout.strip(),
        'sources':{p.relative_to(REPO).as_posix():sha(p) for p in sources if p.is_file() and p.suffix in ('.py','.ps1','.lua','.md','.json')},
        'preset_sha256':sha(REPO/'factorioRenderingPreset_v4.blend')}
    output.write_text(json.dumps(result,indent=2));print('Recorded provenance:',output)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    record(parser.parse_args().output)
