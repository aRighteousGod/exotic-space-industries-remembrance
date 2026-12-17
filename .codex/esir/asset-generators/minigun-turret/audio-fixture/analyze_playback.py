"""Match captured native playback to the sustain asset, excluding impact noise.

Reports normalized waveform correlation in the 200-1200 Hz texture band. Compare
against the same run's direct-playback control; this is not a comfort assessment.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import soundfile as sf


def band(samples):
    spectrum = np.fft.rfft(samples)
    frequency = np.fft.rfftfreq(len(samples), 1 / 12000)
    spectrum[(frequency < 200) | (frequency > 1200)] = 0
    return np.fft.irfft(spectrum, n=len(samples))


def analyze(evidence, reference):
    recording, rate = sf.read(evidence / "native-loopback.wav", always_2d=True)
    source, source_rate = sf.read(reference, always_2d=True)
    source = source.mean(axis=1)
    source = band(np.interp(np.arange(round(len(source) * 12000 / source_rate)) / 12000,
                            np.arange(len(source)) / source_rate, source))
    m = len(source)
    results = []
    for phase in json.loads((evidence / "phase-levels.json").read_text()):
        if phase["phase"] == "quiet":
            continue
        clip = recording[int(phase["start_seconds"] * rate):int(phase["end_seconds"] * rate)]
        clip = clip[:, np.argmax(np.mean(clip * clip, axis=0))]
        clip = band(np.interp(np.arange(round(len(clip) * 12000 / rate)) / 12000,
                              np.arange(len(clip)) / rate, clip))
        n = len(clip)
        assert n >= m, "Playback phase is shorter than the reference"
        size = 1 << ((n + m - 1).bit_length())
        correlation = np.fft.irfft(np.fft.rfft(clip, size) * np.fft.rfft(source[::-1], size), size)[m-1:n]
        energy = np.concatenate(([0], np.cumsum(clip * clip)))
        denominator = np.sqrt(np.maximum((energy[m:] - energy[:-m]) * np.dot(source, source), 1e-30))
        scores = correlation / denominator
        index = int(np.argmax(scores))
        results.append({"phase": phase["phase"], "sustain_correlation": float(scores[index]),
                        "offset_seconds": index / 12000, "rms_dbfs": phase["rms_dbfs"]})
    report = {"reference": str(reference), "band_hz": [200, 1200], "results": results,
              "human_listening_approval": False}
    (evidence / "sustain-match.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("evidence", type=Path)
    parser.add_argument("reference", type=Path)
    args = parser.parse_args()
    analyze(args.evidence, args.reference)
