"""Lossless RGB/RGBA PNG sheet packing after Blender applies the display transform.

No alpha reinterpretation, color conversion, or 16->8-bit intermediate. NumPy is
bundled with Blender; no Pillow installation is needed inside Blender.
"""
from pathlib import Path
import struct
import zlib

import numpy as np

SIGNATURE = b"\x89PNG\r\n\x1a\n"
COLOR_CHUNKS = {b"sRGB", b"gAMA", b"cHRM", b"iCCP", b"cICP", b"sBIT"}


def read_frame(path):
    blob = Path(path).read_bytes()
    if blob[:8] != SIGNATURE:
        raise ValueError(f"Not a PNG: {path}")
    offset, compressed, metadata = 8, bytearray(), []
    width = height = depth = color = interlace = None
    while offset + 12 <= len(blob):
        length = struct.unpack_from(">I", blob, offset)[0]
        kind = blob[offset+4:offset+8]
        data = blob[offset+8:offset+8+length]
        crc = struct.unpack_from(">I", blob, offset+8+length)[0]
        if zlib.crc32(kind + data) & 0xffffffff != crc:
            raise ValueError(f"Invalid PNG checksum: {path}")
        if kind == b"IHDR":
            width, height, depth, color, compression, filtering, interlace = struct.unpack(">IIBBBBB", data)
            if compression or filtering:
                raise ValueError("Unsupported PNG compression/filter method")
        elif kind == b"IDAT":
            compressed.extend(data)
        elif kind in COLOR_CHUNKS:
            metadata.append((kind, data))
        offset += length + 12
    if color not in (2, 6) or depth not in (8, 16) or interlace != 0:
        raise ValueError(f"Expected non-interlaced 8/16-bit RGB/RGBA PNG: {path}")
    channels, sample_bytes = (4 if color == 6 else 3), depth // 8
    bpp = channels * sample_bytes
    stride = width * bpp
    decoded = zlib.decompress(compressed)
    if len(decoded) != height * (stride + 1):
        raise ValueError(f"Unexpected PNG payload size: {path}")
    rows = np.zeros((height, stride), dtype=np.uint8)
    for y in range(height):
        pos = y * (stride + 1)
        filt = decoded[pos]
        row = bytearray(decoded[pos+1:pos+stride+1])
        above = rows[y-1] if y else np.zeros(stride, dtype=np.uint8)
        if filt == 1:
            data = np.frombuffer(row, dtype=np.uint8).copy()
            for channel in range(bpp):
                data[channel::bpp] = np.cumsum(data[channel::bpp], dtype=np.uint32).astype(np.uint8)
            rows[y] = data
            continue
        if filt == 2:
            rows[y] = (np.frombuffer(row, dtype=np.uint8).astype(np.uint16) + above).astype(np.uint8)
            continue
        if filt not in (0, 3, 4):
            raise ValueError(f"Unsupported PNG filter: {filt}")
        if filt:
            for x in range(stride):
                left = row[x-bpp] if x >= bpp else 0
                up = int(above[x])
                if filt == 3:
                    predictor = (left + up) // 2
                else:
                    corner = int(above[x-bpp]) if x >= bpp else 0
                    p = left + up - corner
                    a, b, c = abs(p-left), abs(p-up), abs(p-corner)
                    predictor = left if a <= b and a <= c else up if b <= c else corner
                row[x] = (row[x] + predictor) & 255
        rows[y] = np.frombuffer(row, dtype=np.uint8)
    pixels = rows.reshape(height, width, bpp)
    if channels == 3:
        pixels = np.concatenate((pixels, np.full((height, width, sample_bytes), 255, dtype=np.uint8)), axis=2)
        # sBIT describes the source channel count; RGB -> RGBA needs an alpha entry.
        metadata = [(k, v + bytes([depth]) if k == b"sBIT" else v) for k, v in metadata]
    return pixels, depth, metadata


def _chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)


def pack_frames(frame_paths, output_sheet, columns, rows, padding=0, crop=None):
    if not frame_paths or columns < 1 or rows < 1 or len(frame_paths) > columns * rows or padding < 0:
        raise ValueError("Invalid sheet layout")
    pixels = None
    for index, path in enumerate(frame_paths):
        data, depth, metadata = read_frame(path)
        if crop is not None:
            if (len(crop) != 4 or any(not isinstance(v, int) for v in crop)
                    or not 0 <= crop[0] < crop[2] <= data.shape[1]
                    or not 0 <= crop[1] < crop[3] <= data.shape[0]):
                raise ValueError('Crop must be an integer rectangle inside every source frame')
            data = data[crop[1]:crop[3], crop[0]:crop[2]]
        if pixels is None:
            height, width, bpp = data.shape
            expected_depth, expected_metadata = depth, metadata
            pixels = np.zeros((rows * height + (rows-1) * padding,
                               columns * width + (columns-1) * padding, bpp), dtype=np.uint8)
        if data.shape != (height, width, bpp) or depth != expected_depth or metadata != expected_metadata:
            raise ValueError(f"Frame dimensions, depth or color metadata differ: {path}")
        x, y = (index % columns) * (width + padding), (index // columns) * (height + padding)
        pixels[y:y+height, x:x+width] = data
    write_frame(output_sheet, pixels, expected_depth, expected_metadata)
    return pixels.shape[1], pixels.shape[0]


def write_frame(path, pixels, depth, metadata=()):
    """Write encoded RGBA channel bytes unchanged, including 16-bit low bytes."""
    if (depth not in (8, 16) or pixels.dtype != np.uint8 or pixels.ndim != 3
            or pixels.shape[2] != 4 * (depth // 8) or min(pixels.shape[:2]) < 1):
        raise ValueError('Expected nonempty encoded RGBA bytes at 8 or 16 bit depth')
    sheet_h, sheet_w, bpp = pixels.shape
    compressor = zlib.compressobj(6)
    payload = bytearray()
    for row in pixels:
        # Sub filtering keeps sheets compact without changing channel bytes.
        raw = row.reshape(-1)
        filtered = raw.copy()
        filtered[bpp:] = (raw[bpp:].astype(np.int16) - raw[:-bpp]).astype(np.uint8)
        payload.extend(compressor.compress(b"\x01" + filtered.tobytes()))
    payload.extend(compressor.flush())
    blob = SIGNATURE + _chunk(b"IHDR", struct.pack(">IIBBBBB", sheet_w, sheet_h, depth, 6, 0, 0, 0))
    for kind, value in metadata:
        blob += _chunk(kind, value)
    blob += _chunk(b"IDAT", payload) + _chunk(b"IEND", b"")
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(blob)
