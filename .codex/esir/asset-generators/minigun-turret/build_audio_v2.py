"""Four stereo cannon reports for native attack triggering, matching vanilla format.

Original synthesis, not neural generation or a real weapon recording. Vanilla
files supply duration/level references only; no vanilla waveform is mixed in.
"""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
RATE = 44100
FF = imageio_ffmpeg.get_ffmpeg_exe()


def decode(path):
    result = subprocess.run([FF, "-v", "error", "-i", str(path), "-ar", str(RATE),
                             "-ac", "2", "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(result.stdout, dtype="<f4").reshape(-1, 2).astype(float)


def noise(rng, count, low, high):
    f = np.fft.rfftfreq(count, 1 / RATE)
    curve = (1 - np.exp(-(f / low) ** 4)) * np.exp(-(f / high) ** 4)
    x = np.fft.irfft(np.fft.rfft(rng.standard_normal(count)) * curve, n=count)
    return x / np.sqrt(np.mean(x * x))


def synth(index, reference):
    rng = np.random.default_rng(202611110 + index)
    n = len(reference)
    t = np.arange(n) / RATE
    # Bass revision: broad pressure and low engine-like rasp, with no bright
    # muzzle-crack layer. Native 60 Hz triggering supplies the rotary "brrrt".
    # Give the first few milliseconds low-frequency weight too: aggregation can
    # replace older voices before their long tails become audible.
    pitch = rng.uniform(.975, 1.025)
    body = noise(rng, n, 32, 330) * np.exp(-t / .105) * .85
    growl = noise(rng, n, 100, 880) * np.exp(-t / .055) * .16
    pressure = (np.sin(2 * np.pi * (58 * pitch * t + .28 * (1 - np.exp(-t / .035)))) * .65
                + np.sin(2 * np.pi * 116 * pitch * t) * .22) * np.exp(-t / .095)
    mechanism = sum(np.sin(2 * np.pi * hz * pitch * t) * np.exp(-t / decay) * amp
                    for hz, decay, amp in [(175, .065, .10), (290, .045, .055), (470, .025, .02)])
    core = np.tanh((body + growl + pressure + mechanism) * 1.35)
    # Small decorrelated early reflections give real stereo information without
    # hard-panning a positional weapon. The report stays centered and mono-safe.
    stereo = np.column_stack([core, core])
    for channel in range(2):
        tail = noise(rng, n, 45, 650) * np.exp(-t / .20) * (1 - np.exp(-t / .008)) * .09
        for delay, gain in [(.011 + channel * .002, .11), (.027 - channel * .003, .065), (.051, .03)]:
            offset = int(delay * RATE)
            tail[offset:] += core[:-offset] * gain
        stereo[:, channel] += tail
    # Saturation creates upper harmonics. Remove those deliberately rather than
    # letting them undo the darker sound direction at repeated firing rates.
    f = np.fft.rfftfreq(n, 1 / RATE)
    curve = (1 - np.exp(-(f / 28) ** 4)) * np.exp(-(f / 1250) ** 4)
    stereo = np.fft.irfft(np.fft.rfft(stereo, axis=0) * curve[:, None], n=n, axis=0)
    stereo -= stereo.mean(axis=0)
    attack = int(.0025 * RATE)
    stereo[:attack] *= np.sin(np.linspace(0, np.pi / 2, attack))[:, None] ** 2
    stereo[-int(.08 * RATE):] *= np.linspace(1, 0, int(.08 * RATE))[:, None] ** 2
    target = np.sqrt(np.mean(reference * reference))
    stereo *= target / np.sqrt(np.mean(stereo * stereo))
    ceiling = 10 ** (-3 / 20)
    if np.max(np.abs(stereo)) > ceiling:
        stereo *= ceiling / np.max(np.abs(stereo))
    return stereo


def encode(path, x, codec):
    subprocess.run([FF, "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-",
                    *codec, str(path)], input=x.astype("<f4").tobytes(), capture_output=True, check=True)


def metrics(path):
    x = decode(path)
    assert np.isfinite(x).all() and np.max(np.abs(x)) < 1, path
    metadata = subprocess.run([FF, "-hide_banner", "-i", str(path)], capture_output=True, text=True).stderr
    stream = next(line.strip() for line in metadata.splitlines() if "Audio:" in line)
    assert "44100 Hz, stereo" in stream, stream
    if path.suffix == ".ogg":
        assert "160 kb/s" in stream, stream
    return {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "stream": stream,
            "duration": len(x) / RATE, "peak_dbfs": float(20 * np.log10(np.max(np.abs(x)))),
            "rms_dbfs": float(20 * np.log10(np.sqrt(np.mean(x * x)))),
            "stereo_correlation": float(np.corrcoef(x.T)[0, 1]), **spectrum(x)}


def spectrum(x):
    """Channel-summed spectral energy; measures tone independently of gain."""
    power = np.sum(np.abs(np.fft.rfft(x, axis=0)) ** 2, axis=1)
    f = np.fft.rfftfreq(len(x), 1 / RATE)
    total = max(float(power.sum()), 1e-20)
    return {"spectral_centroid_hz": float(np.sum(f * power) / total),
            "energy_20_350_hz_percent": float(power[(f >= 20) & (f <= 350)].sum() / total * 100),
            "energy_above_2000_hz_percent": float(power[f > 2000].sum() / total * 100)}


def build(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    profile = json.loads((ROOT / ".codex/esir/factorio-development.json").read_text())
    engine = ROOT / profile["engine_path"]
    base = engine.parents[2] / "data/base/sound/fight"
    report = {"method": "Bass-heavy procedural cannon reports; no external weapon recordings or sampled vanilla audio",
              "revision": "deep-bass-20261111", "direction": "Original minigun weight; A-10-inspired rotary growl, not an authentic recording",
              "sample_rate": RATE,
              "channels": 2, "vorbis_nominal_bitrate": 160000, "variants": [], "reference": [],
              "auditory_quality": "Pending listening review; matching technical format is not proof of perceived parity"}
    for i in range(1, 5):
        path = base / f"gun-turret-gunshot-{i}.ogg"
        ref = decode(path)
        x = synth(i, ref)
        report["reference"].append(metrics(path))
        for ext, codec in [("wav", ["-c:a", "pcm_s24le"]), ("ogg", ["-c:a", "libvorbis", "-b:a", "160k"])]:
            target = out / f"reimagined-{i}.{ext}"
            encode(target, x, codec)
            report["variants"].append(metrics(target))
    (out / "audio-v2-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    print(json.dumps(build(parser.parse_args().output), indent=2))
