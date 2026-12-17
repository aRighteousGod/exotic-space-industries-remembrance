"""Deterministic, original bass-heavy cyclic firing assets for private audition.

The two candidates share a periodic body, differing only in 60 Hz modulation.
No vanilla waveform is sampled. Preparing/folding sounds remain engine-owned.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from build_audio_v2 import RATE, encode, metrics, noise, spectrum


def rms(x):
    return float(np.sqrt(np.mean(x * x)))


def join_metrics(left, right):
    """Compare a join's step with ordinary adjacent samples, not with silence."""
    steps = np.abs(np.diff(np.concatenate([left[-4410:], right[:4410]]), axis=0))
    jump = float(np.max(np.abs(right[0] - left[-1])))
    ordinary = float(np.quantile(steps, .999))
    return {"step": jump, "ordinary_step_p999": ordinary,
            "relative_to_p999": jump / max(ordinary, 1e-12)}


def decoded_asset(path, expected):
    # libsndfile honors Vorbis granules on short clips; FFmpeg's output can
    # contain final-block padding or omit 128 samples. Do not trim or pad tests.
    import soundfile
    x, rate = soundfile.read(path, dtype="float64", always_2d=True)
    assert rate == RATE and x.shape[1] == 2
    assert len(x) == expected, (path, len(x), expected)
    assert np.isfinite(x).all() and np.max(np.abs(x)) < 1
    return x


def build(out):
    import soundfile
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    n = RATE * 2
    t = np.arange(n) / RATE
    rng = np.random.default_rng(202611140)
    # FFT-shaped noise and integer cycles over two seconds give periodic textures.
    body = noise(rng, n, 32, 330) * .7
    body += .48 * np.sin(2 * np.pi * 58 * t) + .2 * np.sin(2 * np.pi * 116 * t)
    body += .07 * noise(rng, n, 100, 850)
    side = noise(rng, n, 55, 550) * .045
    pulse = (.5 + .5 * np.cos(2 * np.pi * 60 * t)) ** 2
    signals = {}
    for name, depth in [("smooth", .15), ("rotary", .65)]:
        core = np.tanh(body * (1 - depth + depth * pulse))
        x = np.column_stack([core + side, core - side])
        f = np.fft.rfftfreq(n, 1 / RATE)
        curve = (1 - np.exp(-(f / 28) ** 4)) * np.exp(-(f / 1250) ** 4)
        x = np.fft.irfft(np.fft.rfft(x, axis=0) * curve[:, None], n=n, axis=0)
        x -= x.mean(axis=0)
        signals[name] = x / rms(x)
    # A common gain preserves equal RMS while the more peaky candidate sets headroom.
    gain = 10 ** (-3 / 20) / max(float(np.max(np.abs(x))) for x in signals.values())
    report = {"revision": "cyclic-bass-20261114", "sample_rate": RATE, "channels": 2,
              "vorbis_nominal_bitrate": 160000, "loop_seconds": 2,
              "begin_seconds": .06, "end_seconds": .12,
              "method": "Original periodic synthesis; shared body; 60 Hz modulation depths .15/.65",
              "decoder": {"soundfile": soundfile.__version__, "libsndfile": soundfile.__libsndfile_version__},
              "auditory_quality": "Native audio-enabled listening required", "candidates": {}}
    decoded_middles = []
    for name, x in signals.items():
        x *= gain
        begin = x[-int(.06 * RATE):].copy()
        begin *= np.sin(np.linspace(0, np.pi / 2, len(begin)))[:, None] ** 2
        end = x[:int(.12 * RATE)].copy()
        end *= np.cos(np.linspace(0, np.pi / 2, len(end)))[:, None] ** 2
        assets = {}
        decoded = {}
        for stage, samples in [("begin", begin), ("middle", x), ("end", end)]:
            for ext, codec in [("wav", ["-c:a", "pcm_s24le"]),
                               ("ogg", ["-c:a", "libvorbis", "-b:a", "160k"])]:
                path = out / f"cyclic-{name}-{stage}.{ext}"
                encode(path, samples, codec)
                assets[path.name] = metrics(path)
                if ext == "ogg":
                    decoded[stage] = decoded_asset(path, len(samples))
                    assets[path.name]["duration"] = len(samples) / RATE
                    assets[path.name]["rms_dbfs"] = float(20 * np.log10(rms(decoded[stage])))
                    assets[path.name]["peak_dbfs"] = float(20 * np.log10(np.max(np.abs(decoded[stage]))))
                    assets[path.name].update(spectrum(decoded[stage]))
        middle = decoded["middle"]
        joins = {"begin_middle": join_metrics(decoded["begin"], middle),
                 "middle_middle": join_metrics(middle, middle),
                 "middle_end": join_metrics(middle, decoded["end"])}
        assert all(row["relative_to_p999"] < 2 for row in joins.values()), joins
        mono_ratio = rms(middle.mean(axis=1)) / rms(middle)
        assert mono_ratio > .95, mono_ratio
        # Retain a decoded three-cycle assembly for offline boundary review only.
        preview = np.concatenate([decoded["begin"], middle, middle, middle, decoded["end"]])
        encode(out / f"cyclic-{name}-join-review.wav", preview, ["-c:a", "pcm_s24le"])
        windows = middle.reshape(200, 441, 2)
        window_rms = np.sqrt(np.mean(windows * windows, axis=(1, 2)))
        report["candidates"][name] = {"assets": assets, "joins": joins,
            "mono_rms_ratio": mono_ratio, "minimum_10ms_rms_dbfs": float(20 * np.log10(window_rms.min()))}
        decoded_middles.append(rms(middle))
    mismatch = abs(float(20 * np.log10(decoded_middles[0] / decoded_middles[1])))
    assert mismatch <= .5, mismatch
    report["decoded_middle_rms_difference_db"] = mismatch
    (out / "audio-cyclic-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    print(json.dumps(build(parser.parse_args().output), indent=2))
