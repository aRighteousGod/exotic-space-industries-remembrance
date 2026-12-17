"""Faceted concept derivative of verified NeXus samples, through the Factorio preset.

Rigid bodies and straight tracers are authored meshes. Native IDs, radii and axial
phase select sparse angular particles; their revised motion is a presentation
recipe, not a newly qualified NeXus simulation. No connected curves or dark shells.
"""
from pathlib import Path
import hashlib
import json
import math
import os
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render as shared
import bpy

CATALOGUE = shared.CATALOGUE
AUDIT = []


def clip_face(polygon, seam, left):
    result = []
    for a, b in zip(polygon[-1:] + polygon[:-1], polygon):
        inside_a = a[0] <= seam if left else a[0] >= seam
        inside_b = b[0] <= seam if left else b[0] >= seam
        if inside_a != inside_b:
            t = (seam-a[0])/(b[0]-a[0])
            result.append((seam, a[1] + t*(b[1]-a[1])))
        if inside_b:
            result.append(b)
    return result


def polygon_object(name, polygons, materials, center, angle, height, role='base'):
    vertices, faces = [], []
    c, s = math.cos(angle), math.sin(angle)
    for polygon in polygons:
        start = len(vertices)
        for x, y in polygon:
            vertices.append((center[0]+x*c-y*s, center[1]+x*s+y*c,
                             center[2]+height(x, y)))
        faces.append(tuple(range(start, len(vertices))))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    for material in materials:
        mesh.materials.append(material)
    for index, face in enumerate(mesh.polygons):
        face.material_index = min(index, len(materials)-1)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj['bullet_role'] = role
    return obj


def silhouette(shape, length, width):
    x, y = width/2, length/2
    if shape == 'chisel':
        return [(-x, -y), (x, -y), (x, y*.62), (x*.35, y), (-x*.55, y), (-x, y*.72)]
    if shape == 'prism':
        return [(-x, -y), (x*.65, -y), (x, y*.42), (0, y), (-x, y*.55)]
    if shape == 'asymmetric-shard':
        return [(-x*.75, -y), (x*.50, -y), (x, y*.22), (-x*.18, y), (-x, y*.44)]
    if shape == 'diamond':
        return [(0, -y), (x, 0), (0, y), (-x, 0)]
    if shape == 'split-prism':
        return [(-x, -y), (x, -y), (x, y*.65), (x*.2, y), (0, y*.8), (-x*.55, y), (-x, y*.7)]
    if shape == 'hex-prism':
        return [(-x*.55, -y), (x*.55, -y), (x, -y*.65), (x, y*.65),
                (x*.55, y), (-x*.55, y), (-x, y*.65), (-x, -y*.65)]
    if shape == 'flake':
        return [(-x, -y*.3), (x*.4, -y), (x, y*.2), (x*.1, y), (-x*.7, y*.6)]
    return [(-x, -y), (x, -y), (x, y), (-x, y)]


def faceted_piece(name, family, length, width, shape, opacity=1, center=(0, 0, 0),
                  angle=0, hot=1, highlight=True, body=False):
    polygon = silhouette(shape, length, width)
    seam = -width*.10  # Forty percent dark face, sixty percent bright face.
    rise = width*.23
    def height(x, y):
        span = width*.4 if x <= seam else width*.6
        return .004 + rise*max(0, 1-abs(x-seam)/span)
    dark = shared.material(name+'_side', family['dark_face'], emission=.05, alpha=opacity)
    bright = shared.material(name+'_face', family['bright_face'], emission=.18, alpha=opacity)
    obj = polygon_object(name, [clip_face(polygon, seam, True), clip_face(polygon, seam, False)],
                         [dark, bright], center, angle, height)
    batch = [obj]
    if body:
        AUDIT.append({'name': name, 'vertices': [list(v.co) for v in obj.data.vertices],
                      'opaque_body': opacity == 1, 'dark_face_fraction': .4})
    if highlight:
        # A small interior facet; it never surrounds or enlarges the body.
        patch = [(width*.03, -length*.34), (width*.22, -length*.34),
                 (width*.22, length*.21), (width*.03, length*.34)]
        glow = shared.material(name+'_charge', family['color'], emission=1.45*hot, alpha=opacity*.7)
        batch.append(polygon_object(name+'_charge', [patch], [glow], center, angle,
                                    lambda x, y: height(x, y)+.001, role='glow'))
    return batch


