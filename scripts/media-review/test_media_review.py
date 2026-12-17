"""Host-only timing, provenance, MP4 decoding, and persistence qualification."""
from fractions import Fraction
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw
import numpy as np

import media_review as app
from media_core import (comparison_alignment, extract_frames, load_source, pixel_change,
                        select_frames, timeline, validate_crop, verify_source, write_json)
from tooling import ROOT, locate_tools


def fixture_frames(directory, count=18):
    paths = []
    for i in range(count):
        image = Image.new('RGB', (160, 96), (25, 40, 60))
        draw = ImageDraw.Draw(image)
        draw.text((8, 8), f'FRAME {i:02d}', fill='white', font_size=20)
        # Binary frame identity survives chroma conversion, independently of text.
        for bit in range(5):
            draw.rectangle((bit * 28 + 4, 48, bit * 28 + 24, 70), fill='white' if i & (1 << bit) else 'black')
        if i >= 9:
            draw.rectangle((130, 78, 149, 87), fill=(240, 20, 20))
        path = directory / f'number-{i:03d}.png'
        image.save(path)
        paths.append(path)
    return paths


def encode_fixture(directory, tools, variable=False, fractional=False):
    from media_core import run_process
    path = directory / ('variable.mp4' if variable else 'fractional.mp4' if fractional else 'constant.mp4')
    rate = '30000/1001' if fractional else '30'
    args = [tools['ffmpeg'], '-nostdin', '-hide_banner', '-loglevel', 'error', '-framerate', rate,
            '-i', directory / 'number-%03d.png']
    if variable:
        args += ['-vf', r'setpts=if(lt(N\,9)\,N\,9+(N-9)*2)/(30*TB)', '-fps_mode', 'vfr', '-enc_time_base', '1/90000']
    args += ['-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv444p', '-bf', '3', '-g', '18', '-x264-params', 'b-adapt=0', path]
    run_process(args, timeout=60)
    return path


class CoreTests(unittest.TestCase):
    def test_native_holds_and_distinct_selectors(self):
        source = {'kind': 'native', 'fps': '60', 'frames': [
            {'index': 0, 'sample': 0, 'tick': 10, 'time': '0', 'duration': '1/30'},
            {'index': 1, 'sample': 1, 'tick': 12, 'time': '1/30', 'duration': '1/20'},
            {'index': 2, 'sample': 2, 'tick': 15, 'time': '1/12', 'duration': '1/30'}]}
        source['timeline'] = timeline(source)
        self.assertEqual(source['timeline']['input_indices'], [0, 0, 1, 1, 1, 2, 2])
        self.assertEqual(select_frames(source, {'timeline_frames': [4]}), [1])
        self.assertEqual(select_frames(source, {'times': ['1/15']}), [1])
        for invalid in ({'ticks': [13]}, {'samples': [True]}, {'indices': [-1]}, {'ticks': [12], 'samples': [1]}, {'times': ['7/60']}):
            with self.assertRaises(ValueError):
                select_frames(source, invalid)

    def test_crop_and_known_changed_region(self):
        a = Image.new('RGB', (20, 20), 'black')
        b = a.copy()
        ImageDraw.Draw(b).rectangle((4, 6, 7, 8), fill='white')
        stats, _ = pixel_change(a, b)
        self.assertEqual(stats['changed_bounds_in_view'], [4, 6, 8, 9])
        self.assertEqual(stats['changed_pixels_above_8'], 12)
        self.assertEqual(validate_crop([0, 0, 20, 20], [20, 20]), [0, 0, 20, 20])
        for crop in ([-1, 0, 20, 20], [0, 0, 21, 20], [0, 0, 0, 1], [True, 0, 2, 2]):
            with self.assertRaises(ValueError):
                validate_crop(crop, [20, 20])

    def test_explicit_sequence_holds(self):
        source = {'kind': 'sequence', 'fps': '60', 'frames': [
            {'index': 0, 'duration': '1/30'}, {'index': 1, 'duration': '1/20'}]}
        self.assertEqual(timeline(source)['input_indices'], [0, 0, 1, 1, 1])
        source['frames'][1]['duration'] = '1/24'
        with self.assertRaises(ValueError):
            timeline(source)

    def test_close_already_exited_viewer_preserves_session(self):
        from rv_bridge import close_viewer
        with tempfile.TemporaryDirectory() as tmp:
            session = Path(tmp) / 'session.rv'
            session.write_text('last saved session', encoding='utf-8')
            review = {'directory': tmp, 'viewer': {'pid': 123}}
            with patch('rv_bridge.is_running', return_value=False), patch('rv_bridge.control') as control:
                result = close_viewer(review, {})
            control.assert_not_called()
            self.assertTrue(result['already_closed'])
            self.assertTrue(result['session_exists'])
            self.assertIsNone(review['viewer'])
            self.assertEqual(session.read_text(encoding='utf-8'), 'last saved session')

    def test_offsets_unequal_lengths(self):
        a = {'timeline': {'duration': '10'}, 'frames': []}
        b = {'timeline': {'duration': '6'}, 'frames': []}
        alignment = comparison_alignment(a, b, ['1', '2'])
        self.assertEqual(alignment['overlap'], ['-1', '4'])
        self.assertEqual(alignment['source_coverage'], [['-1', '9'], ['-2', '4']])
        with self.assertRaises(ValueError):
            comparison_alignment(a, b)

    def test_sequence_unicode_hash_and_findings_roundtrip(self):
        with tempfile.TemporaryDirectory(prefix='esir media 日本語 ') as tmp:
            root = Path(tmp)
            source_dir = root / 'frames'
            source_dir.mkdir()
            paths = fixture_frames(source_dir, 3)
            manifest = root / 'sequence.json'
            write_json(manifest, {'fps': 30, 'frames': [{'path': str(p), 'sample': i} for i, p in enumerate(paths)]})
            source = load_source({'kind': 'sequence', 'path': str(manifest)}, root, {})
            verify_source(source)
            output = root / 'output' / 'review'
            output.parent.mkdir()
            def register(*args, **kwargs):
                args[1].mkdir()
                return {'id': 'test'}
            with patch.object(app, 'register', register):
                review = app.prepare({'sources': [{'kind': 'sequence', 'path': str(manifest)}], 'output': str(output)}, root, {'records': {}})
            request = {'finding': {'category': 'test', 'observation': 'Known frame label', 'reviewer': 'test',
                                   'selection': {'samples': [1]}, 'region': [0, 0, 20, 20]}}
            result = app.record_finding(review, request)
            request['finding'].update(id=result['finding']['id'], status='resolved')
            app.record_finding(app.load_review({'review': str(output)}), request)
            self.assertEqual(json.loads((output / 'findings.json').read_text())['findings'][0]['status'], 'resolved')
            before = (output / 'findings.json').read_bytes()
            with self.assertRaises(ValueError):
                app.record_finding(review, {**request, 'playback_observation': {'actually_viewed': False}})
            self.assertEqual(before, (output / 'findings.json').read_bytes())
            Image.new('RGB', (160, 96), 'red').save(paths[0])
            with self.assertRaises(ValueError):
                app.load_review({'review': str(output)})

    def test_plan_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = app.execute({'action': 'prepare', 'sources': [{'kind': 'video', 'path': 'missing.mp4'}]}, Path(tmp), True)
            self.assertFalse(result['writes'])
            self.assertEqual(list(Path(tmp).iterdir()), [])


