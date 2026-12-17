"""Read retained geothermal evidence. Never recapture or relabel engine evidence."""
import hashlib
import json
from pathlib import Path
import re
import zipfile


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def first_impact_tick(receipt, kind):
    """Read the native playback check; never infer an impact from FPS or pixels."""
    if kind != 'foam-playback':
        return None
    values = [row.get('detail', {}).get('first_impact') for row in receipt.get('checks', [])
              if row.get('name') == 'playback-sustained-after-impact' and row.get('passed') is True]
    values = [value for value in values if value is not None]
    if any(type(value) is not int for value in values) or len(set(values)) > 1:
        raise ValueError('Native first-impact metadata is invalid or ambiguous')
    return values[0] if values else None


def load_native(root, run, kind='foam-playback', *, require_samples=False, verify=True):
    """Preserve the historical inspector's strict receipt/sample contract."""
    root = Path(root)
    if not re.fullmatch('[0-9a-f]{32}', run):
        raise ValueError('Expected a 32-character native run identifier')
    archive = root / '.factorio-qc/managed' / run / 'evidence.zip'
    folder = root / 'output/meshy/geothermal/native-review' / run
    with zipfile.ZipFile(archive) as bundle:
        receipt = json.loads(bundle.read('reports/geothermal-visual.receipt.json'))
        result = json.loads(bundle.read('reports/visual-result.json'))
    if (receipt.get('passed') is not True or result.get('passed') is not True
            or receipt.get('run_id') != run or result.get('run_id') != run
            or not receipt.get('input_hash') or receipt['input_hash'] != result.get('input_hash')
            or not receipt.get('engine_version') or receipt['engine_version'] != result.get('engine_version')):
        raise ValueError('Native run identity and successful receipts must agree')
    frames = [dict(row) for row in receipt['frames'] if row['kind'] == kind]
    if not frames or any(type(row.get('tick')) is not int for row in frames):
        raise ValueError('Need a captured sequence with integer simulation ticks')
    ticks = [row['tick'] for row in frames]
    if any(b <= a for a, b in zip(ticks, ticks[1:])):
        raise ValueError('Choose one strictly ordered timeline of ticks')
    if require_samples or any('sample' in row for row in frames):
        samples = [row.get('sample') for row in frames]
        if any(type(s) is not int for s in samples) or samples != list(range(len(frames))):
            raise ValueError('Native samples must be a complete, unique zero-based sequence in tick order')
    names = [Path(row['path']).name for row in frames]
    if len(set(names)) != len(names):
        raise ValueError('Sequence reuses an image filename')
    hashes = {}
    for row in result['retained_captures']:
        name = Path(row['path']).name
        if name in hashes:
            raise ValueError('Retained inventory reuses an image filename')
        hashes[name] = row['sha256']
    if verify:
        for name in names:
            if name not in hashes or sha256(folder / name) != hashes[name]:
                raise ValueError('Native capture changed or is missing: ' + name)
    return archive, folder, receipt, result, frames, hashes