def straight_tracer(name, family, index, opacity, behind_body=False):
    length = family.get('tracer_length', .48) if behind_body else .96
    width = family.get('tracer_width', .045) if behind_body else .055
    # Follow the smaller body's rear without shortening or thinning its tracer.
    rear = -family['body_length']*CATALOGUE.get('body_scale',1)/2-.035 if behind_body else .20
    batch = []
    # Equal-width adjoining sections fade by alpha; none narrows into a filament.
    for part in range(4):
        alpha = opacity*(.85-.15*part)
        center = (0, rear-length*(part+.5)/4, -.015)
        batch.extend(faceted_piece(f'{name}_{part}', family, length/4, width,
                                    'bar', alpha, center, highlight=True))
    return batch


def angular_particles(name, family, rows, index, kind, opacity):
    batch = []
    residue = kind == 'residue'
    if family['effect'] == 'straight-tracer':
        # Uranium retains its existing short-lived helper identity and cadence,
        # now drawing a small axial tracer afterimage instead of a particle cloud.
        return faceted_piece(name+'_afterimage', family, .14, .028, 'bar',
                             opacity*.65, highlight=True)
    for row in rows:
        slot = row['slot']
        u = max(0, min(1, -row['co'][1]/family['length']))
        if family['effect'] == 'crystal-splinters':
            if slot not in (1, 5, 9, 13):
                continue
            t = (index+1)/13 if residue else u
            if not residue and not .12 < t < .9:
                continue
            sign = -1 if slot in (1, 9) else 1
            x = sign*(.065+.13*t)
            y = (.12 if slot in (1, 5) else -.12)*(1+t) if residue else -.15-.43*t
            alpha = opacity*(.65+.2*(1-t))
            angle = sign*(.35+slot*.05)
            width = max(.027, min(.039, row['radius']*1.7))
            batch.extend(faceted_piece(f'{name}_{slot}', family, .085, width, 'prism',
                                        alpha, (x, y, .01), angle, highlight=True))
        elif family['effect'] == 'phase-diamonds':
            if slot not in (2, 7, 12):
                continue
            # Fixed offsets flash in place. No orbit, curve, drift or size gradient.
            phase = ((index/12 if residue else u)+slot*.13) % 1
            if phase > .64:
                continue
            alpha = opacity*(.35+.55*(1-abs(phase/.32-1)))
            offsets = {2: (-.14, -.10), 7: (.16, -.27), 12: (-.10, -.44)}
            x, y = offsets[slot]
            if residue:
                y += .25
            batch.extend(faceted_piece(f'{name}_{slot}', family, .075, .055, 'diamond',
                                        alpha, (x, y, .015), highlight=True))
        else:
            if slot not in (2, 7, 12):
                continue
            t = (index+1)/13 if residue else u
            if not residue and not .1 < t < .88:
                continue
            sign = -1 if slot != 7 else 1
            y = (slot-7)*.025*(1+t) if residue else -.17-.42*t
            alpha = opacity*(.8-.25*t)
            effect = family['effect']
            if effect == 'paired-chips':
                # Two equal rectangular pieces, no leading bead or length gradient.
                if slot != 7:
                    continue
                for side in (-1, 1):
                    batch.extend(faceted_piece(f'{name}_{slot}_{side}', family, .085, .035, 'bar', alpha,
                                                (side*(.075+.075*t), y, .01), side*.18, highlight=True))
            elif effect == 'corrosive-flecks':
                batch.extend(faceted_piece(f'{name}_{slot}', family, .075, .045, 'flake', alpha,
                                            (sign*(.07+.18*t), y, .01), slot*.53, highlight=True))
            elif effect == 'hot-cinders':
                flash = .6+.4*((slot+index)%3 == 0)
                batch.extend(faceted_piece(f'{name}_{slot}', family, .11, .024, 'bar', alpha*flash,
                                            (sign*(.045+.06*t), y, .01), sign*.12, hot=1.25, highlight=True))
            elif effect == 'mint-plates':
                batch.extend(faceted_piece(f'{name}_{slot}', family, .055, .055, 'hex-prism', alpha*.85,
                                            (sign*(.08+.20*t), y, .01), sign*.45, highlight=True))
            elif effect == 'electrical-forks':
                if slot == 7 or (index+slot)%3 == 0:
                    continue
                x = sign*(.08+.055*t)
                branches = [((x, y), (x+sign*.06, y-.05)),
                            ((x+sign*.06, y-.05), (x+sign*.02, y-.12)),
                            ((x+sign*.06, y-.05), (x+sign*.11, y-.08))]
                for branch, (a, b) in enumerate(branches):
                    dx, dy = b[0]-a[0], b[1]-a[1]
                    batch.extend(faceted_piece(f'{name}_{slot}_{branch}', family, math.hypot(dx, dy),
                                                .022, 'bar', alpha, ((a[0]+b[0])/2, (a[1]+b[1])/2, .015),
                                                -math.atan2(dx, dy), hot=1.25, highlight=True))
            elif effect == 'ionization-flashes':
                if slot == 7 or (index+slot)%4 > 1:
                    continue
                batch.extend(faceted_piece(f'{name}_{slot}', family, .10, .022, 'bar', alpha*.8,
                                            (sign*.065, y, .015), highlight=True))
            else:
                raise ValueError('Unknown particle effect: '+effect)
    return batch


