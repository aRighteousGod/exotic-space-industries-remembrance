"""Stage one verified machinery export with the shipping animation implementation."""
import json
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[3]
GENERATOR = ROOT/'.codex/esir/asset-generators/geothermal'
sys.path.insert(0, str(GENERATOR))
from machinery_export import digest, merge_catalogue, require, validate_role

CATALOGUE = 'exotic-space-industries-remembrance/prototypes/geothermal-motion-assets.lua'
PREFIX = 'exotic-space-industries-remembrance-graphics-7/graphics/entities/geothermal/'
GRAPHICS_SOURCE = ROOT/'exotic-space-industries-remembrance/prototypes/geothermal-graphics.lua'
DIRECTIONS = ('north', 'east', 'south', 'west')


def load(bundle):
    path = Path(bundle)/'integration-receipt.json'
    receipt = json.loads(path.read_text(encoding='utf8'))
    names = {row['name'] for row in receipt['assets']}
    require(len(names) == 1, 'Review one machinery family per native capture')
    name = names.pop()
    files = {Path(row['target']).as_posix(): row for row in receipt['files']}
    require(len(files) == len(receipt['files']) and CATALOGUE in files, 'Duplicate or missing export target')
    for row in files.values():
        require(digest(row['source']) == row['sha256'], 'Exported file changed')
    catalogue_path = Path(files[CATALOGUE]['source'])
    catalogue = catalogue_path.read_bytes().decode('utf8')
    merge_catalogue(catalogue, {})  # Refuse unknown Lua rather than evaluating it.
    rows = [line for line in catalogue.splitlines() if line.strip().startswith('{name="'+name+'",')]
    require(len(rows) == 1, 'Selected catalogue row missing or duplicated')
    match = re.match(r'\s*\{name="([a-z][a-z0-9-]*)",kind="([a-z-]+)",mode="([a-z-]+)",', rows[0])
    require(match is not None, 'Unknown selected catalogue row')
    _, kind, mode = match.groups()
    require((kind == 'generator' and mode == 'generator') or
            (kind == 'assembling-machine' and mode in {'native', 'native-full', 'worker', 'ambient'}),
            'Unsupported machinery clock owner')
    roles = ('full',) if mode == 'native-full' else ('base', 'motion')
    witnesses = {row['role']: row for row in receipt['assets']}
    require(len(witnesses) == len(receipt['assets']) and set(witnesses) == set(roles), 'Incomplete candidate roles')
    asset = {'name': name, 'kind': kind, 'mode': mode}
    bindings = {str(path.resolve()): digest(path), str(GRAPHICS_SOURCE): digest(GRAPHICS_SOURCE)}
    for role, witness in witnesses.items():
        paths = [Path(value) for value in witness['bindings']]
        for source in paths:
            require(digest(source) == witness['bindings'][str(source)], 'Export source binding changed')
        crop = [p for p in paths if p.name == 'crop-manifest.json']
        raw = [p for p in paths if p.name == 'factorio-preset-render-manifest.json']
        require(len(crop) == len(raw) == 1, 'Missing raw/crop bindings')
        asset[role], asset[role+'_raw'] = str(crop[0].parent), str(raw[0].parent)
        bindings.update(witness['bindings'])
    expected_files, parts, common = {}, [], None
    for role in roles:
        crop, registration, checked = validate_role(asset, role)
        require(all(witnesses[role][key] == value for key, value in checked.items()), 'Export witness differs from raw validation')
        require(common is None or common == registration, 'Base/motion registration differs')
        common = registration
        parts.append(role+'={width=%d,height=%d,scale=%.17g,shift={%.17g,%.17g},glow=%s}' %
            (crop['frame_width'], crop['frame_height'], crop['scale'], *crop['shift'], str('Light A' in crop['passes']).lower()))
        for folder, suffix in (('Object', ''), ('Shadow', '_shadow'), ('Light A', '_light_additive')):
            for index, entry in enumerate(crop['passes'].get(folder, [])):
                target = PREFIX+name+f'/geothermal-{name}-{role}-{DIRECTIONS[index]}{suffix}.png'
                require(target in files and Path(files[target]['source']).resolve() == (ROOT/entry['path']).resolve()
                        and files[target]['sha256'] == entry['sha256'], 'Native target differs from verified atlas')
                expected_files[target] = files[target]
    expected_row = '    {name="'+name+'",kind="'+kind+'",mode="'+mode+'",'+','.join(parts)+'},'
    require(rows[0] == expected_row, 'Catalogue dimensions/registration differ from verified atlas')
    require(set(files) == set(expected_files) | {CATALOGUE}, 'Unrelated export target')
    for row in files.values():
        bindings[str(Path(row['source']).resolve())] = row['sha256']
    return {'catalogue_sha256': digest(catalogue_path), 'receipt_sha256': digest(path), 'bindings': bindings,
            'asset': {'name': name, 'kind': kind, 'mode': mode}, 'catalogue': str(catalogue_path),
            'files': list(expected_files.values()), 'frames': 680,
            'placeholder_exceptions': [row['accepted_placeholder_exception'] for row in witnesses.values()
                                       if row.get('accepted_placeholder_exception')],
            'boundary': 'Private native candidate only. No shipping promotion or motion acceptance.'}