class MP4Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tools = locate_tools()
        if 'ffmpeg' not in cls.tools or 'ffprobe' not in cls.tools:
            raise unittest.SkipTest('Install the pinned FFmpeg pair to run decoder qualification')

    def test_presented_frames_fractional_rate_b_frames_and_vfr(self):
        with tempfile.TemporaryDirectory(prefix='esir MP4 日本語 ') as tmp:
            directory = Path(tmp)
            originals = fixture_frames(directory)
            for variable, fractional in ((False, False), (False, True), (True, False)):
                with self.subTest(variable=variable, fractional=fractional):
                    movie = encode_fixture(directory, self.tools, variable, fractional)
                    source = load_source({'kind': 'video', 'path': str(movie)}, ROOT, self.tools)
                    self.assertEqual(len(source['frames']), 18)
                    self.assertEqual(source['variable_rate'], variable)
                    self.assertEqual(source['dimensions'], [160, 96])
                    self.assertEqual(source['pixel_format'], 'yuv444p')
                    self.assertIn('B', [f['picture_type'] for f in source['frames']])
                    if fractional:
                        self.assertEqual(Fraction(source['frames'][1]['time']), Fraction(1001, 30000))
                    indices = [17, 0, 9, 8, 1]
                    # Decoder batches must sort indices, even when requests seek backwards.
                    paths = extract_frames(source, sorted(indices), directory / movie.stem, self.tools['ffmpeg'])
                    for index in indices:
                        with Image.open(paths[index]) as image:
                            for bit in range(5):
                                self.assertEqual(image.getpixel((bit * 28 + 12, 60))[0] > 128, bool(index & (1 << bit)))
                            self.assertEqual(image.crop((130, 78, 150, 88)).size, (20, 10))
                    self.assertEqual(select_frames(source, {'times': [source['frames'][9]['time']]}), [9])
                    self.assertNotIn('tick', source['frames'][0])
                    paths[0].write_bytes(b'corrupt')
                    with self.assertRaises(ValueError):
                        extract_frames(source, [0], directory / movie.stem, self.tools['ffmpeg'])

    def test_missing_and_corrupt_media(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'missing.mp4'
            with self.assertRaises(FileNotFoundError):
                load_source({'path': str(path)}, ROOT, self.tools)
            path.write_bytes(b'not a movie')
            with self.assertRaises(RuntimeError):
                load_source({'path': str(path)}, ROOT, self.tools)


class RetainedQualification(unittest.TestCase):
    def test_all_native_captures_and_sample_48(self):
        run = '7e07b5ef5fba41dd979e81639da8e127'
        if not (ROOT / '.factorio-qc/managed' / run / 'evidence.zip').exists():
            self.skipTest('Retained native run unavailable on this checkout')
        source = load_source({'kind': 'native', 'run': run}, ROOT, {})
        self.assertEqual(len(source['frames']), 264)
        gaps = [b['tick'] - a['tick'] for a, b in zip(source['frames'], source['frames'][1:])]
        self.assertEqual((gaps.count(2), gaps.count(3)), (96, 167))
        self.assertEqual(source['frames'][48]['tick'], 12529)
        self.assertEqual(select_frames(source, {'timeline_frames': [97]}), [48])
        self.assertEqual(source['timeline']['last_frame'], 695)
        self.assertEqual(Fraction(source['timeline']['duration']), Fraction(695, 60))
        self.assertEqual(source['timeline']['input_indices'][-2:], [263, 263])
        self.assertEqual(source['native']['first_impact_tick'], 12493)
        alignment = comparison_alignment(source, source)
        self.assertEqual(alignment['method'], 'native-first-impact')
        self.assertEqual(alignment['offsets'], ['1', '1'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
