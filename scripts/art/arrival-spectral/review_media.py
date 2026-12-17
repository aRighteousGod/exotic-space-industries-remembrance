"""Compare staged arrival effects on retained, true-zoom Factorio terrain plates.

Run 'comparison --variant NAME --density 1' as soon as a full take is ready.
'final --variant NAME --density N' also muxes the approved shipping sound.
The gallery discovers completed takes, including earlier revisions of a take.
"""
from __future__ import annotations

import argparse
from collections import deque
from hashlib import sha256
import inspect
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter


REPO = Path(__file__).resolve().parents[3]
PROJECT = REPO / "output/arrival-effects/spectral-v2"
ORIGINAL = REPO / "output/arrival-effects/production-v1/renders"
NATIVE = REPO / ".factorio-qc/managed/65f736dab4ee40be85ca788f1b217ba6/rendered"
AUDIO = REPO / "exotic-space-industries-remembrance-graphics-8/sounds/arrival-effects"
VARIANTS = ("witness-engine", "palimpsest", "black-suture")
CONTEXTS = ("grass-day", "sand-day", "factory-day", "factory-night")
LAYERS = ("ground", "rear", "front", "luminous")
SIDE = 336
ORIGIN = (168, 168)
FRAMES = 288
# Each strip has consecutive frames bracketing one intended cause and response.
EVENTS = {
    "witness-engine": (("omen", 81), ("dart", 89), ("catch", 92), ("pleat", 102), ("extinguish", 268)),
    "palimpsest": (("hold", 132), ("donor", 177), ("packet", 181), ("receiver", 185), ("ghost", 210)),
    "black-suture": (("surge", 174), ("fork", 187), ("join", 197), ("lodging", 222), ("return", 264)),
}
BLANK = "Composited from the staged layers and a native actor/terrain plate. Native runtime lighting, render-layer interactions with other entities, and walking are outside this preview."


def save_text(path, content):
    temporary = path.with_suffix(f".{os.getpid()}.tmp")
    temporary.write_text(content, encoding="utf-8")
    temporary.replace(path)


def save_json(path, data):
    save_text(path, json.dumps(data, indent=2) + "\n")


def hash_file(path):
    return sha256(path.read_bytes()).hexdigest()


def connected_body(mask):
    """Retain the solid engineer silhouette, eliminating terrain coincidences."""
    height, width = mask.shape
    y, x = np.argwhere(mask)[np.argmin(((np.argwhere(mask) - (24, 19)) ** 2).sum(axis=1))]
    queue = deque([(y, x)])
    body = np.zeros_like(mask)
    body[y, x] = True
    while queue:
        y, x = queue.popleft()
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                yy, xx = y + dy, x + dx
                if 0 <= yy < height and 0 <= xx < width and mask[yy, xx] and not body[yy, xx]:
                    body[yy, xx] = True
                    queue.append((yy, xx))
    return body


def load_plates(root, variant):
    paths = [root / context / variant / "z1-288.png" for context in CONTEXTS]
    plates = []
    for path in paths:
        with Image.open(path) as source:
            if source.size != (640, 640):
                raise ValueError(f"Expected an unscaled 640x640 native zoom-1 capture at {path}")
            plates.append(source.convert("RGB"))
    # The actor is stationary with its world foot anchor at (320,320). Compare the
    # same pixels on unlike daytime terrains to estimate body coverage, keeping the
    # real shadow on its original terrain. The matte is confined to a tiny body ROI.
    bounds = (299, 275, 337, 328)
    samples = [np.asarray(p.crop(bounds), dtype=np.int16) for p in plates]
    spread = np.ptp(np.stack(samples[:3]), axis=0).max(axis=2)
    core = connected_body(spread <= 8)
    if core.sum() < 350:
        raise ValueError(f"Could not identify the native actor in {variant}: {core.sum()} opaque pixels")
    halo = Image.fromarray(np.uint8(core) * 255).filter(ImageFilter.MaxFilter(3))
    opacity = np.clip((1 - spread / 100) * 255, 0, 255).astype(np.uint8)
    opacity[core] = 255
    opacity[np.asarray(halo) == 0] = 0
    matte = Image.new("L", (640, 640))
    matte.paste(Image.fromarray(opacity), bounds[:2])
    ratios = []
    for channel in range(3):
        day = samples[2][:, :, channel]
        good = core & (day >= 50)
        ratios.append(float(np.median(samples[3][:, :, channel][good] / day[good])))
    crop = (152, 152, 488, 488)
    return ([p.crop(crop).convert("RGBA") for p in plates], matte.crop(crop), ratios,
            {c: {"path": str(p), "sha256": hash_file(p)} for c, p in zip(CONTEXTS, paths)})


