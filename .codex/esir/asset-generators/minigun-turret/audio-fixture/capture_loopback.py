"""Capture default Windows playback (never microphone) for private native review.

Requires PyAudioWPatch and numpy. Other applications sharing the output device
can contaminate a capture; these measurements do not constitute human approval.
"""
import argparse
import json
import time
import wave
from pathlib import Path

import numpy as np
import pyaudiowpatch as pa


def capture(path, seconds):
    chunks = []
    with pa.PyAudio() as audio:
        device = audio.get_default_wasapi_loopback()
        assert device["isLoopbackDevice"], "Playback loopback required; microphone forbidden"
        rate = int(device["defaultSampleRate"])
        channels = int(device["maxInputChannels"])

        def receive(data, frames, timing, status):
            chunks.append(data)
            return None, pa.paContinue

        started_at = time.time()
        with audio.open(format=pa.paInt16, channels=channels, rate=rate,
                        input=True, input_device_index=device["index"], stream_callback=receive):
            print(json.dumps({"recording": str(path), "seconds": seconds, "device": device["name"]}), flush=True)
            time.sleep(seconds)
    raw = b"".join(chunks)
    with wave.open(str(path), "wb") as output:
        output.setnchannels(channels);output.setsampwidth(2);output.setframerate(rate);output.writeframes(raw)
    x = np.frombuffer(raw, dtype="<i2").reshape(-1, channels).astype(float) / 32768
    mono = x.mean(axis=1)
    size = rate // 10
    windows = mono[:len(mono) // size * size].reshape(-1, size)
    levels = 20 * np.log10(np.maximum(np.sqrt(np.mean(windows * windows, axis=1)), 1e-10))
    report = {"device": device["name"], "sample_rate": rate, "channels": channels,"started_at":started_at,
              "seconds": len(x) / rate, "peak_dbfs": float(20 * np.log10(max(np.max(np.abs(x)), 1e-10))),
              "rms_dbfs_100ms": levels.tolist(), "human_listening_approval": False}
    path.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"file": str(path), "duration": report["seconds"], "peak_dbfs": report["peak_dbfs"]}))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seconds", type=float, default=12)
    args = parser.parse_args()
    assert 0 < args.seconds <= 45
    capture(args.output, args.seconds)
