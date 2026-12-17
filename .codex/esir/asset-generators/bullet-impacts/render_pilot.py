"""Render native impact poses with solid facets and separate, restrained glow.

The existing faceted bullet helper supplies material geometry and the canonical
Factorio preset adapter. This module replaces only the draft import hook.
"""
from pathlib import Path
import hashlib
import json
import math
import os
import sys
import bpy

HERE = Path(__file__).resolve().parent
CATALOGUE_PATH = Path(os.environ.get('ESIR_IMPACT_CATALOGUE', HERE/'catalogue.json'))
os.environ['ESIR_BULLET_CATALOGUE'] = str(CATALOGUE_PATH)
sys.path.insert(0, str(HERE.parent/'bullet-visuals'))
import render_faceted as facets
shared = facets.shared
CATALOGUE = json.loads(CATALOGUE_PATH.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_samples(path, family):
    manifest = json.loads(path.with_suffix('.json').read_text())
    verified = json.loads(path.with_name('independent-verification.json').read_text())
    if not verified['passed'] or verified.get('neXus_loaded') is not False:
        raise ValueError('Independent native-witness verification required')
    if verified['input_sha256'] != sha(path) or verified['manifest_sha256'] != sha(path.with_suffix('.json')):
        raise ValueError('Independent source identity mismatch')
    imported = shared.original_import(path)
    objects = {o.name: o for o in imported}
    samples = []
    for pose in manifest['poses']:
        obj = objects[pose['objects'][0]['name']]
        variants = []
        for variant in range(2):
            lane = family['native_family']*2+variant
            rows = []
            for point, native_id in zip(obj.data.points, obj.data.attributes['nx_id'].data):
                if native_id.value % 22 == lane:
                    co = list(point.co)
                    co[0] -= lane*4
                    rows.append({'co': co, 'radius': point.radius, 'slot': (native_id.value//22) % 8})
            if len(rows) != 8 or len({r['slot'] for r in rows}) != 8:
                raise ValueError('Expected eight unique native slots per lane')
            variants.append(sorted(rows, key=lambda r: r['slot']))
        samples.append(variants)
    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    return samples, manifest


def contact(name, family, t, variant):
    batch = []
    # A contact flash has straight, unequal wedges; no circular shockwave.
    if t < .17:
        opacity = (1-t/.17)**.65
        for arm in range(3):
            angle = arm*math.tau/3 + variant*.5
            batch += facets.faceted_piece(f'{name}_flash{arm}', family, .19*(1-t), .055,
                'prism', opacity, (0, 0, .035), angle, hot=1.5)
    return batch


def present(name, family, rows, tier, t, variant):
    if t >= 1:
        return []
    if family.get('effect_revision') == 'vivid-r1':
        import vivid_effects
        return vivid_effects.electricity(facets, name, t, impact=True,
            variant=variant, lean=tier['name']=='lean')
    batch = contact(name, family, t, variant)
    key = family['key']
    if key == 'neutron' and t < .22:
        puncture = dict(family, dark_face=[.006, .012, .024], bright_face=[.018, .035, .055])
        batch += facets.faceted_piece(name+'_puncture', puncture, .13, .10, 'diamond',
            1-t/.22, (0, 0, .045), highlight=False)
    for row in rows:
        slot = row['slot']
        if slot not in tier['slots']:
            continue
        x, y, z = row['co']
        radius = row['radius']
        angle = math.atan2(y, x)-math.pi/2+slot*.17
        opacity = min(1, max(0, (1-t)/.30))
        length, width, shape = radius*3.2, radius*1.8, 'chisel'
        if key == 'firearm':
            # Opaque steel faces remain readable while the hot interior fades.
            width *= .85
            length *= 1.10
        elif key == 'corrosive':
            length, width, shape = radius*3.2, radius*2.4*(1+.30*t), 'flake'
            z *= max(.15, 1-t*1.4)
            opacity = min(1, max(0, (1-t)/.36))
        elif key == 'morphium':
            length, width, shape = radius*3.8, radius*2.5, 'diamond'
            opacity = min(1, max(0, (1-t)/.15))
            angle = slot*.43+variant*.55
        elif key == 'piercing':
            length, width, shape = radius*5.0, radius*.85, 'asymmetric-shard'
        elif key == 'uranium':
            length, width, shape = radius*2.8, radius*2.2, 'hex-prism'
        elif key == 'compound':
            length, width, shape = radius*3.8, radius*1.6, 'prism'
            angle += .28 if slot % 2 else -.28
        elif key == 'cryo':
            length, width, shape = radius*3.2, radius*2.7, 'asymmetric-shard'
            angle += slot*.21
        elif key == 'oxyfluoride':
            length, width, shape = radius*4.1, radius*1.1, 'chisel'
            opacity *= .70+.30*((slot+round(t*12)) % 3 != 0)
        elif key == 'hexafluoride':
            length, width, shape = radius*2.4, radius*2.4, 'hex-prism'
        elif key == 'arc':
            if slot % 2 or (slot+round(t*12)) % 4 == 0:
                continue
            for branch, turn in enumerate((-.38, .38)):
                batch += facets.faceted_piece(f'{name}_{slot}_fork{branch}', family, .13, .024,
                    'bar', opacity, (x, y, z+branch*.003), angle+turn, hot=1.35)
            continue
        elif key == 'neutron':
            length, width, shape = radius*6.0, .022, 'prism'
            opacity *= min(1, max(0, (1-t)/.55))
        batch += facets.faceted_piece(f'{name}_{slot}', family, length, width, shape,
            opacity, (x, y, z), angle, hot=.65+.35*(1-t))
        if key == 'firearm' and slot % 3 == 0 and t < .55:
            batch += facets.faceted_piece(f'{name}_spark{slot}', family, .065, .013, 'bar',
                1-t/.55, (x*.85, y*.85, z+.012), angle, hot=1.2)
        if key == 'corrosive' and tier['name'] == 'standard' and .45 < t < .90 and slot % 3 == 0:
            # Three brief local fragments evaporate; no lingering status cloud.
            batch += facets.faceted_piece(f'{name}_vapour{slot}', family, .045, .028, 'flake',
                .28*math.sin((t-.45)/.45*math.pi), (x*.7, y*.7, .04+(t-.45)*.16), angle,
                highlight=False)
        if key == 'hexafluoride' and tier['name'] == 'standard' and .40 < t < .85 and slot in (0, 4):
            batch += facets.faceted_piece(f'{name}_wisp{slot}', family, .07, .032, 'asymmetric-shard',
                .25*math.sin((t-.40)/.45*math.pi), (x*.5, y*.5, .04+(t-.4)*.10), angle,
                highlight=False)
    return batch


def import_effect(path):
    args = shared.preset.parse_args()
    family = next(f for f in CATALOGUE['families'] if f['key'] == args.asset_name)
    samples, manifest = source_samples(path, family)
    created, mapping, pose_audit = [], [], []
    raw_frame = 0
    for tier in CATALOGUE['tiers']:
        for variant, vrecord in enumerate(CATALOGUE['variants']):
            for index in range(tier['frames']):
                t = index/(tier['frames']-1)
                source_index = round(t*(len(samples)-1))
                rows = samples[source_index][variant]
                name = f'{tier["name"]}_{vrecord["name"]}_{index}'
                batch = present(name, family, rows, tier, t, variant)
                for obj in batch:
                    shared.pose_visibility(obj, raw_frame+(1 if obj['bullet_role'] == 'base' else 2))
                created.extend(batch)
                pose_audit.append({'tier': tier['name'], 'variant': vrecord['name'], 'index': index,
                    'source_frame': manifest['source_frames'][source_index], 'native_samples': rows})
                for role in ('base', 'glow'):
                    raw_frame += 1
                    mapping.append({'frame': raw_frame, 'tier': tier['name'], 'variant': vrecord['name'],
                        'role': role, 'index': index, 'source_frame': manifest['source_frames'][source_index]})
    if raw_frame != args.frames:
        raise ValueError('Render frame count differs from catalogue')
    shared.PREPARATION.update(family=family['key'], source_sha256=sha(path),
        catalogue_sha256=sha(CATALOGUE_PATH), mapping=mapping, pose_audit=pose_audit,
        native_color_alpha_consumed=False, native_population_per_variant=8, source_fps=60,
        quality=args.quality, render_resolution=256, sprite_scale=.5, outline_geometry=False,
        presentation_revision=CATALOGUE['revision'], native_motion='GLSL-authored NeXus point positions',
        source_requalified=True, scope='eleven-family production set')
    if family.get('effect_revision') == 'vivid-r1':
        shared.PREPARATION.update(source_requalified=False,
            native_motion='authored corona topology using verified source identity and variant lanes',
            scope='arc corona revision', effect_generator_sha256=sha(HERE.parent/'bullet-visuals/vivid_effects.py'))
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out/'presentation.json').write_text(json.dumps(shared.PREPARATION, indent=2)+'\n')
    return created


shared.preset.import_model = import_effect
if __name__ == '__main__':
    shared.preset.main()
