"""Explicit alpha-only endpoint treatment for native stream-link artwork.

Completed render pixels remain immutable. The derived atlas retains RGB channel
bytes and color metadata, and has independent transformation verification.
"""
import hashlib
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.codex/skills/meshy-blender-spritesheet/scripts'))
from png_frames import read_frame, write_frame


def transformed(pixels, depth, part, fraction):
    if not math.isfinite(fraction) or not 0 < fraction <= .5:
        raise ValueError('Endpoint fraction must be finite and within (0, .5]')
    width, height, columns = part['width'], part['height'], part['columns']
    rows = math.ceil(32 / columns)
    if pixels.shape[:2] != (height * rows, width * columns):
        raise ValueError('Expected the complete 32-frame spine atlas')
    sample_bytes = depth // 8
    alpha_bytes = pixels[:, :, 3 * sample_bytes:]
    alpha = alpha_bytes[:, :, 0].astype(np.uint32)
    if depth == 16:
        alpha = alpha * 256 + alpha_bytes[:, :, 1]
    x = np.arange(width, dtype=np.float64)
    edge = np.clip(np.minimum(x, width - 1 - x) / (width * fraction), 0, 1)
    envelope = edge * edge * (3 - 2 * edge)
    weighted = np.rint(alpha * np.tile(envelope, columns)).astype(np.uint16)
    result = pixels.copy()
    if depth == 16:
        result[:, :, 6] = weighted >> 8
        result[:, :, 7] = weighted & 255
    else:
        result[:, :, 3] = weighted
    return result


def stage(source, destination, part, fraction):
    destination=Path(destination)
    if destination.exists():
        raise FileExistsError(destination)
    pixels, depth, metadata = read_frame(source)
    result=transformed(pixels,depth,part,fraction)
    write_frame(destination, result, depth, metadata)
    decoded, decoded_depth, decoded_metadata = read_frame(destination)
    assert np.array_equal(decoded, result)
    assert np.array_equal(decoded[:, :, :3 * (depth//8)], pixels[:, :, :3 * (depth//8)])
    assert decoded_depth == depth and decoded_metadata == metadata
    sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return {'source': str(source), 'source_sha256': sha(source),
        'output': str(destination), 'output_sha256': sha(destination),
        'generator_sha256': sha(__file__), 'depth': depth, 'frame_count': 32,
        'width': part['width'], 'height': part['height'], 'columns': part['columns'],
        'scale': part['scale'], 'shift': part['shift'], 'edge_fraction': fraction,
        'operation': 'Alpha times horizontal smoothstep at both ends, rounded to native channel precision',
        'rgb_bytes_unchanged': True, 'png_metadata_unchanged': True,
        'decoded_roundtrip_exact': True, 'shipping': False}


def validate(receipt):
    """Recompute the declared transform from the retained untreated atlas."""
    sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
    for key in ('source','output'):
        path=Path(receipt[key]).resolve()
        if not path.is_relative_to(ROOT/'output') or sha(path)!=receipt[key+'_sha256']:
            raise ValueError('Endpoint treatment artifact changed: '+key)
    if receipt['generator_sha256']!=sha(__file__):
        raise ValueError('Endpoint generator changed after packing')
    original,depth,metadata=read_frame(receipt['source'])
    actual,actual_depth,actual_metadata=read_frame(receipt['output'])
    expected=transformed(original,depth,receipt,receipt['edge_fraction'])
    if actual_depth!=depth or actual_metadata!=metadata or not np.array_equal(actual,expected):
        raise ValueError('Endpoint derivative differs from its exact declared transform')
    return 32
