"""Build the pinned public FLIP source using a private MSYS2 UCRT64 prefix.

Provision packages separately. This helper never changes global PATH, downloads,
or removes a build directory. Keep the original archive and package cache.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import zipfile


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--source-archive', type=Path, help='Original pinned ZIP; defaults to the retained downloads beside source/')
    parser.add_argument('--msys', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--stage', choices=('verify-source', 'configure', 'compile', 'package'), required=True)
    args = parser.parse_args()
    source, msys, output, evidence = (p.resolve() for p in (args.source, args.msys, args.output, args.evidence))
    archive = args.source_archive or source.parent.parent/'downloads/flip-838988ed.zip'
    assert sha(archive) == 'ecd7a40c76ee7cec26608f8a6785db64dd2006a7c4831e02e35d9cdab3fb851b', 'Pinned original source archive changed'
    generated = {'src/engine/versionutils.cpp', 'src/addon/__init__.py',
                 'src/addon/blender_manifest.toml', 'src/addon/utils/installation_utils.py'}
    checked = 0
    with zipfile.ZipFile(archive) as bundle:
        for item in bundle.infolist():
            relative = '/'.join(item.filename.split('/')[1:])
            if item.is_dir() or relative in generated:
                continue
            target = source/relative
            assert target.resolve().is_relative_to(source)
            assert target.is_file() and sha(target) == hashlib.sha256(bundle.read(item)).hexdigest(), ('Source differs from pinned archive', relative)
            checked += 1
    if args.stage == 'verify-source':
        print(json.dumps({'source_archive_sha256': sha(archive), 'checked_files': checked, 'allowed_generated_files': sorted(generated)}))
        return
    prefix = msys/'ucrt64'
    env = os.environ.copy()
    env['PATH'] = os.pathsep.join(map(str, (prefix/'bin', Path(os.environ['SystemRoot'])/'System32', Path(os.environ['SystemRoot']))))
    cmake = prefix/'bin/cmake.exe'
    output.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    command = [str(cmake), '--build', str(output), '--parallel', '6']
    if args.stage == 'configure':
        command = [str(cmake), '-S', str(source), '-B', str(output), '-G', 'MinGW Makefiles',
                   '-DCMAKE_MAKE_PROGRAM='+str(prefix/'bin/mingw32-make.exe'),
                   '-DCMAKE_C_COMPILER='+str(prefix/'bin/gcc.exe'),
                   '-DCMAKE_CXX_COMPILER='+str(prefix/'bin/g++.exe'),
                   '-DCMAKE_PREFIX_PATH='+prefix.as_posix(),
                   '-DALEMBIC_PACKAGE_ROOT='+prefix.as_posix(),
                   '-DBUILD_DEBUG=OFF', '-DWITH_ALEMBIC=ON', '-DWITH_MIXBOX=OFF', '-DDISTRIBUTE_SOURCE=ON']
        packages = []
        for desc in sorted((msys/'var/lib/pacman/local').glob('*/desc')):
            fields = desc.read_text().split('\n\n')
            data = {p.splitlines()[0].strip('%'): p.splitlines()[1:] for p in fields if p.strip()}
            packages.append({'name': data['NAME'][0], 'version': data['VERSION'][0]})
        archives = [{'name': p.name, 'sha256': sha(p), 'bytes': p.stat().st_size}
                    for p in sorted((msys/'var/cache/pacman/pkg').glob('*.pkg.tar.*')) if not p.name.endswith(('.sig', '.part'))]
        (evidence/'toolchain-packages.json').write_text(json.dumps({'installed': packages, 'archives': archives}, indent=2)+'\n')
    if args.stage in ('configure', 'compile'):
        (evidence/(args.stage+'-command.json')).write_text(json.dumps({'command': command, 'path': env['PATH']}, indent=2)+'\n')
        with (evidence/(args.stage+'.log')).open('w') as log:
            result = subprocess.run(command, env=env, stdout=log, stderr=subprocess.STDOUT)
        raise SystemExit(result.returncode)
    addon = output/'bl_flip_fluids/flip_fluids_addon'
    libdir = addon/'ffengine/lib'
    assert len(list(libdir.glob('*ff*engine*.dll'))) == 2, 'Both native engines must exist'
    binaries = list(libdir.glob('*.dll'))
    imports, processed, dependencies = {}, set(), []
    while binaries:
        binary = binaries.pop()
        if binary.name.lower() in processed:
            continue
        processed.add(binary.name.lower())
        details = subprocess.check_output([str(prefix/'bin/objdump.exe'), '-p', str(binary)], env=env, text=True)
        names = re.findall(r'DLL Name:\s+(\S+)', details)
        imports[binary.name] = names
        for name in names:
            candidate = prefix/'bin'/name
            if candidate.is_file():
                destination = libdir/name
                if not destination.exists():
                    shutil.copy2(candidate, destination)
                    dependencies.append({'name': name, 'sha256': sha(candidate)})
                binaries.append(destination)
            else:
                assert name.lower().startswith(('api-ms-', 'ext-ms-')) or (Path(os.environ['SystemRoot'])/'System32'/name).is_file(), ('Unresolved DLL', name)
    for path in libdir.glob('*.dll.a'):
        path.unlink()
    licenses = addon/'third-party-licenses'
    assert not licenses.exists(), 'Use a fresh package revision'
    shutil.copytree(prefix/'share/licenses', licenses)
    for license_file in source.glob('LICENSE*.md'):
        shutil.copy2(license_file, addon/license_file.name)
    archive = Path(shutil.make_archive(str(output/'flip-fluids-1.8.9-GitHub-windows-x64'), 'zip', root_dir=addon.parent, base_dir=addon.name))
    report = {'source_commit': '838988ed13ad46114fec2168d7a94723bdfc4d9a',
              'options': {'alembic': True, 'mixbox': False, 'source': True},
              'dll_imports': imports, 'bundled_dependencies': dependencies,
              'zip': str(archive), 'sha256': sha(archive), 'bytes': archive.stat().st_size}
    (evidence/'package.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
