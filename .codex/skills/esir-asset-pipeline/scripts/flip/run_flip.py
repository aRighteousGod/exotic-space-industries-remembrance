"""Run a verified FLIP/Blender job with process-local application directories.

No download, installation, promotion or simulation recipe is owned here. Paths
inside the local profile resolve relative to that profile, never the caller cwd.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

BACKEND = 'flip-1.0.9b-blender-2.93.18'
MODERN_BACKEND = 'flip-1.8.9-blender-5.3.0'
BACKENDS = {
    BACKEND: {'bake': '2.93.18', 'render': '5.1.1'},
    MODERN_BACKEND: {'bake': '5.3.0', 'render': '5.3.0'},
}


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def resolve(base, value):
    path = Path(value).expanduser()
    return (path if path.is_absolute() else base / path).resolve()


def plan(profile_path, script, output, stage, arguments, engine='bake'):
    profile_path = Path(profile_path).resolve()
    profile = json.loads(profile_path.read_text(encoding='utf-8-sig'))
    base = profile_path.parent
    backend = profile.get('backend')
    if profile.get('schema_version') != 1 or backend not in BACKENDS:
        raise ValueError('Unsupported FLIP profile; select an explicitly validated backend')
    if profile.get('package_type') not in ('full', 'source', 'demo'):
        raise ValueError('Declare full, source or demo package provenance')
    if engine not in ('bake', 'render'):
        raise ValueError('Unknown engine role')
    expected = BACKENDS[backend][engine]
    executable = profile['executables'][engine]
    if executable['version'] != expected:
        raise ValueError('Unsupported executable version for this tested transfer adapter')
    files = profile['verified_files'] + [executable]
    for item in files:
        path = resolve(base, item['path'])
        if not path.is_file() or digest(path) != item['sha256']:
            raise ValueError(f'Verified toolchain file missing or changed: {path}')
    for evidence in profile['evidence']:
        path = resolve(base, evidence['path'])
        if digest(path) != evidence['sha256']:
            raise ValueError(f'Toolchain evidence changed: {path}')
    root = resolve(base, profile['workspace'])
    output = resolve(root, output)
    allowed = [resolve(base, value) for value in profile['managed_roots']]
    if not any(output != parent and output.is_relative_to(parent) for parent in allowed):
        raise ValueError('Output must be a child of a declared managed root')
    if output.exists():
        raise ValueError(f'Use a new revision; output already exists: {output}')
    script = resolve(root, script)
    if not script.is_file():
        raise ValueError(f'Job script missing: {script}')
    addon = resolve(base, profile['addon_root'])
    if not (addon / 'flip_fluids_addon/__init__.py').is_file():
        raise ValueError('Addon root must contain flip_fluids_addon')
    command = [str(resolve(base, executable['path'])), '--background', '--factory-startup',
               '--disable-autoexec', '--threads', str(profile.get('threads', 6)),
               '--python-exit-code', '1', '--python', str(script), '--', *arguments]
    stem = output.parent / (output.stem + '-' + stage)
    if os.name == 'nt' and len(str(stem) + '-user/datafiles') >= 260:
        raise ValueError('Legacy Blender path is too long; use a shorter managed output revision')
    return {'schema_version': 1, 'stage': stage, 'backend': backend,
            'package_type': profile['package_type'], 'shipping_eligible_source': profile['package_type'] != 'demo',
            'profile': str(profile_path), 'profile_sha256': digest(profile_path),
            'script_sha256': digest(script), 'command': command, 'cwd': str(root),
            'output': str(output), 'addon_root': str(addon),
            'log': str(stem) + '.log', 'receipt': str(stem) + '-receipt.json',
            'user_root': str(stem) + '-user', 'executable_sha256': executable['sha256'],
            'isolation': 'process-local application paths; not an OS security sandbox'}


def run(record):
    for key in ('log', 'receipt', 'user_root'):
        if Path(record[key]).exists():
            raise ValueError(f'Refusing to overwrite earlier job evidence: {record[key]}')
    user = Path(record['user_root'])
    env = os.environ.copy()
    for key, name in (('BLENDER_USER_CONFIG', 'config'), ('BLENDER_USER_SCRIPTS', 'scripts'),
                      ('BLENDER_USER_DATAFILES', 'datafiles')):
        directory = user / name
        directory.mkdir(parents=True)
        env[key] = str(directory)
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    env['ESIR_FLIP_ADDON_ROOT'] = record['addon_root']
    env['ESIR_FLIP_PACKAGE_TYPE'] = record['package_type']
    env['ESIR_FLIP_BACKEND'] = record['backend']
    start = time.monotonic()
    record.update(exit_code=None, started_unix=time.time())
    try:
        with Path(record['log']).open('w', encoding='utf8') as log:
            process = subprocess.run(record['command'], cwd=record['cwd'], env=env,
                                     stdout=log, stderr=subprocess.STDOUT, check=False)
        record['exit_code'] = process.returncode
    except BaseException as error:
        record['launcher_error'] = repr(error)
        raise
    finally:
        record['seconds'] = time.monotonic() - start
        record['output_exists'] = Path(record['output']).exists()
        Path(record['receipt']).write_text(json.dumps(record, indent=2) + '\n', encoding='utf8')
    if record['exit_code'] != 0 or not record['output_exists']:
        raise RuntimeError(f"Job incomplete; inspect {record['log']}")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', type=Path, required=True)
    parser.add_argument('--script', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--stage', choices=('prepare', 'bake', 'freeze', 'verify'), required=True)
    parser.add_argument('--engine', choices=('bake', 'render'), default='bake')
    parser.add_argument('--plan', action='store_true')
    parser.add_argument('arguments', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    arguments = args.arguments[1:] if args.arguments[:1] == ['--'] else args.arguments
    record = plan(args.profile, args.script, args.output, args.stage, arguments, args.engine)
    if args.plan:
        print(json.dumps(record, indent=2))
    else:
        result = run(record)
        print(json.dumps({key: result[key] for key in ('receipt', 'exit_code', 'seconds', 'output')}))


if __name__ == '__main__':
    main()
