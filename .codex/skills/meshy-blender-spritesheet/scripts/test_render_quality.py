"""Host checks for the shared quality, command and workload contracts."""
import argparse
import importlib.util
from pathlib import Path
import unittest
from contextlib import contextmanager
import uuid
import struct
import zlib

import numpy as np
from png_frames import pack_frames, read_frame, write_frame
from review_render_quality import read_png

from render_quality import PROFILES, add_quality_arguments, resolve_quality

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location("asset_pipeline", ROOT / ".codex/skills/esir-asset-pipeline/scripts/run_asset_pipeline.py")
pipeline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pipeline)


@contextmanager
def packing_workspace():
    # mkdir's inherited ACL works in the Windows sandbox; tempfile's 0700 ACL does not.
    folder = ROOT / "output" / ("render-quality-test-" + uuid.uuid4().hex)
    folder.mkdir()
    try:
        yield folder
    finally:
        assert folder.resolve().parent == (ROOT / "output").resolve()
        for path in folder.glob("*.png"):
            path.unlink()
        folder.rmdir()


class QualityTests(unittest.TestCase):
    def test_profiles(self):
        for name, expected in (("smoke", (16, 1)), ("final", (1024, 1)), ("ultra", (4096, 2))):
            with self.subTest(name=name):
                settings = resolve_quality({"quality": name})["settings"]
                self.assertEqual((settings["samples"], settings["supersampling"]), expected)
        self.assertEqual(PROFILES["final"]["noise_threshold"], .01)
        self.assertEqual(PROFILES["ultra"]["transparent_bounces"], 32)

    def test_legacy_and_override(self):
        self.assertEqual(resolve_quality({})["settings"]["samples"], 64)
        self.assertEqual(resolve_quality({}, legacy_samples=256)["settings"]["samples"], 256)
        result = resolve_quality({"quality": "ultra", "samples": 32, "use_denoising": False})
        self.assertEqual(result["settings"]["min_samples"], 32)
        self.assertFalse(result["settings"]["use_denoising"])
        self.assertEqual(result["overrides"], {"samples": 32, "use_denoising": False})
        self.assertEqual(PROFILES["ultra"]["min_samples"], 128)

    def test_invalid(self):
        cases = [{"quality": "bad"}, {"samples": 0}, {"samples": True}, {"samples": 2.5},
                 {"noise_threshold": float("nan")}, {"noise_threshold": 2},
                 {"supersampling": 3}, {"min_samples": 65, "samples": 64},
                 {"quality": "final", "engine": "eevee"}, {"use_denoising": "false"},
                 {"clamp_indirect": -1}, {"volume_bounces": -1}]
        for options in cases:
            with self.subTest(options=options), self.assertRaises(ValueError):
                resolve_quality(options)

    def test_command_roundtrip(self):
        for step, build in (("render_static", pipeline.build_static_command),
                            ("render_procedural", pipeline.build_procedural_command),
                            ("render_preset", pipeline.build_preset_command)):
            section = {"enabled": True, "test_cube": True, "test_asset": "machine",
                       "quality": "ultra", "samples": 192, "noise_threshold": .006,
                       "min_samples": 64, "supersampling": 1, "max_bounces": 15,
                       "clamp_indirect": 3.0, "use_denoising": False}
            command = build({"asset_name": "test", step: section})
            parser = argparse.ArgumentParser()
            add_quality_arguments(parser)
            args, _ = parser.parse_known_args(command[command.index("--") + 1:])
            self.assertEqual(resolve_quality(args), resolve_quality(section))
            self.assertEqual(command.count("--samples"), 1)

    def test_estimator_profile_and_dimensions(self):
        for step in ("render_static", "render_procedural", "render_preset"):
            section = {"enabled": True, "quality": "final", "resolution": 100,
                       "frame_size": 100, "frames": 2, "directions": 2}
            final = pipeline.render_cost_estimate({step: section})["items"][0]
            ultra = pipeline.render_cost_estimate({step: {**section, "quality": "ultra"}})["items"][0]
            self.assertEqual(ultra["internal_resolution"], [200, 200])
            self.assertEqual(final["resolution"], ultra["resolution"])
            self.assertAlmostEqual(ultra["megapixel_samples"] / final["megapixel_samples"], 16, delta=.01)
        legacy = pipeline.render_cost_estimate({"render_procedural": {"enabled": True, "factorio_preset_defaults": True}})["items"][0]
        self.assertEqual((legacy["frames"], legacy["samples"], legacy["resolution"]), (64, 256, [384, 384]))
        legacy_static = pipeline.render_cost_estimate({"render_static": {"enabled": True, "factorio_preset_defaults": True}})["items"][0]
        self.assertEqual(legacy_static["frames"], 64)

    def test_prompt_contract(self):
        # This checks the documented agent policy, not a nonexistent CLI timeout.
        text = " ".join((Path(__file__).parents[1] / "references/render-quality.md").read_text(encoding="utf-8").split())
        for clause in ("60 seconds", "request_user_input_async", "late reply", "same batch", "Smoke"):
            self.assertIn(clause, text)


