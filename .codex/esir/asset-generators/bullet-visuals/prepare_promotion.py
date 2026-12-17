"""Prepare an exact reviewed diff and hash-bound copy inventory; never apply it."""
from pathlib import Path
import argparse
import difflib
import hashlib
import json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
MAIN='exotic-space-industries-remembrance'

def sha(blob):return hashlib.sha256(blob).hexdigest()

def prepare(root):
    packed=root/'packed';destination=root/'promotion';destination.mkdir(exist_ok=True)
    files={}
    for path in (HERE/'integration').rglob('*'):
        if path.is_file():files[MAIN+'/'+path.relative_to(HERE/'integration').as_posix()]=path.read_bytes()
    files[MAIN+'/lib/bullet-visual-assets.lua']=(packed/'bullet-visual-assets.lua').read_bytes()
    def edit(relative,old,new):
        path=MAIN+'/'+relative
        text=files.get(path,(ROOT/path).read_bytes()).decode('utf-8')
        newline='\r\n' if '\r\n' in text else '\n'
        old=old.replace('\r\n','\n').replace('\n',newline)
        new=new.replace('\r\n','\n').replace('\n',newline)
        if text.count(old)!=1:raise ValueError('Expected one edit anchor: '+path)
        files[path]=text.replace(old,new,1).encode('utf-8')
    settings=(ROOT/MAIN/'settings.lua').read_bytes().decode('utf-8')
    newline='\r\n' if '\r\n' in settings else '\n'
    files[MAIN+'/settings.lua']=(settings+newline+'data:extend{require("lib/bullet-visual-config").startup_setting_definition()}'+newline).encode('utf-8')
    hook='require("scripts/data-final-updates/ballistic-divergence")'
    edit('data-final-fixes.lua',hook,hook+'\nrequire("scripts/data-final-updates/bullet-visuals")')
    hook='    add_combat_doctrine_page(element, "ballistic-divergence", ballistic_divergence_config)'
    edit('scripts/control/informatron.lua',hook,hook+'\n    add_wrapped_label(element, {"bullet-visuals.guide",\n        {"string-mod-setting.ei-bullet-visual-fidelity-"..settings.startup["ei-bullet-visual-fidelity"].value}}, 920)')
    changelog=(ROOT/MAIN/'changelog.txt').read_bytes().decode('utf-8')
    heading=changelog[:changelog.index('  Features:')+len('  Features:')]
    newline='\r\n' if '\r\n' in changelog else '\n'
    edit('changelog.txt',heading,heading+newline+'    - Added distinct bullet cores and short wakes for all eleven magazine types, with Off, Lean and Standard presentation options. Standard adds sparse residue; instant hits retain cosmetic tracers when Ballistic Divergence is disabled.')
    blueprint='.codex/esir/blueprints/combat-doctrines.md'
    current=(ROOT/blueprint).read_text(encoding='utf-8')
    current=current.replace('Four startup settings own two independent native-effect systems, both enabled with',
        'Four doctrine settings own two independent native-effect systems, both enabled with',1)
    current=current.replace('  B --> O[Immediate spider observations]','  B --> M[Magazine flight presentation]\n  M --> O[Immediate spider observations]',1)
    current+='''
<a id="magazine-presentation"></a>
## Magazine flight presentation

[bullet-visual-config.lua](../../../exotic-space-industries-remembrance/lib/bullet-visual-config.lua)
owns the independent Off/Lean/Standard startup setting; Standard is the default.
[bullet-visual-assets.lua](../../../exotic-space-industries-remembrance/lib/bullet-visual-assets.lua)
maps the eleven magazine families to separate core/wake and glow atlases.
[bullet-visuals.lua](../../../exotic-space-industries-remembrance/scripts/data-final-updates/bullet-visuals.lua)
runs after ballistic conversion and before spider observations. It decorates owned
projectiles, clones foreign shared projectiles, and appends damage-free beam
explosions to instant deliveries. No runtime event, state or scheduler is added.

Off leaves existing ammo and projectile presentation intact. Lean adds the core
and attached wake. Standard also emits native trivial smoke for uranium and the
eight exotic rounds, at most one emission per eight ticks with a twelve-tick
lifetime, no wind and no native random drift. All helper identities are declared
under every setting combination. The pass preserves damage actions, launch
physics, collision, range, magazine capacity, research and existing muzzle and
impact effects. It introduces no dynamic light or shadow.

Only known Bullet Trails cosmetic entries are removed, only within the eleven
covered magazines and their private projectiles, and only when visuals are enabled.
No dependency or runtime integration is required. Unrelated ammo, shotguns and
robots retain their presentation. Graphics 6 owns the approved atlases.

The dedicated [bullet-visuals fixture](../../../scripts/qc/bullet-visuals/README.md)
uses the current 2.1.24 engine. Its receipts are separate from the historical
2.0.77 combat-doctrines evidence above. Final-data preservation, native firing,
reload, configuration transitions, graphical review and performance are separate
acceptance claims. Staged helper asset paths do not establish shipping pack wiring.
'''
    files[blueprint]=current.encode('utf-8')
    # Preserve the catalog's authored format; insert only this new touchpoint.
    catalog='.codex/esir/dependency-catalog.json';current=(ROOT/catalog).read_bytes().decode('utf-8')
    anchor='"touchpoints":  ['
    point={'id':'bullet-visuals:bullet-trails','category':'prototype-integration','phase':'data-final-fixes',
        'direction':'bridge','mod_names':['bullet-trails'],'guard_mods':['bullet-trails'],
        'source_files':[MAIN+'\\scripts\\data-final-updates\\bullet-visuals.lua'],
        'touchpoints':['mods','data.raw'],'purpose':'Replace known cosmetic beams only for the curated magazines when custom visuals are enabled',
        'pack_role':'primary gameplay and runtime pack','source_pack':MAIN,'target_prototypes':[]}
    if anchor not in current:raise ValueError('Dependency catalogue anchor changed')
    newline='\r\n' if '\r\n' in current else '\n'
    entry=json.dumps(point,ensure_ascii=False,indent=4).replace('\n',newline)
    files[catalog]=current.replace(anchor,anchor+newline+entry+',',1).encode('utf-8')
    diff=[];inventory=[]
    for name,blob in sorted(files.items()):
        path=ROOT/name;before=path.read_bytes() if path.exists() else b''
        staged=destination/'files'/name;staged.parent.mkdir(parents=True,exist_ok=True);staged.write_bytes(blob)
        inventory.append({'path':name,'before_sha256':sha(before) if path.exists() else None,'after_sha256':sha(blob)})
        diff.extend(difflib.unified_diff(before.decode('utf-8').splitlines(keepends=True),blob.decode('utf-8').splitlines(keepends=True),
            fromfile='a/'+name if path.exists() else '/dev/null',tofile='b/'+name))
    manifest=json.loads((packed/'manifest.json').read_text())
    for family in manifest['families']:
        for sheet in family['sheets']:
            source=packed/sheet['filename'];name=MAIN+'-graphics-6/graphics/bullet-visuals/'+source.name
            if sha(source.read_bytes())!=sheet['sha256']:raise ValueError('Asset hash changed')
            target=ROOT/name
            inventory.append({'path':name,'source':str(source),'before_sha256':sha(target.read_bytes()) if target.exists() else None,'after_sha256':sheet['sha256']})
    # Diff content already retains each file's authored line endings. Writing
    # bytes avoids a second CRLF translation on Windows.
    (destination/'review.patch').write_bytes(''.join(diff).encode('utf-8'))
    (destination/'manifest.json').write_text(json.dumps({'status':'prepared-not-applied','quality':manifest.get('quality','final'),
        'files':inventory,'main_version_changed':False},indent=2)+'\n')
    print(json.dumps({'files':len(inventory),'diff':str(destination/'review.patch'),'applied':False}))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',required=True)
    prepare(Path(p.parse_args().root).resolve())
