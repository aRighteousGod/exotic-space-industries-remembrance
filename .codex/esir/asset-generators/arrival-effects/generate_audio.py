"""Original deterministic synthesis. No samples, network, credentials or paid services."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import wave
import numpy as np
import imageio_ffmpeg

SPEC = json.loads(Path(__file__).with_name('timeline.json').read_text())
RATE = SPEC['sample_rate']
N = round(SPEC['seconds'] * RATE)
T = np.arange(N) / RATE


def noise(rng, low, high):
    spectrum = np.fft.rfft(rng.standard_normal(N))
    hz = np.fft.rfftfreq(N, 1 / RATE)
    spectrum *= (hz >= low) & (hz <= high)
    result = np.fft.irfft(spectrum, n=N)
    return result / max(np.std(result), 1e-9)


def hit(at, duration, hz, decay=8, metal=False):
    t = T - at
    env = np.where((t >= 0) & (t < duration), np.exp(-decay * np.maximum(t, 0) / duration), 0)
    env *= np.minimum(np.maximum(t, 0) * 1200, 1)
    ratios = (1, 1.414, 2.701, 4.13) if metal else (1, 2, 3)
    return env * sum(np.sin(2 * np.pi * hz * r * t) / (i + 1) ** 1.5 for i, r in enumerate(ratios))


def span(start, end):
    u = np.clip((T-start)/(end-start), 0, 1)
    return np.sin(np.pi*u)**2


def synth_original(variant, seed):
    rng = np.random.default_rng(seed)
    grain = noise(rng, 900, 7000)
    rumble = noise(rng, 35, 190)
    stems = {}
    if variant == 'witness-engine':
        resonance = hit(3.55, 1.15, 243, 3, True)[::-1]
        stems['reversed-resonance'] = .25*resonance + .055*rumble*span(0, 2.8)
        stems['alignment-ratchets'] = sum(.10*hit(t, .13, 420+37*i, 9, True) for i,t in enumerate((.61,.72,.88,1.05,1.24,1.47,2.8,2.94,3.12,3.39)))
        stems['pressure-pulse'] = .24*hit(1.5, 1.25, 57, 6) + .07*grain*span(1.43,1.59)
        stems['last-ring-click'] = .16*hit(4.42,.15,1450,13,True) + .10*hit(3.8,.5,177,9,True)
    elif variant == 'palimpsest':
        stems['misplaced-impacts'] = sum(.16*hit(t,.62,110+23*i,6,True) for i,t in enumerate((.08,.68,1.37,1.53,2.76,2.9,3.11)))
        envelope = sum(span(t,t+.09) for t in np.arange(.2,3.5,.137))
        stems['reversed-granular'] = .06*grain*envelope[::-1]*span(0,4.3)
        stems['contradictory-openings'] = .06*rumble*span(.6,3.8) + .045*np.sin(2*np.pi*(140*T+7*np.sin(T*4)))*span(.65,3.1)
        stems['delayed-closing-knock'] = .21*hit(3.8,.35,91,7) + .13*hit(4.38,.28,91,9)
    else:
        stems['cable-tension'] = .085*np.sin(2*np.pi*(80*T+65*T*T))*span(.15,3.7) + .045*rumble*span(0,3.8)
        stems['ceramic-fractures'] = sum(.13*hit(t,.25,730+71*i,8,True) for i,t in enumerate((.61,1.05,1.49,2.82,3.26,4.30)))
        stems['upward-suction'] = .085*noise(rng,110,1250)*span(1.4,4.7)*(1+.4*np.sin(2*np.pi*17*T))
        stems['tightening-stitches'] = sum(.14*hit(t,.08,1200+94*i,12,True) for i,t in enumerate((3.80,3.91,4.02,4.12,4.21,4.29,4.36,4.42)))
    fade = np.minimum(T/.012,1)*np.minimum((SPEC['seconds']-T)/.09,1)
    return {name: samples*fade for name,samples in stems.items()}


def dark_pressure(rng, start, end, weight=1):
    # Inharmonic sub pressure, deliberately without a moving pitch or musical note.
    phase=rng.uniform(-np.pi,np.pi,4)
    bed=sum(np.sin(2*np.pi*f*T+p)*a for f,p,a in zip((31.7,43.13,57.71,81.29),phase,(.40,.37,.18,.07)))
    breath=noise(rng,45,270)
    return weight*(.72*bed+.28*breath)*span(start,end)


def impact_noise(rng, at, duration, low=55, high=500):
    t=np.maximum(T-at,0)
    env=np.where((T>=at)&(T<at+duration),(1-np.exp(-t*160))*np.exp(-t*7/duration),0)
    return noise(rng,low,high)*env


def dark_room(signal):
    # Short, irregular low-passed reflections. No bright comb-filter clang.
    result=signal.copy()
    for seconds,gain in ((.071,.19),(.137,.13),(.229,.09),(.371,.055),(.541,.027)):
        delay=round(seconds*RATE)
        result[delay:]+=signal[:-delay]*gain
    hz=np.fft.rfftfreq(N,1/RATE)
    lowpass=1/np.sqrt(1+(hz/1100)**8)
    return np.fft.irfft(np.fft.rfft(result)*lowpass,n=N)


def synth_dark(variant,seed):
    rng=np.random.default_rng(seed)
    grit=noise(rng,95,650)
    deep=noise(rng,28,105)
    stems={}
    if variant=='witness-engine':
        stems['buried-pressure'] = .25*dark_pressure(rng,0,4.77)+.10*deep*span(.1,3.85)
        reverse=impact_noise(rng,3.25,1.25,70,360)[::-1]
        stems['reverse-industrial-weight'] = .24*reverse
        # Broad dragging shifts, without periodic ratchets or pitched metal notes.
        shifts=sum(span(a,b)*w for a,b,w in ((.58,.96,.8),(1.08,1.56,1),(2.78,3.18,.7),(3.37,3.86,.5)))
        stems['ceramic-alignment-grind'] = .070*grit*shifts*(.7+.3*np.sin(2*np.pi*11.37*T)**2)
        stems['recognition-and-final-lock'] = .26*impact_noise(rng,1.49,.8,32,210)+.065*impact_noise(rng,4.39,.19,110,700)
    elif variant=='palimpsest':
        stems['remembered-pressure'] = .22*dark_pressure(rng,0,4.79)+.10*deep*span(.3,4.5)
        reversed_grit=dark_room(grit*span(1.55,4.6))[::-1]
        # Quiet discontinuities move the texture's perceived history, not its pitch.
        mask=np.ones(N)
        for a,b in ((.72,.80),(1.34,1.43),(2.16,2.23)):
            mask[(T>=a)&(T<b)]=.12
        stems['reversed-room-dust'] = .065*reversed_grit*mask*span(.1,4.55)
        stems['displaced-mass'] = sum(w*impact_noise(rng,a,.72,35,270) for a,w in ((.10,.09),(1.38,.17),(1.63,.07),(2.79,.18),(3.15,.07)))
        stems['late-closing-weight'] = .14*impact_noise(rng,3.79,.55,42,300)+.12*impact_noise(rng,4.34,.31,45,260)
    else:
        stems['loaded-cable-bed'] = .24*dark_pressure(rng,0,4.77)+.08*deep*span(.15,4.4)
        strain=grit*(.72+.28*np.sin(2*np.pi*19.83*T)*np.sin(2*np.pi*7.17*T))
        stems['membrane-and-tension'] = .075*strain*span(.38,3.7)
        stems['fracture-under-vacuum'] = sum(w*impact_noise(rng,a,.43,90,850) for a,w in ((.62,.07),(1.47,.12),(2.82,.10),(3.24,.06),(4.24,.07)))
        suction=noise(rng,65,410)*span(2.6,4.75)
        stitches=sum(.028*impact_noise(rng,a,.055,180,950) for a in (3.81,3.97,4.10,4.21,4.30,4.38))
        stems['upward-drain-and-stitches'] = .11*suction+stitches
    fade=np.clip(T/.025,0,1)*np.clip((SPEC['seconds']-T)/.14,0,1)
    return {name:dark_room(signal)*fade for name,signal in stems.items()}


def wav(path, samples):
    with wave.open(str(path), 'wb') as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(RATE)
        out.writeframes((np.clip(samples,-1,1)*32767).astype('<i2').tobytes())


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--style',choices=('dark','original'),default='dark')
    args=parser.parse_args(); args.output.mkdir(parents=True,exist_ok=False)
    records=[]; mixes=[]
    for i,name in enumerate(SPEC['variants']):
        folder=args.output/name; folder.mkdir()
        stems=(synth_dark if args.style=='dark' else synth_original)(name,SPEC['seed']+i)
        mix=sum(stems.values())
        # Shared RMS target, then a common peak ceiling. The receipt makes both explicit.
        gain=min(.075/np.sqrt(np.mean(mix**2)),.65/np.max(np.abs(mix)))
        mix*=gain; mixes.append(mix)
        for stem,samples in stems.items(): wav(folder/(stem+'.wav'),samples*gain)
        master=folder/'master.wav'; wav(master,mix)
        ogg=args.output/(name+'.ogg')
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-i',str(master),'-c:a','libvorbis','-q:a','5',str(ogg)],check=True)
        records.append({'variant':name,'samples':N,'sample_rate':RATE,'seconds':N/RATE,'peak':float(np.max(np.abs(mix))),
                        'rms':float(np.sqrt(np.mean(mix**2))),'sha256':hashlib.sha256(ogg.read_bytes()).hexdigest(),'bytes':ogg.stat().st_size,
                        'stems':list(stems),'gain':float(gain)})
    # This is intentionally a review signal, not a claim that 16 coincident sounds cannot clip.
    overlap=sum(mixes)/3
    wav(args.output/'overlap-three-at-one-third-gain.wav',overlap)
    (args.output/'manifest.json').write_text(json.dumps({'source':'deterministic original synthesis','style':args.style,'variants':records,
        'overlap_review_peak':float(np.max(np.abs(overlap))),'runtime_volume':.42,'reviewed_by_listening':False},indent=2))
    print(json.dumps(records,indent=2))


if __name__=='__main__': main()
