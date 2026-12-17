"""Deterministic geothermal ambience sources; no sampled third-party audio.

Output stays in the requested staging folder. Promotion is a separate asset step.
Loops use circular band-limited noise and integer-period oscillators. Reports
record peak/RMS and the wrap discontinuity; those are not listening acceptance.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import wave

import imageio_ffmpeg
import numpy as np

RATE = 48000
RNG = np.random.Generator(np.random.PCG64(741926))


def band_noise(length, lower, upper):
    spectrum = np.fft.rfft(RNG.standard_normal(length))
    frequency = np.fft.rfftfreq(length, 1 / RATE)
    weight = np.exp(-((frequency - (lower + upper) / 2) / ((upper - lower) / 2)) ** 4)
    weight[frequency < 12] = 0
    signal = np.fft.irfft(spectrum * weight, n=length)
    return signal / max(1e-12, np.sqrt(np.mean(signal * signal)))


def build(name):
    duration = {"geological-rumble": 5, "mantle-pulse": 6, "mantle-collapse": 1.2}[name]
    t = np.arange(round(RATE * duration)) / RATE
    if name == "geological-rumble":
        envelope = 0.65 + 0.2 * np.sin(2 * np.pi * t / duration) + 0.15 * np.cos(4 * np.pi * t / duration)
        signal = envelope * (0.55 * band_noise(len(t), 24, 110) + 0.2 * np.sin(2 * np.pi * 38.4 * t))
        signal += 0.025 * band_noise(len(t), 180, 520)
    elif name == "mantle-pulse":
        phase = (t % 2) / 2
        pulse = np.exp(-((phase - 0.18) / 0.065) ** 2) + 0.45 * np.exp(-((phase - 0.38) / 0.08) ** 2)
        signal = (0.12 + pulse) * (0.42 * np.sin(2 * np.pi * 63 * t) + 0.20 * band_noise(len(t), 30, 170))
        signal += pulse * 0.08 * band_noise(len(t), 250, 700)
    else:
        envelope = np.minimum(1, t / 0.015) * np.exp(-4 * t) * np.minimum(1, (duration - t) / 0.06)
        signal = envelope * (0.55 * band_noise(len(t), 40, 360) + 0.18 * band_noise(len(t), 600, 2200))
        signal += envelope * 0.18 * np.sin(2 * np.pi * (140 * t - 35 * t * t))
    signal *= 0.07 / max(1e-12, np.sqrt(np.mean(signal * signal)))
    signal *= min(1, 0.30 / max(abs(signal)))
    return signal


def build_revised(name):
    """R2: audible geological texture and a dense, yielding organic collapse.

    Preserve the legacy builder for replay. Pulse is deliberately excluded: its
    existing Ogg is retained byte-for-byte by the staged review, not regenerated.
    """
    global RNG
    RNG = np.random.Generator(np.random.PCG64({
        "geological-rumble": 741927, "mantle-collapse": 741928,
    }[name]))
    duration = 5 if name == "geological-rumble" else 1.2
    t = np.arange(round(RATE * duration)) / RATE
    if name == "geological-rumble":
        # Every oscillator/envelope completes whole periods in the five-second
        # loop. Audible low-mid grain supports the bass on smaller speakers.
        swell = .78 + .14 * np.sin(2*np.pi*t/duration) + .08 * np.cos(4*np.pi*t/duration)
        grain = .82 + .12 * np.sin(6*np.pi*t/duration + .4)
        signal = swell * (.48 * band_noise(len(t), 32, 115)
                          + .45 * band_noise(len(t), 110, 330))
        signal += grain * (.17 * band_noise(len(t), 300, 780)
                           + .045 * band_noise(len(t), 650, 1350))
        signal += swell * (.12*np.sin(2*np.pi*52*t)
                            + .08*np.sin(2*np.pi*104*t + .3)
                            + .05*np.sin(2*np.pi*156*t + 1.1))
        target_rms = .100
    else:
        # A pressure collapse has mass followed by yielding tissue and draining
        # pockets. Avoid the old single bright, dry, rapidly decaying noise hit.
        body = (1-np.exp(-t/.022)) * np.exp(-t/0.27)
        pressure_phase = 2*np.pi*(45*t + 50*.10*(1-np.exp(-t/.10)))
        signal = body * (.70*np.sin(pressure_phase)
                         + .38*band_noise(len(t), 35, 180))
        tear = (1-np.exp(-t/.045)) * np.exp(-t/.36)
        signal += tear * .32*band_noise(len(t), 150, 650)
        for onset, frequency, weight in ((.035,240,.34),(.09,190,.28),
                                          (.17,280,.23),(.29,180,.18),(.46,145,.12)):
            age = np.maximum(0, t-onset)
            pocket = (t >= onset)*(1-np.exp(-age/.009))*np.exp(-age/.085)
            phase = 2*np.pi*(65*age + (frequency-65)*.035*(1-np.exp(-age/.035)))
            signal += weight*pocket*(np.sin(phase) + .25*np.sin(phase*1.53))
        draining = (1-np.exp(-t/.12))*np.exp(-t/.42)
        signal += draining*.11*band_noise(len(t), 240, 1050)
        signal *= np.minimum(1, (duration-t)/.10)
        target_rms = .070
    signal -= np.mean(signal)
    # Gentle saturation reduces crest factor without raising the native volume.
    signal = np.tanh(signal / max(1e-12, np.sqrt(np.mean(signal*signal))) * .72)
    signal *= target_rms / max(1e-12, np.sqrt(np.mean(signal*signal)))
    signal *= min(1, .30 / np.max(np.abs(signal)))
    if name == "mantle-collapse":
        signal *= np.minimum(1, t/.004)*np.minimum(1, (duration-t)/.012)
    return signal


def build_rumble_r3():
    """Uneven pressure surges and evolving growl; retain a periodic five-second loop."""
    global RNG
    RNG = np.random.Generator(np.random.PCG64(741929))
    duration = 5
    t = np.arange(RATE*duration)/RATE
    def swell(center, width):
        distance = (t-center+duration/2) % duration-duration/2
        return np.exp(-.5*(distance/width)**2)
    pressure = .24 + .85*swell(.55,.28) + .68*swell(2.05,.43) + 1.05*swell(3.85,.40)
    coarse = .10 + .65*swell(1.95,.40) + .45*swell(4.05,.30)
    low = .52 + .32*swell(.55,.45) + .40*swell(3.80,.55)
    # Integrated periodic frequency modulation: 52 Hz center, with differently
    # paced excursions. Its 260 complete carrier cycles keep the loop continuous.
    phase = 2*np.pi*52*t - 90*np.cos(2*np.pi*t/duration+.4) - 22.5*np.cos(4*np.pi*t/duration-1)
    growl = .24*np.sin(phase) + .15*np.sin(2*phase+.3) + .08*np.sin(3*phase+1.1)
    strain = .70 + .30*np.sin(2*np.pi*8.2*t + .4*np.sin(2*np.pi*t/duration))
    core = low*band_noise(len(t),28,115) + .38*band_noise(len(t),100,300)
    core += coarse*strain*band_noise(len(t),220,850) + growl
    # Shape density before the broad pressure envelope so saturation does not
    # flatten the second-to-second contrast that the listener explicitly wanted.
    signal = np.tanh(core*.85)*pressure
    signal -= np.mean(signal)
    signal *= .100/np.sqrt(np.mean(signal*signal))
    signal *= min(1,.30/np.max(np.abs(signal)))
    return signal


def build_rumble_r4():
    """Broad, irregular earth pressure without pitched carriers or rhythmic gating."""
    global RNG
    RNG = np.random.Generator(np.random.PCG64(741930))
    duration = 5
    t = np.arange(RATE*duration)/RATE
    def contour(values):
        # Smooth periodic interpolation gives distinct, uneven pressure changes
        # without a regular tremolo, repeated knocks or a rising wheel pitch.
        position=t/duration*len(values)
        index=np.floor(position).astype(int)
        blend=position-index
        blend=blend*blend*(3-2*blend)
        values=np.asarray(values)
        return values[index]*(1-blend)+values[(index+1)%len(values)]*blend
    pressure=contour((.48,.76,1.14,.84,.48,.62,.92,1.30,.88,.58))
    earth=contour((.85,1.0,.88,.62,.78,1.12,.94,.72,.88,1.02))
    texture=contour((.10,.20,.46,.30,.12,.24,.42,.20,.08,.15))
    core=.56*earth*band_noise(len(t),25,135)+.48*band_noise(len(t),95,330)
    core+=texture*band_noise(len(t),240,900)
    signal=np.tanh(core*.75)*pressure
    signal-=np.mean(signal)
    signal*=.100/np.sqrt(np.mean(signal*signal))
    signal*=min(1,.30/np.max(np.abs(signal)))
    return signal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--revision", choices=("legacy", "r2", "r3", "r4"), default="legacy")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    reports = []
    names = {"legacy": ("geological-rumble", "mantle-pulse", "mantle-collapse"),
             "r2": ("geological-rumble", "mantle-collapse"),
             "r3": ("geological-rumble",), "r4": ("geological-rumble",)}[args.revision]
    for name in names:
        signal = (build(name) if args.revision == "legacy" else
                  build_revised(name) if args.revision == "r2" else
                  build_rumble_r3() if args.revision == "r3" else build_rumble_r4())
        wav = args.output / (name + ".wav")
        ogg = args.output / (name + ".ogg")
        pcm = np.rint(signal * 32767).astype("<i2")
        with wave.open(str(wav), "wb") as stream:
            stream.setnchannels(1);stream.setsampwidth(2);stream.setframerate(RATE);stream.writeframes(pcm.tobytes())
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-nostdin", "-y", "-i", str(wav),
                        "-c:a", "libvorbis", "-q:a", "4", str(ogg)], check=True)
        reports.append({"name": name, "seconds": len(signal) / RATE, "sample_rate": RATE,
                        "peak": float(max(abs(signal))), "rms": float(np.sqrt(np.mean(signal * signal))),
                        "wrap_step": float(abs(signal[0] - signal[-1])),
                        "sha256": hashlib.sha256(ogg.read_bytes()).hexdigest(), "ogg_bytes": ogg.stat().st_size})
    (args.output / "sound-manifest.json").write_text(json.dumps({"seed": 741926 if args.revision == "legacy" else None,
        "revision": args.revision, "seeds": {"legacy": {},
            "r2": {"geological-rumble": 741927, "mantle-collapse": 741928},
            "r3": {"geological-rumble": 741929}, "r4": {"geological-rumble": 741930}}[args.revision],
        "generator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "numpy": np.__version__,
        "source": "procedural synthesis; no third-party recordings", "listening_review": "pending", "sounds": reports}, indent=2) + "\n")
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