def verify_staged(record):
    for path, expected in record['bindings'].items():
        require(digest(path) == expected, 'Machinery candidate input changed during capture')
    for row in record['staged']:
        require(digest(row['path']) == row['sha256'], 'Private machinery file changed during capture')


def stage(bundle, helper, evidence, runner):
    record = load(bundle)
    source = GRAPHICS_SOURCE.read_text(encoding='utf8')
    start, end = 'local function motion_layers(', 'function model.apply()'
    require(source.count(start) == source.count(end) == 1, 'Shipping animation boundaries changed')
    implementation = source[source.index(start):source.index(end)]
    require('local function apply_motion(' in implementation, 'Missing shipping animation application')
    require('local path=ei_graphics_7_path.."graphics/entities/geothermal/"' in implementation,
            'Shipping atlas path contract changed')
    staged = []
    for entry in record['files']:
        # Preserve the exact shipping-relative filename under the private helper.
        relative = Path(entry['target']).as_posix().split('/graphics/', 1)[1]
        target = helper/'graphics'/relative
        require(not target.exists(), 'Preserve existing private machinery staging')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(entry['source'], target)
        staged.append({'path': str(target), 'sha256': entry['sha256']})
    catalogue = helper/'machinery-candidate.lua'
    require(not catalogue.exists(), 'Preserve existing private catalogue')
    shutil.copy2(record['catalogue'], catalogue)
    staged.append({'path': str(catalogue), 'sha256': record['catalogue_sha256']})
    final_data = helper/'data-final-fixes.lua'
    require(not final_data.exists(), 'Machinery review cannot mix another data-stage fixture')
    text = ('-- Private path root; the animation functions below are copied verbatim from shipping source.\n'
            'local ei_graphics_7_path="__esir-qc-native-tests__/"\n'+implementation+
            '\nlocal selected='+runner.lua(record['asset'])+'\n'+
            'local candidate_sha256='+runner.lua(record['receipt_sha256'])+'\n'+
            Path(__file__).with_name('data-machinery-motion.lua').read_text(encoding='utf8'))
    final_data.write_text(text, encoding='utf8')
    staged.append({'path': str(final_data), 'sha256': digest(final_data)})
    record['staged'] = staged
    verify_staged(record)
    shutil.copy2(Path(bundle)/'integration-receipt.json', evidence/'machinery-integration-receipt.json')
    (evidence/'machinery-staged-inputs.json').write_text(json.dumps(record, indent=2)+'\n', encoding='utf8')
    return record


def verify_log(log, record):
    marker = 'ESIR_MACHINERY_DRAFT '+record['receipt_sha256']+' asset='+record['asset']['name']+' frames=32'
    require(marker in log, 'Missing resolved machinery draft witness')