class PackingTests(unittest.TestCase):
    def test_crop_preserves_16bit_low_bytes_and_metadata(self):
        with packing_workspace() as folder:
            folder=Path(folder)
            values=np.arange(6*7*4,dtype=np.uint16).reshape(6,7,4)+257
            values[1,2,3]=1  # Alpha lives only in the low byte; Pillow loses it.
            raw=values.astype('>u2').view(np.uint8).reshape(6,7,8)
            source,target=folder/'frame.png',folder/'cropped.png'
            metadata=[(b'sRGB',b'\x00')]
            write_frame(source,raw,16,metadata)
            self.assertEqual(pack_frames([source,source],target,2,1,crop=(1,1,5,4)),(8,3))
            packed,depth,actual_metadata=read_frame(target)
            self.assertEqual((depth,actual_metadata),(16,metadata))
            np.testing.assert_array_equal(packed[:,:4],raw[1:4,1:5])
            np.testing.assert_array_equal(packed[:,4:],raw[1:4,1:5])
            for crop in ((-1,0,2,2),(0,0,8,3),(2,2,2,3),(0.,0,2,2)):
                with self.assertRaises(ValueError):
                    pack_frames([source],target,1,1,crop=crop)

    def test_depth_alpha_filters_and_layout(self):
        def chunk(kind, data):
            return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)

        with packing_workspace() as folder:
            folder = Path(folder)
            for depth in (8, 16):
                for channels in (3, 4):
                    paths, expected = [], []
                    for filt in range(5):
                        values = np.random.default_rng(filt).integers(0, 2**depth, (3, 4, channels), dtype=np.uint16)
                        if channels == 4:
                            values[0, :, 3] = 0  # Preserve hidden RGB too, without unpremultiplication.
                        data = values.astype(">u2" if depth == 16 else np.uint8).view(np.uint8).reshape(3, -1)
                        bpp, payload = channels * (depth // 8), bytearray()
                        for y, row in enumerate(data):
                            payload.append(filt)
                            for x, value in enumerate(row):
                                a = int(row[x-bpp]) if x >= bpp else 0
                                b = int(data[y-1, x]) if y else 0
                                c = int(data[y-1, x-bpp]) if y and x >= bpp else 0
                                p = a + b - c
                                paeth = a if abs(p-a) <= abs(p-b) and abs(p-a) <= abs(p-c) else b if abs(p-b) <= abs(p-c) else c
                                predictor = (0, a, b, (a+b)//2, paeth)[filt]
                                payload.append((int(value) - predictor) & 255)
                        blob = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 4, 3, depth, 6 if channels == 4 else 2, 0, 0, 0))
                        blob += chunk(b"sRGB", b"\x00") + chunk(b"IDAT", zlib.compress(payload)) + chunk(b"IEND", b"")
                        path = folder / f"frame-{filt}.png"
                        path.write_bytes(blob)
                        paths.append(path)
                        if channels == 3:
                            values = np.concatenate((values, np.full((3, 4, 1), 2**depth-1, dtype=np.uint16)), axis=2)
                        expected.append(values)
                    target = folder / "sheet.png"
                    self.assertEqual(pack_frames(paths, target, 3, 2, 1), (14, 7))
                    packed, actual_depth = read_png(target)
                    self.assertEqual(actual_depth, depth)
                    for i, values in enumerate(expected):
                        x, y = (i % 3) * 5, (i // 3) * 4
                        np.testing.assert_array_equal(packed[y:y+3, x:x+4], values)
                    self.assertFalse(packed[3].any())
                    self.assertFalse(packed[4:7, 10:14].any())
                    self.assertIn(b"sRGB", target.read_bytes())
                    with self.assertRaises(ValueError):
                        pack_frames(paths, target, 1, 1)


if __name__ == "__main__":
    unittest.main()
