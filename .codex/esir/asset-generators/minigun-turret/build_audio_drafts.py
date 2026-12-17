"""Reproducible audio review drafts; never writes into shipping mod folders.

Requires NumPy and imageio-ffmpeg. The remaster derives from the existing asset
and retains its provenance. The reimagined recording is deterministic synthesis,
not a field recording or neural sound-generation result. No external samples.
"""
import argparse
import hashlib
import html
import json
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np

RATE = 48000
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / "exotic-space-industries-remembrance-graphics-3/sounds/gatling-turret-firing.ogg"


def decode(path):
    result = subprocess.run([FFMPEG, "-v", "error", "-i", str(path), "-ar", str(RATE),
                             "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(result.stdout, dtype="<f4").astype(float)


def encode(path, samples, codec):
    subprocess.run([FFMPEG, "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE),
                    "-ac", "1", "-i", "-", *codec, str(path)],
                   input=samples.astype("<f4").tobytes(), capture_output=True, check=True)


def fade(samples, attack=0.001, release=0.025):
    samples = samples.copy()
    a, r = int(RATE * attack), int(RATE * release)
    samples[:a] *= np.sin(np.linspace(0, np.pi / 2, a)) ** 2
    samples[-r:] *= np.cos(np.linspace(0, np.pi / 2, r)) ** 2
    return samples


def peak_master(samples, db=-3):
    samples = samples - samples.mean()
    return fade(samples) * (10 ** (db / 20) / max(np.max(np.abs(samples)), 1e-12))


def band_noise(rng, count, low, high):
    # Smooth spectral slopes avoid brick-wall ringing in mechanical transients.
    f = np.fft.rfftfreq(count, 1 / RATE)
    response = (1 - np.exp(-(f / low) ** 4)) * np.exp(-(f / high) ** 4)
    x = np.fft.irfft(np.fft.rfft(rng.standard_normal(count)) * response, n=count)
    return x / max(np.sqrt(np.mean(x * x)), 1e-12)


def remaster(original):
    # Conservative broad EQ only; no fake bandwidth reconstruction or exciter.
    n = len(original)
    f = np.fft.rfftfreq(n, 1 / RATE)
    db = (1.8 * np.exp(-0.5 * (np.log2(np.maximum(f, 1) / 155) / 0.9) ** 2)
          - 2.2 * np.exp(-0.5 * (np.log2(np.maximum(f, 1) / 2800) / 0.8) ** 2))
    response = (1 - np.exp(-(f / 32) ** 4)) * 10 ** (db / 20)
    return peak_master(np.fft.irfft(np.fft.rfft(original - original.mean()) * response, n=n))


def cannon_shot(rng):
    t = np.arange(int(0.29 * RATE)) / RATE
    n = len(t)
    # Broadband muzzle crack, weight in the pressure tail, short steel resonances.
    crack = band_noise(rng, n, 850, 15000) * np.exp(-t / 0.006) * 0.40
    body = band_noise(rng, n, 65, 680) * np.exp(-t / 0.038) * 0.55
    blast = band_noise(rng, n, 220, 6500) * np.exp(-t / 0.020) * 0.28
    thump = np.sin(2 * np.pi * (83 * t + 2.0 * (1 - np.exp(-t / 0.018)))) * np.exp(-t / 0.040) * 0.30
    steel = sum(np.sin(2 * np.pi * hz * t + rng.uniform(0, 6.28)) * np.exp(-t / decay) * amp
                for hz, decay, amp in [(970, .018, .065), (1630, .012, .045), (3290, .008, .025)])
    return fade(crack + body + blast + thump + steel, .00015, .035)


def reimagined():
    rng = np.random.default_rng(20261111)
    active = .74
    length = 1.06
    result = np.zeros(int(length * RATE))
    # Audible rotary cadence is a sound-design choice, not the gameplay shot rate.
    for index, start in enumerate(np.arange(0, active, 1 / 62)):
        shot = cannon_shot(rng) * rng.uniform(.86, 1.0)
        offset = int((start + (0 if index == 0 else rng.uniform(-.0006, .0006))) * RATE)
        count = min(len(shot), len(result) - offset)
        result[offset:offset + count] += shot[:count]
    t = np.arange(len(result)) / RATE
    gate = np.minimum(t / .015, 1) * np.exp(-np.maximum(t - active, 0) / .045)
    rotor = (np.sin(2 * np.pi * 186 * t) * .035 + np.sin(2 * np.pi * 372 * t) * .014)
    mechanism = band_noise(rng, len(result), 1100, 11000) * (.5 + .5 * np.sin(2 * np.pi * 62 * t)) ** 6 * .065
    result += (rotor + mechanism) * gate
    # Restrained soft saturation binds the layers without hard clipping.
    result = np.tanh(result * .85)
    return peak_master(result)


def metrics(path):
    x = decode(path)
    assert len(x) and np.all(np.isfinite(x)), path
    peak = float(np.max(np.abs(x)))
    assert peak < 1, f"Decoded clipping: {path}"
    return {"file": path.name, "bytes": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "duration_seconds": round(len(x) / RATE, 6), "sample_rate": RATE,
            "channels": 1, "peak_dbfs": round(20 * np.log10(peak), 3),
            "rms_dbfs": round(20 * np.log10(np.sqrt(np.mean(x * x))), 3),
            "endpoint_amplitude": [float(x[0]), float(x[-1])]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    out = parser.parse_args().output.resolve()
    assert out.is_relative_to(ROOT / "output"), "Draft output must stay under output/"
    out.mkdir(parents=True, exist_ok=True)
    original = decode(SOURCE)
    tracks = {"original-remaster": remaster(original), "reimagined-heavy-rotary": reimagined()}
    report = {"source": str(SOURCE.relative_to(ROOT)),
              "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              "method": {"original-remaster": "Original-derived EQ, DC removal, endpoint fades and peak headroom; no recovered bandwidth.",
                         "reimagined-heavy-rotary": "Seeded procedural synthesis, 62 Hz audible cadence, no borrowed samples."},
              "engine_listening_test": False, "human_listening_review": "pending", "outputs": []}
    for name, x in tracks.items():
        for suffix, codec in [(".wav", ["-c:a", "pcm_s24le"]), (".ogg", ["-c:a", "libvorbis", "-q:a", "8"])]:
            path = out / (name + suffix)
            encode(path, x, codec)
            report["outputs"].append(metrics(path))
    # RMS-matched original/remaster/reimagined: same gain target, not LUFS matching.
    clips = [original, *tracks.values()]
    matched = [fade(x * (10 ** (-20 / 20) / np.sqrt(np.mean(x * x)))) for x in clips]
    comparison = np.concatenate([np.concatenate([x, np.zeros(int(.65 * RATE))]) for x in matched])
    comparison_path = out / "comparison-original-remaster-reimagined.wav"
    encode(comparison_path, comparison, ["-c:a", "pcm_s24le"])
    report["outputs"].append(metrics(comparison_path))
    (out / "audio-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    cards = "".join(f'<section><h2>{html.escape(title)}</h2><audio controls preload="metadata" src="{file}"></audio></section>'
                    for title, file in [("1. Original remaster", "original-remaster.wav"),
                                        ("2. Reimagined heavy rotary cannon", "reimagined-heavy-rotary.wav"),
                                        ("3. RMS-matched comparison: original, remaster, reimagined", comparison_path.name)])
    (out / "listen.html").write_text('<!doctype html><html lang="en"><meta charset="utf-8"><title>Minigun audio drafts</title>'
        '<style>body{max-width:850px;margin:50px auto;background:#15181a;color:#eee;font:18px system-ui;padding:24px}section{padding:20px;background:#24292c;margin:20px 0}audio{width:100%}h2{font-size:20px}p{line-height:1.5}</style>'
        '<h1>Minigun firing sound drafts</h1><p>48 kHz mono. WAV masters are 24-bit PCM; OGG drafts use Vorbis quality 8. Start at a comfortable playback volume.</p>'
        + cards + '<p>The remaster retains the original recording and its bandwidth limit. The reimagined draft uses original procedural synthesis. Comparison clips are whole-clip RMS matched to -20 dBFS, not perceptually loudness matched. These are audition drafts; engine playback and aggregation have not been tested.</p></html>', encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
