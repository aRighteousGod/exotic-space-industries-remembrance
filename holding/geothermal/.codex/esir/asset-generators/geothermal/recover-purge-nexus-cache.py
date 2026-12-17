"""Reattach an intact purge cache after recovering its pre-bake task scene.

Run setup once, then prime after Blender's deferred initialization. No operation
enters Record or overwrites cache files. Native witness replay remains a separate
required check. Restore original generator flags after that replay, before saving.
"""
import hashlib
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path.home()/'.codex/skills/blender-nexus/scripts'))
import nexus_runtime as nx
from nexus_common import verify_inventory


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def differences(left, right, path=''):
    if isinstance(left, dict) and isinstance(right, dict):
        return [row for key in sorted(set(left)|set(right))
                for row in differences(left.get(key), right.get(key), path+'/'+key)]
    if isinstance(left, list) and isinstance(right, list) and len(left) == len(right):
        return [row for index, (a, b) in enumerate(zip(left, right))
                for row in differences(a, b, path+'/'+str(index))]
    return [] if left == right else [{'path': path, 'recorded': left, 'reopened': right}]


def context(root):
    root = Path(root).resolve()
    root.relative_to(Path(__file__).resolve().parents[4]/'output')
    record = json.loads((root/'recipe.json').read_text())
    job = json.loads((root/'cache/job.json').read_text())
    scene = bpy.context.scene
    nx.require_backend()
    if nx._ACTIVE or job['state'] != 'complete' or job['backend'] != nx.BACKEND:
        raise RuntimeError('Recover only an idle, complete cache for this backend')
    if scene.name != record['recipe']['name'] or scene.name != job['specification']['scene']:
        raise ValueError('Select the recovered task scene first')
    if (scene.frame_start, scene.frame_end, scene.render.fps, scene.render.fps_base,
            scene.unit_settings.scale_length) != (
            record['recipe']['frame_start'], record['recipe']['frame_end'], record['fps'], 1, 1):
        raise ValueError('Recovered source range, time or units differ')
    errors = verify_inventory(root/'cache/cache', job['cache_inventory'])
    if errors:
        raise ValueError('Retained cache changed: '+str(errors))
    names = {row['name'] for row in job['cache_sources'] if row['complete'] and row['cached']}
    if len(names) != 4 or any(name not in scene.objects for name in names):
        raise ValueError('This recovery requires all four purge cache sources')
    return root, record, job, scene, names


def setup(root):
    root, record, job, scene, names = context(root)
    receipt = root/'cache-reattachment.json'
    if receipt.exists() or any(o.get('nexus_modifier_type') == 'NX_CACHE' for o in scene.objects):
        raise ValueError('Setup is single-use; preserve the existing recovery')
    expected, actual = job['specification']['inputs'], nx.inspect(scene)
    changes = differences(expected, actual)
    allowed = []
    for index, (before, after) in enumerate(zip(expected['objects'], actual['objects'])):
        if before.get('nexus_type') != 'NX_EMITTER':
            continue
        old, new = before['settings'], after['settings']
        old_channels, new_channels = old['display_channels'], new['display_channels']
        for channel, (a, b) in enumerate(zip(old_channels, new_channels)):
            if (a['ID_NX_EMITTER_COLOR_MODE'] == b['ID_NX_EMITTER_COLOR_MODE'] == 'SINGLE'
                    and old['ID_NX_EMITTER_COLOR_MODE'] == new['ID_NX_EMITTER_COLOR_MODE'] == 'SINGLE'
                    and old['ID_NX_EMITTER_NOISE_SEED'] == new['ID_NX_EMITTER_NOISE_SEED']
                    and b['ID_NX_EMITTER_NOISE_SEED'] == new['ID_NX_EMITTER_NOISE_SEED']):
                allowed.append(f'/objects/{index}/settings/display_channels/{channel}/ID_NX_EMITTER_NOISE_SEED')
    if any(row['path'] not in allowed for row in changes):
        raise ValueError('Recovered inputs differ outside the unused SINGLE-colour normalization: '+json.dumps(changes))
    # The original native ID is encoded in every recorded source directory.
    ids = set()
    for name in names:
        folders = [p for p in (root/'cache/cache').iterdir() if p.is_dir() and p.name.startswith(name+'_')]
        if len(folders) != 1:
            raise ValueError('Expected one recorded directory for '+name)
        ids.add(folders[0].name[len(name)+1:])
    if len(ids) != 1:
        raise ValueError('Source directories disagree about cache identity')
    flags = {o.name: o.nexus_modifier.enabled for o in scene.objects
             if o.get('nexus_modifier_type') in {'NX_FLUIDS', 'NX_FOAM', 'NX_SHEETER'}}
    if len(flags) != 3:
        raise ValueError('Recovery is restricted to the qualified three-generator purge recipe')
    cache = None
    try:
        for name in flags:
            scene.objects[name].nexus_modifier.enabled = False
        cache = nx.create('NX_CACHE', 'Recovered purge playback', settings={'enabled': False})
        props = cache.nexus_modifier
        nx.assign(props, {
            'ID_NX_CACHE_DIRECTORY': str(root/'cache/cache'), 'ID_NX_CACHE_ID': ids.pop(),
            'ID_NX_CACHE_FORMAT': 'ID_NX_CACHE_FORMAT_NEXUS',
            'ID_NX_CACHE_EXT_SEPARATOR': '_', 'ID_NX_CACHE_INDEX_PADDING': 6,
            'ID_NX_CACHE_RETIMING': 'ID_NX_CACHE_RETIMING_DISABLED',
            'ID_NX_CACHE_OFFSET': 0, 'ID_NX_CACHE_TIME_SCALE': 100, 'ID_NX_CACHE_AUTO': True,
        })
        for name in sorted(names):
            row = props.cache_sources.add()
            row.obj, row.enabled = scene.objects[name], True
        props.ID_NX_CACHE_MODE = 'ID_NX_CACHE_MODE_PLAYBACK'
        props.enabled = True
        scene['is_caching'] = False
        result = {'job': job['id'], 'job_sha256': digest(root/'cache/job.json'),
                  'generator_sha256': digest(Path(__file__)), 'scene': scene.name,
                  'cache_object': cache.name, 'cache_id': props.ID_NX_CACHE_ID,
                  'sources': sorted(names), 'generator_flags': flags, 'status': 'awaiting native initialization',
                  'input_differences': changes,
                  'source_custody': 'Original scene and native cache remain unchanged',
                  'display_exception': 'Reopened SINGLE display channel adopts flat colour noise seed; no particle birth RNG change'}
        receipt.write_text(json.dumps(result, indent=2)+'\n')
        return result
    except Exception:
        if cache is not None:
            cache.nexus_modifier.enabled = False
        for name, value in flags.items():
            scene.objects[name].nexus_modifier.enabled = value
        raise


