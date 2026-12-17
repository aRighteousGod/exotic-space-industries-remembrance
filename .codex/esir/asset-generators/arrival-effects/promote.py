"""Copy only the verified three-variant media and generated Lua into ESIR."""
from __future__ import annotations
import argparse
from contextlib import ExitStack
import hashlib
import json
import os
from pathlib import Path
import shutil
import uuid
from pack import current_media_paths, stripe_pack

REPO=Path(__file__).resolve().parents[4]
VARIANTS=['witness-engine','palimpsest','black-suture']


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_files(packed,previous,plan):
    """Replace only a previously receipted local set; restore pre-call bytes on failure."""
    prior=json.loads((previous/'promotion.json').read_text())
    if not prior['passed']:
        raise ValueError('The previous promotion has no verified shipping inventory')
    owned={REPO/row['destination']:row['sha256'] for row in prior['files']}
    graphics=REPO/'exotic-space-industries-remembrance-graphics-8'
    previous_graphics=REPO/'exotic-space-industries-remembrance-graphics-6'
    art=graphics/'graphics/arrival-effects'
    old_atlas_dirs={previous_graphics/'graphics/arrival-effects'/v for v in VARIANTS}
    old_cues={previous_graphics/'sounds/arrival-effects'/(v+'.ogg') for v in VARIANTS}
    current={target:source for source,target in plan}
    retire=sorted(set(owned)-set(current))
    pending={}
    for target in retire:
        # Migrate only a receipted Graphics 6 file with a corresponding Graphics 8 destination.
        old_atlas=target.parent in old_atlas_dirs and target.suffix=='.png'
        moved=(old_atlas or target in old_cues) and graphics/target.relative_to(previous_graphics) in current
        allowed=[art/v for v in VARIANTS]+[REPO/'exotic-space-industries-remembrance-graphics-7/graphics/arrival-effects/black-suture']
        if not moved and (target.parent not in allowed or target.suffix!='.png'):
            raise ValueError('Unexpected superseded path '+str(target))
        if target.exists():pending[target]=None
    for target,source in current.items():
        if not target.exists() or sha(target)!=sha(source):
            pending[target]=source
    for target in pending:
        if target.resolve()!=target or not target.is_relative_to(REPO):
            raise ValueError('Unexpected linked destination '+str(target))
        if target.exists() and sha(target)!=owned.get(target):
            raise ValueError('Local file changed since the previous promotion: '+str(target))
    with ExitStack() as cleanup:
        token=uuid.uuid4().hex
        stage=packed/('promotion-'+token)
        stage.mkdir()
        cleanup.callback(shutil.rmtree,stage)
        changed=[]
        originals={}
        prepared={}
        for i,(target,source) in enumerate(pending.items()):
            if target.exists():
                originals[target]=stage/f'{i}-before'
                try:os.link(target,originals[target])
                except OSError:shutil.copy2(target,originals[target])
                if sha(originals[target])!=owned[target]:
                    raise ValueError('Destination changed during staging: '+str(target))
            if source is not None:
                # A file moved out of a private Windows temp directory carries
                # that directory's ACL. Stage beside the destination instead.
                target.parent.mkdir(parents=True,exist_ok=True)
                prepared[target]=target.with_name('.'+target.name+'.'+token+'.part')
                cleanup.callback(prepared[target].unlink,missing_ok=True)
                shutil.copy2(source,prepared[target])
                if sha(prepared[target])!=sha(source):
                    raise ValueError('Incomplete staging copy: '+str(source))
        try:
            # Install new files before deleting any superseded stripes.
            for target in list(prepared)+[p for p in retire if p in pending]:
                if target.exists()!=(target in originals) or (target in originals and sha(target)!=owned[target]):
                    raise ValueError('Destination changed while installing: '+str(target))
                if target in prepared:
                    target.parent.mkdir(parents=True,exist_ok=True)
                    os.replace(prepared[target],target)
                else:
                    target.unlink()
                changed.append(target)
            for target,source in current.items():
                if sha(target)!=sha(source):raise ValueError('Promotion hash mismatch: '+str(target))
        except BaseException:
            for target in reversed(changed):
                if target in originals:os.replace(originals[target],target)
                else:target.unlink()
            raise
    return [p.relative_to(REPO).as_posix() for p in retire]


