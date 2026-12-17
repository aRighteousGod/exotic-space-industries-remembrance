"""Pinned portable tools and existing ESIR artifact registration."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile
import uuid
import sys
import re

from media_core import identity, read_json, run_process, write_json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LOCK = read_json(HERE / 'toolchain.lock.json')
RESERVE = 10 * 1024 ** 3


def storage(root, action, **data):
    """Only the existing registry owns retention; request files are transient."""
    request = {'action': action, 'repo': str(root), **data}
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', encoding='utf-8', delete=False) as stream:
        json.dump(request, stream)
        path = Path(stream.name)
    try:
        output = run_process(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', HERE / 'storage.ps1',
                              '-Request', path], timeout=900)
        return json.loads(output.decode('utf-8-sig'))
    finally:
        path.unlink(missing_ok=True)


def register(root, path, classification, retained=(), engine='media-tools', scenario='review'):
    return storage(root, 'register', payload=str(path), classification=classification,
                   retained=[str(p) for p in retained], engine=engine, scenario=scenario,
                   reproduction='python -B scripts/media-review/media_review.py --request <retained-request.json>')


def tool_roots(root=ROOT):
    return [Path(root) / 'output/media-review-tools', Path('D:/ESIR/media-review-tools')]


def locate_tools(root=ROOT):
    tools, records = {}, {}
    for name, lock in LOCK.items():
        if name == 'schema_version':
            continue
        for base in tool_roots(root):
            receipt = base / lock['identity'] / 'installed.json'
            if receipt.is_file():
                record = read_json(receipt)
                if record.get('archive_sha256') != lock['sha256']:
                    raise ValueError('Installed tool receipt disagrees with toolchain lock')
                for command, info in record['executables'].items():
                    if identity(info['path']) != info:
                        raise ValueError('Installed executable changed: ' + command)
                    tools[command] = info['path']
                records[name] = record
                break
    import PIL
    import numpy
    records['inspection'] = {'python': sys.version, 'python_executable': identity(sys.executable),
                             'pillow': PIL.__version__, 'numpy': numpy.__version__,
                             'implementation': [identity(p) for p in HERE.glob('*.py')]}
    tools['records'] = records
    return tools


def choose_root(required_bytes, root=ROOT):
    for base in tool_roots(root):
        existing = base
        while not existing.exists() and existing != existing.parent:
            existing = existing.parent
        if existing.exists() and shutil.disk_usage(existing).free >= required_bytes + RESERVE:
            return base
    raise ValueError('Insufficient capacity for new tools while retaining 10 GiB reserve')


def register_tool_payload(root, destination, scenario):
    """Housekeeping owns the local receipt; external overflow stays report-only/protected."""
    destination = Path(destination).resolve()
    if destination.is_relative_to(Path(root).resolve()):
        return register(root, destination, 'protected-evidence', scenario=scenario), destination
    if not destination.is_relative_to(Path('D:/ESIR/media-review-tools').resolve()) or destination.exists():
        raise ValueError('External installation must be a fresh D:/ESIR media-review-tools path')
    ledger = Path(root) / 'output/media-review-tools/overflow-ledgers' / uuid.uuid4().hex
    run = register(root, ledger, 'protected-evidence', scenario=scenario)
    destination.mkdir(parents=True)
    write_json(ledger / 'external-payload.json', {'path': str(destination), 'classification': 'protected-evidence',
               'retention': 'External payload is report-only; never deleted by housekeeping', 'run_id': run['id']})
    return run, ledger


def bootstrap(name, archive=None, root=ROOT):
    """No automatic Open RV substitute and no source-build/toolchain installation."""
    lock = LOCK[name]
    if name in locate_tools(root)['records']:
        return {'status': 'already-installed', 'tool': name}
    if archive is None and name == 'openrv':
        candidate = Path.home() / 'Downloads' / lock['archive_name']
        if not candidate.is_file():
            raise ValueError('Pinned Open RV archive required: ' + lock['download_page'])
        archive = candidate
    download_run = None
    if archive is None:
        # The FFmpeg package is public; the authenticated RV artifact is supplied separately.
        base = choose_root(1024 ** 3, root)
        folder = base / (lock['identity'] + '-download')
        download_run, download_ledger = register_tool_payload(root, folder, 'tool-download')
        archive = folder / lock['archive_name']
        partial = archive.with_suffix('.zip.partial')
        with urllib.request.urlopen(lock['url'], timeout=60) as response, partial.open('wb') as out:
            shutil.copyfileobj(response, out, 1024 * 1024)
        partial.rename(archive)
    archive = Path(archive).resolve(strict=True)
    archive_identity = identity(archive)
    if archive_identity['sha256'] != lock['sha256']:
        raise ValueError('Archive SHA-256 does not match the pinned artifact: ' + str(archive))
    with zipfile.ZipFile(archive) as bundle:
        total = sum(row.file_size for row in bundle.infolist())
        base = choose_root(total + 512 * 1024 ** 2, root)
        destination = base / lock['identity']
        run, ledger = register_tool_payload(root, destination, 'portable-' + name)
        for row in bundle.infolist():
            target = (destination / row.filename).resolve()
            if not target.is_relative_to(destination.resolve()) or (row.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError('Unsafe archive member: ' + row.filename)
        bundle.extractall(destination)
    required = ['rv', 'rvpush', 'rvio'] if name == 'openrv' else ['ffmpeg', 'ffprobe']
    executables = {}
    for command in required:
        matches = list(destination.rglob(command + '.exe'))
        if name == 'openrv':
            installed = [p for p in matches if '_install' in p.parts]
            if installed:
                matches = installed
        if len(matches) != 1:
            raise ValueError(f'Expected one complete installed {command}.exe; found {len(matches)}')
        executables[command] = identity(matches[0])
    record = {'schema_version': 1, 'tool': name, 'lock': lock, 'archive_sha256': archive_identity['sha256'],
              'archive': str(archive), 'expanded_bytes': total, 'executables': executables,
              'housekeeping_id': run['id'], 'qualification': 'unverified'}
    write_json(destination / 'installed.json', record)
    if ledger != destination:
        write_json(ledger / 'installed.json', record)
    storage(root, 'complete', run_id=run['id'])
    storage(root, 'close', run_id=run['id'])
    if download_run:
        storage(root, 'complete', run_id=download_run['id'])
        storage(root, 'close', run_id=download_run['id'])
    return record


def doctor(root=ROOT):
    tools = locate_tools(root)
    found = {}
    for name in ('ffmpeg', 'ffprobe', 'rv', 'rvpush', 'rvio'):
        if name not in tools:
            found[name] = {'available': False}
            continue
        arguments = ['-help'] if name == 'rvpush' else ['-version']
        try:
            result = subprocess.run([tools[name], *arguments], capture_output=True, timeout=30)
            output = (result.stdout + result.stderr).decode('utf-8', 'replace')
            expected = ('usage: rvpush' in output.lower()) if name == 'rvpush' else bool(re.search(r'\b\d+\.\d+(?:\.\d+)?\b', output))
            accepted_codes = (0, 1) if name == 'rvpush' else (0,)
            if result.returncode not in accepted_codes or not expected:
                raise RuntimeError(f'{name} version probe failed ({result.returncode}): {output[-1000:]}')
            found[name] = {'available': True, 'path': tools[name], 'exit_code': result.returncode, 'output': output[:1200]}
        except (RuntimeError, subprocess.TimeoutExpired) as error:
            found[name] = {'available': True, 'probe_error': str(error)}
    return {'schema_version': 1, 'tools': found, 'records': tools['records'],
            'overall_status': 'ok' if all(v['available'] and not v.get('probe_error') for v in found.values()) else 'warning',
            'boundary': 'Discovery and command startup only; visual and bridge qualification separate'}