def source_identity(source, plate_refs, variant, stage, density):
    """A revision is identified by its actual inputs, including review software."""
    digest = sha256()
    for routine in (load_plates, connected_body, load_layer, composite, encoder, write_sheets, render_take):
        digest.update(inspect.getsource(routine).encode())
    digest.update(json.dumps(EVENTS[variant]).encode())
    digest.update(json.dumps(plate_refs, sort_keys=True).encode())
    digest.update(f"{variant}/{stage}/{density}".encode())
    for layer in LAYERS:
        folder = source / layer
        expected = [folder / f"{f:04}.png" for f in range(1, FRAMES+1)]
        if set(folder.glob("*.png")) != set(expected):
            raise ValueError(f"Expected 288 numbered source PNGs in {folder}")
        for path in expected:
            digest.update(bytes.fromhex(hash_file(path)))
    if stage == "final":
        digest.update(bytes.fromhex(hash_file(AUDIO / (variant + ".ogg"))))
    return digest.hexdigest()


def load_layer(path):
    with Image.open(path) as source:
        if source.mode != "RGBA" or source.size != (672, 672):
            raise ValueError(f"Expected a 672-square transparent RGBA frame at {path}")
        return source.resize((SIDE, SIDE), Image.Resampling.LANCZOS)


def composite(plate, under, front, luminous, matte):
    image = Image.alpha_composite(plate, under)
    image.paste(plate, (0, 0), matte)
    image.alpha_composite(front)
    image.alpha_composite(luminous)
    return image.convert("RGB")