def promote(packed,audio,previous=None):
    manifest=json.loads((packed/'manifest.json').read_text())
    verified=json.loads((packed/'roundtrip-verification.json').read_text())
    if not manifest['complete_variant_set'] or [v['name'] for v in manifest['variants']]!=VARIANTS:
        raise ValueError('Only a complete three-variant pack can be promoted')
    if not verified['passed'] or verified['costs']!={k:manifest[k] for k in ('png_bytes','decoded_bytes')}:
        raise ValueError('Atlas round-trip verification is required')
    graphics=REPO/'exotic-space-industries-remembrance-graphics-8'
    main=REPO/'exotic-space-industries-remembrance'
    plan=[]
    for variant in manifest['variants']:
        for layer in variant['layers']:
            for stripe in layer['stripes']:
                source=packed/stripe['file']
                if sha(source)!=stripe['sha256']:raise ValueError('Verified atlas changed: '+str(source))
                pack=REPO/f"exotic-space-industries-remembrance-graphics-{stripe_pack(stripe['file'])}"
                plan.append((source,pack/'graphics/arrival-effects'/stripe['file']))
        source=audio/(variant['name']+'.ogg')
        if not source.is_file():raise ValueError('Missing selected audio: '+str(source))
        plan.append((source,graphics/'sounds/arrival-effects'/source.name))
    prototypes=packed/'arrival-effects-prototypes.lua'
    original=prototypes.read_text(encoding='utf-8')
    current=current_media_paths(original)
    if current!=original:
        prototypes=packed/'arrival-effects-prototypes-graphics-8.lua'
        prototypes.write_text(current,encoding='utf-8')
    plan.extend(((packed/'arrival-effects-manifest.lua',main/'lib/arrival-effects-manifest.lua'),
                 (prototypes,main/'prototypes/arrival-effects.lua')))
    # Validate the entire destination set before writing any files. Existing,
    # different bytes need review instead of being silently replaced.
    for source,target in plan:
        if not target.resolve().is_relative_to(REPO):raise ValueError('Destination escaped the repository')
        if previous is None and target.exists() and sha(target)!=sha(source):raise ValueError('Destination already differs: '+str(target))
    retired=replace_files(packed,previous,plan) if previous else []
    rows=[]
    for source,target in plan:
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():shutil.copy2(source,target)
        digest=sha(source)
        if sha(target)!=digest:raise ValueError('Promotion hash mismatch')
        rows.append({'source':str(source.resolve()),'destination':target.relative_to(REPO).as_posix(),
                     'bytes':target.stat().st_size,'sha256':digest})
    receipt={'files':rows,'retired':retired,'png_bytes':manifest['png_bytes'],'decoded_bytes':manifest['decoded_bytes'],
             'ogg_bytes':sum(r['bytes'] for r in rows if r['destination'].endswith('.ogg')),
             'audio_selection':str(audio.resolve()),'fps':60,'frames':manifest['master_frames'],
             'variant_frames':{v['name']:v.get('frames',manifest.get('default_frames',288)) for v in manifest['variants']},'passed':True}
    (packed/'promotion.json').write_text(json.dumps(receipt,indent=2))
    print(json.dumps({k:v for k,v in receipt.items() if k!='files'},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--packed',type=Path,required=True);parser.add_argument('--audio',type=Path,required=True)
    parser.add_argument('--replace-from',type=Path,help='Previous verified promotion supplying the existing local file hashes.')
    args=parser.parse_args();promote(args.packed,args.audio,args.replace_from)
