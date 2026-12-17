"""Check geothermal shipping ownership without moving files or rewriting history.

Native geothermal-presentation QC separately traces resolved prototype filenames,
including generic names and legitimate shared art. This host audit catches stray
feature media and active exporters pointing to Graphics 6 before an engine launch.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[4]
FEATURE=re.compile(r'geothermal|mantle[-_]bloom|encasement|sterilant|purge[-_]turret',re.I)


def audit(root=ROOT):
    errors=[];inventory=[]
    for pack in (root/'exotic-space-industries-remembrance-graphics-6',
                 root/'exotic-space-industries-remembrance-graphics-7'):
        for path in sorted(pack.rglob('*')):
            if not path.is_file() or path.suffix.lower() not in ('.png','.ogg'):continue
            relative=path.relative_to(pack).as_posix()
            if FEATURE.search(relative):
                inventory.append({'path':path.relative_to(root).as_posix(),
                    'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size})
                if pack.name.endswith('-6'):errors.append('Feature media remains in Graphics 6: '+relative)
    sources=[]
    main=root/'exotic-space-industries-remembrance'
    for directory in (main/'prototypes',main/'scripts/control',main/'scripts/data-final-updates'):
        sources.extend(p for p in directory.glob('*.lua') if FEATURE.search(p.name))
    generators=root/'.codex/esir/asset-generators/geothermal'
    sources.extend(p for p in generators.iterdir() if p.suffix in ('.py','.json')
                   and p.name not in ('audit-media-ownership.py','test-media-ownership.py'))
    for path in sources:
        text=path.read_text(encoding='utf-8-sig')
        if 'ei_graphics_6_path' in text or 'exotic-space-industries-remembrance-graphics-6' in text:
            errors.append('Active feature source points to Graphics 6: '+path.relative_to(root).as_posix())
    return {'schema':1,'passed':not errors,'errors':errors,'files':inventory,
            'sources_checked':len(sources),
            'boundary':'Host ownership and exporter audit. Native resolved-reference/shared-consumer assertions remain separate.'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    args=parser.parse_args();result=audit()
    if args.output:
        output=args.output.resolve()
        assert output.is_relative_to(ROOT/'output') and not output.exists()
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'passed':result['passed'],'files':len(result['files']),
                      'sources_checked':result['sources_checked'],'errors':result['errors']}))
    raise SystemExit(0 if result['passed'] else 1)