def encoder(path, audio=None):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    args = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
            "-pix_fmt", "rgb24", "-s", f"{SIDE*2}x{SIDE*2}", "-framerate", "60",
            "-i", "pipe:0"]
    if audio:
        args.extend(["-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "160k"])
    args.extend(["-c:v", "libx264", "-threads", "3", "-preset", "veryfast", "-crf", "14",
                 "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-t", "4.8", str(path)])
    return subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL)


def sheet_samples(variant):
    return {frame for _, center in EVENTS[variant] for frame in range(center-2, center+3)}


def write_sheets(folder, samples, variant):
    result = {}
    for context_index, context in enumerate(CONTEXTS):
        sheet = Image.new("RGB", (SIDE*5, (SIDE+22)*len(EVENTS[variant])), (23, 24, 26))
        draw = ImageDraw.Draw(sheet)
        for row, (gesture, center) in enumerate(EVENTS[variant]):
            for column, frame in enumerate(range(center-2, center+3)):
                x, y = column*SIDE, row*(SIDE+22)
                sheet.paste(samples[frame][context_index], (x, y))
                draw.text((x+5, y+SIDE+3), f"{gesture}   authored frame {frame:03}", fill="white")
        filename = f"{context}-consecutive.jpg"
        sheet.save(folder / filename, quality=94, subsampling=0)
        result[context] = filename
    return result


def render_take(stage, variant, density, root, native, output):
    source = ORIGINAL / variant if stage == "original" else root / stage / f"{density}x" / variant
    metadata = source / "render-manifest.json"
    original_receipt = metadata.read_bytes()
    manifest = json.loads(original_receipt)
    frame_list = ([row["frame"] for row in manifest["rendered"]] if "rendered" in manifest
                  else sorted(map(int, manifest["frames"])))
    if manifest.get("state") != "complete" or frame_list != list(range(1, FRAMES+1)):
        raise ValueError(f"Only a complete, 288-frame take may be encoded: {metadata}")
    plates, matte, ratios, plate_refs = load_plates(native, variant)
    fingerprint = source_identity(source, plate_refs, variant, stage, density)
    folder = output / stage / variant / ("baseline" if stage == "original" else f"{density}x") / fingerprint[:12]
    marker = folder / "take.json"
    if marker.exists():
        previous = json.loads(marker.read_text(encoding="utf-8"))
        if previous["sha256"] == hash_file(folder / previous["clip"]):
            return marker
    folder.mkdir(parents=True, exist_ok=True)
    clip = folder / "contexts.mp4"
    temporary = folder / "contexts.pending.mp4"
    capture = sheet_samples(variant)
    samples = {}
    night_lut = [int(round(i*gain)) for gain in (*ratios, 1.0) for i in range(256)]
    audio = AUDIO / (variant + ".ogg") if stage == "final" else None
    process = encoder(temporary, audio)
    try:
        for frame in range(1, FRAMES+1):
            layers = [load_layer(source / layer / f"{frame:04}.png") for layer in LAYERS]
            under = Image.alpha_composite(layers[0], layers[1])
            contexts = [composite(plate, under, layers[2], layers[3], matte) for plate in plates[:3]]
            contexts.append(composite(plates[3], under.point(night_lut), layers[2].point(night_lut), layers[3], matte))
            mosaic = Image.new("RGB", (SIDE*2, SIDE*2))
            for index, img in enumerate(contexts):
                mosaic.paste(img, (index % 2 * SIDE, index // 2 * SIDE))
            process.stdin.write(mosaic.tobytes())
            if frame in capture:
                samples[frame] = contexts
        process.stdin.close()
        if process.wait() != 0:
            raise RuntimeError("FFmpeg could not encode the full take")
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
    frame_count, duration = imageio_ffmpeg.count_frames_and_secs(str(temporary))
    if frame_count != FRAMES or abs(duration - 4.8) > .002:
        raise ValueError(f"Unexpected encoded clock for {temporary}: {frame_count}, {duration}")
    if metadata.read_bytes() != original_receipt:
        raise RuntimeError(f"The renderer changed {metadata} during review encoding")
    temporary.replace(clip)
    sheets = write_sheets(folder, samples, variant)
    matte.save(folder / "native-actor-matte.png")
    info = {
        "stage": stage, "variant": variant, "density": density, "source": str(source),
        "source_fingerprint": fingerprint, "clip": clip.name, "sha256": hash_file(clip),
        "render_manifest_sha256": sha256(original_receipt).hexdigest(),
        "frame_count": frame_count, "fps": 60, "seconds": duration, "completed_ns": time.time_ns(),
        "source_pixels_per_tile": 64, "pixels_per_tile": 32, "original_canvas": [672,672],
        "plate_crop": [152,152,488,488], "world_origin_pixels": ORIGIN, "contexts": CONTEXTS,
        "plates": plate_refs, "actor_matte": "native-actor-matte.png",
        "night_rgb_factors": ratios, "night_approximation": "Opaque layer RGB uses the median night/day ratio from matching actor pixels. Luminous RGB is retained. Dynamic light is excluded.",
        "sheets": sheets, "audio": {"source": str(audio), "sha256": hash_file(audio)} if audio else None,
        "review_boundary": BLANK,
    }
    save_json(marker, info)
    return marker


def gallery(output):
    output.mkdir(parents=True, exist_ok=True)
    sound = output / "audio"
    sound.mkdir(exist_ok=True)
    for variant in VARIANTS:
        original = AUDIO / (variant + ".ogg")
        destination = sound / original.name
        if not destination.exists() or hash_file(original) != hash_file(destination):
            shutil.copyfile(original, destination)
    takes_by_clip = {}
    for path in sorted(output.glob("*/*/*/*/take.json")):
        take = json.loads(path.read_text(encoding="utf-8"))
        take["url"] = (path.parent / take["clip"]).relative_to(output).as_posix()
        take["base"] = path.parent.relative_to(output).as_posix() + "/"
        key = (take["stage"], take["variant"], take["density"], take["sha256"])
        if key not in takes_by_clip or takes_by_clip[key]["completed_ns"] < take["completed_ns"]:
            takes_by_clip[key] = take
    takes = list(takes_by_clip.values())
    data = json.dumps(takes).replace("</", "<\\/")
    html = GALLERY.replace("__TAKES__", data)
    save_text(output / "index.html", html)
    save_json(output / "takes.json", takes)
    return output / "index.html"


def verify_final_audio(marker):
    take = json.loads(marker.read_text(encoding="utf-8"))
    source = Path(take["audio"]["source"])
    clip = marker.parent / take["clip"]
    if take["audio"]["sha256"] != hash_file(source) or take["sha256"] != hash_file(clip):
        raise ValueError("The audio source or review clip changed after encoding")
    def decode(path):
        raw = subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(path),
            "-map", "0:a:0", "-vn", "-ac", "1", "-ar", "48000", "-f", "f32le", "pipe:1"])
        return np.frombuffer(raw, dtype="<f4").astype(np.float64)
    original = decode(source)
    encoded = decode(clip)
    target_length = 230400
    if len(original) != target_length or not target_length <= len(encoded) < target_length + 1024:
        raise ValueError(f"Unexpected source or final audio sample count: {len(original)}, {len(encoded)}")
    aligned = encoded[:target_length]
    norm = np.linalg.norm(original) * np.linalg.norm(aligned)
    agreement = float(np.dot(original, aligned) / norm) if norm else 0
    if agreement < .98:
        raise ValueError(f"Decoded AAC diverged from the approved cue at zero offset: {agreement}")
    proof = {"clip_sha256": take["sha256"], "approved_ogg_sha256": take["audio"]["sha256"],
             "sample_rate": 48000, "source_samples": len(original), "decoded_aac_samples": len(encoded),
             "correlation_at_zero_offset": agreement, "video_frames": take["frame_count"],
             "audio_source": str(source), "passed": True}
    save_json(marker.parent / "audio-verification.json", proof)
    return proof


GALLERY = """<!doctype html><html lang="en"><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Arrival effects · art review</title>
<style>
*{box-sizing:border-box}body{background:#141615;color:#e6e9e4;font:15px/1.45 system-ui,sans-serif;margin:24px}h1{font-size:24px;margin:0 0 12px}button,select,input{font:inherit}button,select,a{color:#e7e9e1;background:#292d2b;border:1px solid #697269;padding:5px 8px;border-radius:3px}a{display:inline-block;font-size:13px}header,.clock{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:12px 0}label{display:inline-flex;align-items:center;gap:6px}#cards{display:flex;align-items:start;gap:12px;overflow-x:auto;padding:3px 0 16px}.card{flex:0 0 336px}.card h2{font-size:16px;margin:0 0 5px}.card canvas{display:block;width:336px;height:336px;background:#232625}.card a{margin:5px 6px 0 0}.card select{max-width:196px}#scrub{width:min(480px,70vw)}p{max-width:900px;font-size:13px;color:#bec6bd}video{display:none}output{font:14px monospace}
</style><h1>Arrival effects</h1>
<header><label>Ritual <select id="ritual"><option value="witness-engine">Witness Engine</option><option value="palimpsest">Palimpsest</option><option value="black-suture">Black Suture</option></select></label>
<label>Terrain <select id="terrain"><option value="0">Grass · day</option><option value="1">Sand · day</option><option value="2">Factory · day</option><option value="3">Factory · night</option></select></label>
<label>Pass <select id="stage"><option value="comparison">Density comparison</option><option value="final">Selected finals</option></select></label></header>
<div class="clock"><button id="play">Play</button><button id="prev" aria-label="Previous frame">−1</button><button id="next" aria-label="Next frame">+1</button><input id="scrub" type="range" min="1" max="288" value="1" aria-label="Authored frame"><output id="clock"></output><label><input id="sound" type="checkbox">Original sound</label></div>
<audio id="cue" preload="auto"></audio><div id="cards"></div><p>Each panel displays 32 pixels per tile at 100% browser zoom. The native engineer and terrain come from the final empty tick. Night shading is estimated from native actor pixels and excludes the runtime light. Each selected final clip includes the original sound.</p>
<script>
const takes = __TAKES__;
const terrainNames = ['grass-day', 'sand-day', 'factory-day', 'factory-night'];
const control = id => document.getElementById(id);
const frameTime = number => (number - 1 + 0.1) / 60;
let panels = [];
let playing = false;
let frame = 1;
let session = 0;

function draw(panel) {
    const i = Number(control('terrain').value);
    panel.sheet.href = panel.take.base + panel.take.sheets[terrainNames[i]];
    if (panel.video.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA) {
        panel.context.drawImage(panel.video, (i % 2) * 336, Math.floor(i / 2) * 336,
                                336, 336, 0, 0, 336, 336);
    }
}

function showClock() {
    control('scrub').value = frame;
    control('clock').textContent = 'Frame ' + frame + ' / 288 · ' + ((frame - 1) / 60).toFixed(3) + ' s';
}

function pause() {
    playing = false;
    session++;
    for (const panel of panels) panel.video.pause();
    control('cue').pause();
    control('play').textContent = 'Play';
}

function seek(target) {
    pause();
    frame = Math.max(1, Math.min(288, Number(target)));
    for (const panel of panels) {
        if (panel.video.readyState >= HTMLMediaElement.HAVE_METADATA) panel.video.currentTime = frameTime(frame);
    }
    showClock();
}

function syncCue() {
    const cue = control('cue');
    if (playing && control('sound').checked) {
        cue.currentTime = (frame - 1) / 60;
        cue.play().catch(() => {});
    } else {
        cue.pause();
    }
}

async function play() {
    if (playing) {
        seek(frame);
        return;
    }
    if (!panels.length) return;
    if (frame >= 288) seek(1);
    playing = true;
    control('play').textContent = 'Pause';
    const id = ++session;
    try {
        await Promise.all(panels.map(panel => {
            panel.video.currentTime = frameTime(frame);
            return panel.video.play();
        }));
    } catch {
        if (id === session) pause();
        return;
    }
    if (id !== session) return;
    syncCue();
    const master = panels[0].video;
    function refresh() {
        if (!playing || session !== id) return;
        if (master.ended) {
            seek(288);
            return;
        }
        const time = master.currentTime;
        frame = 1 + Math.min(287, Math.floor(time * 60));
        for (const panel of panels) {
            if (panel.video !== master && !panel.video.seeking && Math.abs(panel.video.currentTime - time) > 0.065) {
                panel.video.currentTime = time;
            }
            draw(panel);
        }
        showClock();
        requestAnimationFrame(refresh);
    }
    requestAnimationFrame(refresh);
}

function addPanel(density, stage, revisions) {
    const card = document.createElement('section');
    card.className = 'card';
    const title = document.createElement('h2');
    title.textContent = density === 0 ? 'Original' : density + '×' + (stage === 'final' ? ' · Ultra final' : '');
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 336;
    const video = document.createElement('video');
    video.muted = true;
    video.preload = 'auto';
    video.playsInline = true;
    const sheet = document.createElement('a');
    sheet.textContent = 'Adjacent frames';
    const clip = document.createElement('a');
    clip.textContent = 'Open clip';
    card.append(title, canvas, video, sheet, clip);
    const panel = {video, context: canvas.getContext('2d'), sheet, take: revisions[0]};
    panels.push(panel);
    function load(take) {
        panel.take = take;
        video.src = take.url;
        clip.href = take.url;
        draw(panel);
    }
    video.onloadedmetadata = () => { video.currentTime = frameTime(frame); };
    video.onloadeddata = () => draw(panel);
    video.onseeked = () => draw(panel);
    video.onerror = () => { title.title = 'Could not decode ' + panel.take.url; };
    if (revisions.length > 1) {
        const revision = document.createElement('select');
        revision.setAttribute('aria-label', 'Source revision');
        for (const [i, take] of revisions.entries()) {
            const option = document.createElement('option');
            option.value = i;
            option.textContent = (i === 0 ? 'Latest · ' : 'Earlier · ') + take.source_fingerprint.slice(0, 8);
            revision.append(option);
        }
        revision.onchange = () => {
            seek(frame);
            load(revisions[Number(revision.value)]);
        };
        card.append(revision);
    }
    control('cards').append(card);
    load(revisions[0]);
}

function populate() {
    pause();
    for (const panel of panels) {
        panel.video.removeAttribute('src');
        panel.video.load();
    }
    panels = [];
    control('cards').replaceChildren();
    const variant = control('ritual').value;
    const stage = control('stage').value;
    control('cue').src = 'audio/' + variant + '.ogg';
    const groups = new Map();
    for (const take of takes) {
        if (take.variant !== variant || (take.stage !== 'original' && take.stage !== stage)) continue;
        const density = take.stage === 'original' ? 0 : take.density;
        if (!groups.has(density)) groups.set(density, []);
        groups.get(density).push(take);
    }
    for (const [density, revisions] of [...groups].sort((a, b) => a[0] - b[0])) {
        revisions.sort((a, b) => b.completed_ns - a.completed_ns);
        addPanel(density, stage, revisions);
    }
    showClock();
}

control('ritual').onchange = populate;
control('stage').onchange = populate;
control('sound').onchange = syncCue;
control('terrain').onchange = () => panels.forEach(draw);
control('scrub').oninput = event => seek(event.target.value);
control('prev').onclick = () => seek(frame - 1);
control('next').onclick = () => seek(frame + 1);
control('play').onclick = play;
populate();
</script></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("comparison", "final", "original", "gallery"))
    parser.add_argument("--variant", choices=VARIANTS, action="append")
    parser.add_argument("--density", type=int, choices=(1,4,8,16), action="append")
    parser.add_argument("--root", type=Path, default=PROJECT)
    parser.add_argument("--native", type=Path, default=NATIVE)
    args = parser.parse_args()
    output = args.root / "review"
    if args.stage != "gallery":
        if args.stage == "final" and (len(args.variant or []) != 1 or len(args.density or []) != 1):
            parser.error("Choose one selected --variant and --density for each final")
        for variant in args.variant or VARIANTS:
            baseline = render_take("original", variant, 0, args.root, args.native, output)
            print(baseline, flush=True)
            if args.stage != "original":
                for n in args.density or (1,4,8,16):
                    take = render_take(args.stage, variant, n, args.root, args.native, output)
                    if args.stage == "final":
                        verify_final_audio(take)
                    print(take, flush=True)
    print(gallery(output), flush=True)


if __name__ == "__main__":
    main()
