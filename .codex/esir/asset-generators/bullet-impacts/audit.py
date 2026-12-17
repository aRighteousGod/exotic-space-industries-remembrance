"""Bounded offline acceptance: source identity, quality, layers, motion and files."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
from png_frames import read_frame


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(root):
    manifest = json.loads((root/'packed/manifest.json').read_text())
    catalogue = json.loads((root/'catalogue.json').read_text())
    verification = json.loads((root/'source/independent-verification.json').read_text())
    assert verification['passed'] and verification['neXus_loaded'] is False
    assert len(verification['native_witness_checks']) == 24
    assert verification['input_sha256'] == sha(root/'source/independent.blend')
    assert verification['manifest_sha256'] == sha(root/'source/independent.json')
    assert manifest['catalogue_sha256'] == sha(root/'catalogue.json') == sha(HERE/'catalogue.json')
    assert all(c['count'] == 176 for c in verification['native_witness_checks'])
    reused = json.loads((root/'reused-pilot.json').read_text(encoding='utf-8-sig'))
    approved = json.loads((root/'reused-pilot-source/packed-manifest.json').read_text())
    old_verification = json.loads((root/'reused-pilot-source/independent-verification.json').read_text())
    assert old_verification['passed'] and old_verification['neXus_loaded'] is False
    assert reused['approved'] and old_verification['input_sha256'] == reused['source_sha256'] == sha(root/'reused-pilot-source/independent.blend')
    assert old_verification['manifest_sha256'] == sha(root/'reused-pilot-source/independent.json')
    assert len(old_verification['native_witness_checks']) == 24
    assert all(c['passed'] and c['count'] == 48 for c in old_verification['native_witness_checks'])
    result = {'passed': True, 'scope': 'offline eleven-family assets', 'native_factorio_validation': False,
        'shipping_promotion': False, 'pilot_review': 'approved; reused unchanged', 'families': []}
    total = 0
    for family in manifest['families']:
        key = family['key']
        folder = root/'renders'/key
        rendered = json.loads((folder/'factorio-preset-render-manifest.json').read_text())
        presentation = json.loads((folder/'presentation.json').read_text())
        receipt = json.loads((root/(key+'-render-receipt.json')).read_text())
        assert receipt['exit_code'] == 0
        is_reused = key in reused['families']
        generator = root/'reused-pilot-source/reproduction/03-render_pilot.py' if is_reused else HERE/'render_pilot.py'
        assert receipt['generator_sha256'] == sha(generator)
        assert presentation['source_sha256'] == (reused['source_sha256'] if is_reused else verification['input_sha256'])
        assert presentation['outline_geometry'] is False
        assert rendered['frames'] == 144 and rendered['preflight']['passed']
        scene = rendered['scene']
        quality = scene['render_quality']
        assert quality['profile'] == 'ultra' and quality['settings']['samples'] == 4096
        assert quality['output_dimensions'] == [256, 256] and quality['internal_dimensions'] == [512, 512]
        assert quality['actual_cycles']['samples'] == 4096 and quality['settings']['supersampling'] == 2
        assert scene['cycles_device']['scene_device'] == 'GPU' and scene['cycles_device']['include_cpu'] is False
        assert scene['render_resources']['cpu']['threads'] <= 14
        assert len(list((folder/'Object').glob('*.png'))) == 144
        footprint = {}
        for sheet in family['sheets']:
            path = root/'packed'/sheet['filename']
            assert sha(path) == sheet['sha256'] and sheet['lossless_verified']
            if is_reused:
                old = next(f for f in approved['families'] if f['key'] == key)
                old_sheet = next(s for s in old['sheets'] if s['filename'] == sheet['filename'])
                assert sheet == old_sheet, 'Approved pilot pixels or packing changed'
            pixels, depth, _ = read_frame(path)
            assert depth == 16 and sheet['depth'] == 16
            w, h, count = sheet['width'], sheet['height'], sheet['frames']
            assert pixels.shape == (h*(count//6), w*6, 8)
            assert count == (12 if sheet['tier'] == 'lean' else 24)
            signature = sheet['tier']+'-'+sheet['variant']
            stats = footprint.setdefault(signature, {'max_visible_width_px': 0, 'max_visible_height_px': 0, 'peak_base_alpha': 0})
            for index in range(count):
                tile = pixels[index//6*h:(index//6+1)*h, index%6*w:(index%6+1)*w]
                values = tile.copy().view('>u2').reshape(h, w, 4)
                yy, xx = np.nonzero(values[:, :, 3] >= round(.2*65535))
                if len(xx):
                    stats['max_visible_width_px'] = max(stats['max_visible_width_px'], float((xx.max()-xx.min()+1)*.5))
                    stats['max_visible_height_px'] = max(stats['max_visible_height_px'], float((yy.max()-yy.min()+1)*.5))
                if sheet['role'] == 'base':
                    stats['peak_base_alpha'] = max(stats['peak_base_alpha'], float(values[:, :, 3].max()/65535))
                if index == count-1:
                    assert not np.any(values[:, :, 3])
            total += 1
        assert len(family['sheets']) == 8
        for tier in ('lean', 'standard'):
            a = next(s for s in family['sheets'] if (s['tier'], s['variant'], s['role']) == (tier, 'a', 'base'))
            b = next(s for s in family['sheets'] if (s['tier'], s['variant'], s['role']) == (tier, 'b', 'base'))
            assert a['sha256'] != b['sha256'], 'Variants must differ'
        assert all(v['peak_base_alpha'] > .95 for v in footprint.values())
        motion = []
        for variant in ('a', 'b'):
            rows = [p for p in presentation['pose_audit'] if p['tier'] == 'standard' and p['variant'] == variant]
            radius = lambda p: sum(math.hypot(r['co'][0], r['co'][1]) for r in p['native_samples'])/8
            first, last = radius(rows[0]), radius(rows[-1])
            peak = max(radius(r) for r in rows)
            if key == 'morphium':
                assert last < first*.1
            elif key == 'arc':
                # The retained window starts at frame 10 (t=1/23), after the
                # zero-time radius. The pulse returns below that first sample.
                assert 0 < last < first < peak < .23 and peak > first+.03
            else:
                assert last > first+.1
            motion.append({'variant': variant, 'start_mean_radius': first, 'end_mean_radius': last, 'peak_mean_radius': peak})
        result['families'].append({'key': key, 'quality': 'ultra', 'raw_frames': 144,
            'atlases': 8, 'footprints_at_alpha_0_2': footprint, 'native_motion': motion})
    assert total == 88 and len(manifest['families']) == 11
    for source in HERE.glob('*.py'):
        ast.parse(source.read_text())
    viewer = root/'review/index.html'
    html = viewer.read_text(encoding='utf-8')
    assert all(token not in html for token in ('__PILOT_DATA__', '__TIMELINES__', '__ANIMATIONS__'))
    viewer_data = json.loads((root/'review/review-data.json').read_text())
    assert len(viewer_data['families']) == 11
    for family in manifest['families']:
        reference = root/'reference'/(family['key']+'-original.png')
        assert reference.is_file()
        assert family['key'] in viewer_data['original_counts']
        pixels, depth, _ = read_frame(reference)
        size, columns = viewer_data['original_frame_size'], viewer_data['original_line_length']
        assert pixels.shape[:2] == (size*math.ceil(viewer_data['original_counts'][family['key']]/columns), size*columns)
    for relative in re.findall(r'(?:src|href)="([^"]+)"', html):
        assert (viewer.parent/relative).is_file(), 'Missing viewer dependency: '+relative
    script = re.search(r'<script>(.*?)</script>', html, re.S).group(1)
    (root/'review/viewer-check.js').write_text(script, encoding='utf-8')
    subprocess.run(['node', '--check', str(root/'review/viewer-check.js')], check=True)
    subprocess.run(['node', str(HERE/'check_viewer.cjs'), str(root)], check=True)
    dependencies = list(HERE.glob('*.py'))+list(HERE.glob('*.json'))+list(HERE.glob('*.lua'))+list(HERE.glob('*.html'))+list(HERE.glob('*.md'))
    dependencies += list(HERE.glob('*.cjs'))
    dependencies += [HERE.parent/'bullet-visuals'/name for name in ('render.py', 'render_faceted.py')]
    dependencies += [ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'/name for name in
                     ('render_factorio_preset.py', 'render_quality.py', 'render_resources.py', 'png_frames.py')]
    dependencies += [Path.home()/'.codex/skills/blender-nexus/scripts'/name for name in
                     ('nexus_runtime.py', 'nexus_transfer.py', 'nexus_common.py')]
    dependencies += [ROOT/'factorioRenderingPreset_v4.blend']
    dependencies += [ROOT/'exotic-space-industries-remembrance'/name for name in
        ('lib/bullet-impact-config.lua', 'lib/bullet-impact-effects.lua', 'lib/bullet-visual-config.lua',
         'lib/bullet-visual-assets.lua', 'lib/lib.lua', 'prototypes/computer-age/exotic-magazine-effects.lua',
         'prototypes/computer-age/exotic-magazines.lua')]
    dependencies += [root/'bullet-impact-assets.lua', root/'integration/bullet-visuals.lua',
        ROOT/'scripts/qc/bullet-impacts/test_effects.lua', ROOT/'scripts/qc/bullet-visuals/test_scale.lua']
    source_root = root/'reproduction'
    source_root.mkdir(exist_ok=True)
    result['generator_dependencies'] = []
    for index, source in enumerate(dependencies):
        target = source_root/(f'{index:02d}-'+source.name)
        shutil.copyfile(source, target)
        result['generator_dependencies'].append({'path': str(source), 'sha256': sha(source),
            'retained_copy': target.relative_to(root).as_posix()})
    result.update(raw_frames=1584, newly_rendered_frames=1152, reused_approved_frames=432,
        atlases=88, png_depth=16, source_witness_checks=24, reused_source_witness_checks=24,
        viewer_javascript_syntax=True, viewer_function_checks=True,
        browser_playback_reviewed=False, native_motion_claim='GLSL-authored NeXus poses')
    (root/'offline-audit.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k: result[k] for k in ('passed', 'raw_frames', 'atlases', 'source_witness_checks')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    args = parser.parse_args()
    run(args.root.resolve())