def source_samples(path, family):
    original = json.loads((shared.HERE/'catalogue.json').read_text())
    source_keys = [row['key'] for row in original['families']]
    if source_keys[family['source_lane']] != family['key']:
        raise ValueError('Source lane must identify the same ammunition family')
    manifest = json.loads(path.with_suffix('.json').read_text())
    verification = json.loads(path.with_name('independent-verification.json').read_text())
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    if not verification['passed'] or verification.get('neXus_loaded') is not False:
        raise ValueError('Independent source verification is required')
    if verification['input_sha256'] != sha(path) or verification['manifest_sha256'] != sha(path.with_suffix('.json')):
        raise ValueError('Independent source identity mismatch')
    imported = shared.original_import(path)
    by_name = {obj.name: obj for obj in imported}
    samples = []
    lane = family['source_lane']
    for pose in manifest['poses']:
        obj = by_name[pose['objects'][0]['name']]
        rows = []
        for point, native_id in zip(obj.data.points, obj.data.attributes['nx_id'].data):
            if native_id.value % 11 == lane:
                co = list(point.co)
                co[0] -= lane*4
                rows.append({'co': co, 'radius': point.radius, 'slot': (native_id.value//11) % 16})
        if len(rows) != 16:
            raise ValueError('Expected sixteen verified native samples per lane')
        samples.append(rows)
    for obj in imported:
        bpy.data.objects.remove(obj, do_unlink=True)
    return samples, manifest


def import_effect(path):
    args = shared.preset.parse_args()
    if CATALOGUE.get('presentation') != 'faceted':
        raise ValueError('Use the faceted concept catalogue')
    family = next(f for f in CATALOGUE['families'] if f['key'] == args.asset_name)
    samples, manifest = source_samples(path, family)
    created, mapping = [], []
    phases = [('flight', i) for i in range(family.get('flight_frames', 8))] + [('tracer', i) for i in range(6)]
    separate_body = CATALOGUE.get('separate_body', False)
    if separate_body:
        phases = [('body', i) for i in range(8)] + phases
    if family['residue']:
        phases += [('residue', i) for i in range(12)]
    selected = os.environ.get('ESIR_BULLET_KINDS')
    if selected:
        phases = [(kind,index) for kind,index in phases if kind in selected.split(',')]
    for frame, (kind, index) in enumerate(phases, 1):
        opacity = (1-index/6)**.8 if kind == 'tracer' else (.85*(1-index/12)**1.2 if kind == 'residue' else 1)
        rows = samples[index % len(samples)]
        name = f'{frame}_{kind}'
        if family.get('effect_revision') == 'vivid-r1' and kind != 'body':
            import vivid_effects
            batch = vivid_effects.present(sys.modules[__name__], name, family, rows, index, kind, opacity)
        elif kind == 'tracer':
            # Instant-hit fallback is a straight axial flash, with no stretched head.
            batch = straight_tracer(name, family, index, opacity)
        elif kind == 'body' or (kind == 'flight' and not separate_body):
            pulse = .8+.35*(1-abs(index/4-1)) if family['key'] == 'morphium' else 1
            body_scale = CATALOGUE.get('body_scale', 1)
            batch = faceted_piece(name+'_body', family, family['body_length']*body_scale, family['body_width']*body_scale,
                                  family['shape'], hot=pulse, body=True)
            if kind == 'flight' and family['effect'] == 'straight-tracer':
                batch += straight_tracer(name+'_wake', family, index, 1, behind_body=True)
            elif kind == 'flight':
                batch += angular_particles(name+'_particles', family, rows, index, kind, opacity)
        elif kind == 'flight' and family['effect'] == 'straight-tracer':
            batch = straight_tracer(name+'_wake', family, index, 1, behind_body=True)
        else:
            batch = angular_particles(name+'_particles', family, rows, index, kind, opacity)
        for obj in batch:
            # Production keeps each family's existing single residue draw layer.
            # Both material faces and charge facets render together in that pass.
            role = family.get('residue_role', obj['bullet_role']) if kind == 'residue' else obj['bullet_role']
            shared.pose_visibility(obj, frame*2-(1 if role == 'base' else 0))
        created.extend(batch)
        for role, offset in [('base', 1), ('glow', 0)]:
            mapping.append({'frame': frame*2-offset, 'kind': kind, 'role': role, 'index': index,
                            'source_frame': manifest['source_frames'][index % len(samples)]})
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    shared.PREPARATION.update(family=family['key'], source_sha256=sha(path),
        catalogue_sha256=sha(shared.CATALOGUE_PATH), mapping=mapping, source_population=16,
        required_channels=['position', 'radius', 'nx_id'], native_color_alpha_consumed=False,
        source_fps=60, quality=args.quality, presentation_revision=CATALOGUE['presentation_revision'],
        sprite_scale=CATALOGUE['sprite_scale'], body_scale=CATALOGUE.get('body_scale',1),
        render_resolution=CATALOGUE.get('render_resolution',128),
        separate_body=separate_body,
        rigid_body_audit=AUDIT, outline_geometry=False,
        simulation_requalified=False, particle_motion='authored derivative of verified native phase and IDs')
    if family.get('effect_revision') == 'vivid-r1':
        shared.PREPARATION['effect_generator_sha256'] = sha(Path(__file__).with_name('vivid_effects.py'))
        shared.PREPARATION['flight_frames'] = family['flight_frames']
        shared.PREPARATION['rendered_kinds'] = sorted({kind for kind,index in phases})
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out/'presentation.json').write_text(json.dumps(shared.PREPARATION, indent=2)+'\n')
    return created


shared.preset.import_model = import_effect
if __name__ == '__main__':
    shared.preset.main()
