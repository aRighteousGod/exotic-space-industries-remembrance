"""Combine two independently simulated, time-aligned native component streams."""
from pathlib import Path
import argparse
import json
import os
import shutil
import nexus_revision as revision


def combine(primary,supplement):
    revision.verify(primary);revision.verify(supplement)
    a=json.loads((primary/'components.json').read_text());b=json.loads((supplement/'components.json').read_text())
    for key in ['family','kind','period','frames','seam_evidence_frame']:assert a[key]==b[key]
    if a['kind']=='impact':
        first=json.loads((primary/'session.json').read_text())
        second=json.loads((supplement/'session.json').read_text())
        assert all(first[field]==second[field] for field in ['tier','variant'])
    native_a=json.loads((primary/'particles.json').read_text());native_b=json.loads((supplement/'particles.json').read_text())
    for key in ['fps','fps_base','unit_scale']:assert native_a[key]==native_b[key]
    assert native_a['fps']/native_a['fps_base']==60
    assert 'volumes' in a['components'] and 'meshes' in b['components'] and 'meshes' not in a['components']
    component=b['components']['meshes']
    for name in [component['file'],component['manifest'],'meshes-verification.json']:
        assert not (primary/name).exists()
        shutil.copyfile(supplement/name,primary/name)
        assert revision.sha(primary/name)==revision.sha(supplement/name)
    a['components']['meshes']=component
    extra_roles={name:role for name,role in b.get('roles',{}).items()
                 if name in component['objects']}
    assert not set(extra_roles).intersection(a.get('roles',{}))
    a.setdefault('roles',{}).update(extra_roles)
    a['additional_native_sources']=[{'path':Path(os.path.relpath(supplement,primary)).as_posix(),
        'manifest_sha256':revision.sha(supplement/'components.json'),'components':['meshes']}]
    a['combination']={'timing':'identical native source frames at60fps','position_changes':False,
        'fps':native_a['fps'],'fps_base':native_a['fps_base'],'unit_scale':native_a['unit_scale'],
        'primary_before_sha256':revision.sha(primary/'components.json')}
    (primary/'components.json').write_text(json.dumps(a,indent=2)+'\n')
    print(json.dumps({'combined':str(primary),'native_supplement':str(supplement),'retimed':False}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--primary',type=Path,required=True);parser.add_argument('--supplement',type=Path,required=True)
    args=parser.parse_args();combine(args.primary.resolve(),args.supplement.resolve())