def prime(root):
    root, record, job, scene, names = context(root)
    receipt = root/'cache-reattachment.json'
    result = json.loads(receipt.read_text())
    if result['job_sha256'] != digest(root/'cache/job.json'):
        raise ValueError('Original job receipt changed')
    cache = scene.objects[result['cache_object']]
    props = cache.nexus_modifier
    if (props.ID_NX_CACHE_MODE != 'ID_NX_CACHE_MODE_PLAYBACK' or not props.enabled
            or props.ID_NX_CACHE_ID != result['cache_id']
            or Path(bpy.path.abspath(props.ID_NX_CACHE_DIRECTORY)).resolve() != root/'cache/cache'
            or props.ID_NX_CACHE_RETIMING != 'ID_NX_CACHE_RETIMING_DISABLED'
            or props.ID_NX_CACHE_OFFSET != 0 or props.ID_NX_CACHE_TIME_SCALE != 100
            or not props.ID_NX_CACHE_AUTO
            or any(scene.objects[name].nexus_modifier.enabled for name in result['generator_flags'])):
        raise ValueError('Playback identity or isolated generator flags changed')
    handler, cache_api = nx.module('handlers.pipeline'), nx.module('modifiers.nx_cache')
    pipeline = handler.ensure_pipeline_for_scene(scene)
    if not pipeline:
        raise RuntimeError('Native pipeline not ready; retry prime after initialization')
    handler.sync_all_objects(scene)
    handle = handler.get_nexus_obj_handle(scene, cache)
    if not handle:
        raise RuntimeError('Native cache handle not ready')
    cache_api.NXCacheModifier.prime_sources(cache, handle, props, scene)
    cache_api.refresh_cache_state(scene)
    actual = {r.obj.name for r in props.cache_sources if r.obj and r.enabled}
    if actual != names or not all(scene.objects[name].nexus_modifier.is_cached_full for name in names):
        raise RuntimeError('All four sources must report complete before replay')
    result.update(status='native full sources; witness replay pending', pipeline=int(pipeline), handle=int(handle))
    receipt.write_text(json.dumps(result, indent=2)+'\n')
    return {key: result[key] for key in ('status', 'sources', 'pipeline', 'handle')}


def restore(root):
    root, record, job, scene, names = context(root)
    result = json.loads((root/'cache-reattachment.json').read_text())
    for name, value in result['generator_flags'].items():
        scene.objects[name].nexus_modifier.enabled = value
    nx.module('handlers.pipeline').sync_all_objects(scene)
    return {'restored': result['generator_flags']}
