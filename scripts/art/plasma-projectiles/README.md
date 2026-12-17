# Plasma projectile studies

Four staged flight animations for `ei-plasma-bullet`. Regular Final uses the repository's Cycles preset on the GPU. The native worker targets Blender 5.3.0 and INSYDIUM NeXus 2026.1.0 beta.3, build `d2d065a2`. Run from the ESIR repository root.

## Reproduce the revised artwork

Use fresh destinations for a new take. The first command needs Blender's normal event loop. It runs the four independent scenes in sequence and exits after writing `complete.json`. The batch renderer waits for that receipt.

```powershell
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
& $blender --threads 8 --python scripts/art/plasma-projectiles/native.py -- output/plasma-replay/native-r2 --revision 2
python -B scripts/art/plasma-projectiles/batch.py --native output/plasma-replay/native-r2 --output output/plasma-replay/render-r2 --review output/plasma-replay/candidates --revision 2
```

The Blender worker uses the installed NeXus skill and the existing ammunition emitter/trail helpers. Host packaging uses NumPy, Pillow, and imageio-ffmpeg. The volley preview uses dirt and refined concrete from the engine identified by the ESIR development profile.

## Source and timing

- Each separate `native.blend` opens on its named live NeXus scene. The corresponding `recipe.json` and `motion.glsl` specify emitter timing and velocity. Six repeating particle streams build the corona. In the revised scenes three additional streams generate the signature foreground motion.
- Each `presentation.blend` opens on the full animated surface and NeXus corona in camera view. All 96 editable mesh poses are embedded. `presentation.py` builds this project from the native poses and verifies visibility, materials, and frame mapping in a fresh Blender process. The optical halo is applied at PNG staging.
- The worker pre-rolls three 96-tick periods. It retains native positions, ages, IDs, and spline histories for frames 290 through 386. The 97th pose verifies continuation. The original synchronized GPU buffers supply the render geometry.
- `photosphere.py` builds the spinning surface, luminous channels, and plate relief. `render.py` renders the surface and NeXus particles in a shared orthographic basis from `factorioRenderingPreset_v4.blend`. Each horizontally spaced pose uses its own mesh. The regular-final renderer produces transparent 16-bit strips at the final pixel density.
- `stage.py` applies the same bounded corona glow to each cell, packs the lossless 16-bit PNG, decodes that atlas for both videos, and checks distinct frames, alpha padding, native continuation and visible wrap motion.
- The packed atlas is 1536 × 1024. Read it left to right and top to bottom, 12 columns by 8 rows. Each 128 × 128 cell advances one tick at normal speed. The proposed scale is 0.5 with a centered pivot.

## Review

Revision 1 is the initial art pass. Revision 2 gives Captive Sun a split at the arch crest, Eclipse Engine a surface-crossing filament, Shear Star an elongating knot and two separating pieces, and Fractured Helios a second fissure and a timed vent. The Quill exchanges were generic technique consultations. The implemented graphs were adapted locally for periodic motion and validated by the installed NeXus engine. Replay uses the retained art direction without another model call.

The loop video shows three periods. A narrow indicator marks frames 95, 96, 1 and 2 at the wrap. The volley video uses game-scale sprites, staggered launches, and the turret's starting speed and acceleration over composited terrain. The export remains in staging until a shipping design is selected.

## Cobalt Undertow, Viridian Thorn, and the six impacts

The extended collection uses 192 poses per new effect at 60 fps. NeXus keeps 4,096 native particle identities per new flight and 8,192 per impact. The eight-cohort scene, motion shader, and per-frame particle caches live under `spectral/native`. The renderer uses the cached radii, velocities and colors, and adds a rotating photosphere to each flight. A separately rendered continuation pose tests the wrap.

Run the following from the repository root. Use a fresh native destination for a new bake. The gallery also needs the four original packed flight sheets in the sibling `candidates` directory.

```powershell
$spectralRoot = 'output/plasma-projectiles/spectral'
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
& $blender --threads 8 --python scripts/art/plasma-projectiles/spectral_native.py -- "$spectralRoot/native"
python -B scripts/art/plasma-projectiles/spectral_batch.py --root $spectralRoot
python -B scripts/art/plasma-projectiles/spectral_stage.py --root $spectralRoot
python -B scripts/art/plasma-projectiles/spectral_preview.py --root $spectralRoot
```

The `final/index.html` gallery pairs every projectile with its own impact. Each four-second MP4 shows a 20-tick approach, one 192-frame impact, and a 28-tick hold on clear terrain. The enlarged impact and the dirt and refined concrete composites ignite together. Playback stops at the end. Use the impact animation once per hit in `ExplosionPrototype.animations`. The projectile flight cycles while it travels.

Read the new sheets left to right across 16 columns, then down 12 rows. Flight cells are 128 × 128, impact cells are 256 × 256, and the pivot is the center of each cell. The terrain composites use scale 0.5. Four generic two-turn Quill studies are retained beside the native scene. The saved shader and caches can be replayed without another consultation.

## Full splash-radius impacts

The turret's `plasma_splash_radius` is 13.5 tiles. At 64 source pixels per tile the damage circle is 1,728 pixels across. Each 1,760-square frame centers the hit, with 16 pixels of optical padding on each side. The staged explosion fields use sprite scale 0.5, unit entity scale, and a single forward pass. Each animation has 24 sheets of 4 × 2 frames, read left to right, then top to bottom, at 60 fps.

`blast_native.py` captures 393,216 live NeXus particles per design. The shader saves one burst and checks the fully extinguished state on the last tick and the following tick. The native witness contains world-space positions, radius, color, and projected velocity. `blast_optics.py` renders the emissive grain response in Cycles at Regular Final quality using the repository camera. `grain-render/Program.cs` integrates that response at the captured particle positions in linear light. The velocity sets each streak's long axis. The six recipes retain their characteristic bodies and throw fine ejecta out toward the damage boundary.

From the repository root, choose a fresh output directory on a volume with room for the native witnesses, export pages, and temporary buffers. The following commands produce the sprites, single-impact terrain videos, radius overlays, and the gallery at `final/index.html`.

```powershell
$blastRoot = 'D:/ESIR/plasma-turret-27t-64px'
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
dotnet build scripts/art/plasma-projectiles/grain-render/GrainRender.csproj -c Release --artifacts-path "$blastRoot/build" -o "$blastRoot/tools"
& $blender --disable-autoexec --threads 8 --python scripts/art/plasma-projectiles/blast_native.py -- "$blastRoot/native"
python -B scripts/art/plasma-projectiles/blast_publish.py --root $blastRoot
```

The exporter decodes every packed frame and compares it to the source render. It measures the visible reach in sixteen angular sectors, checks the transparent margin, and decodes each MP4 to verify a single burst. The dotted circle on each `footprint.jpg` marks the damage radius. The same frame is sampled in half-tile squares centered 11–13 tiles from impact. The QA records how many squares contain at least 1% coverage by pixels above 5% opacity. The single-impact videos use 32 screen pixels per tile on composited dirt and refined concrete. `six-plasma-impacts.mp4` plays all six in sync.

## Settling glass scars

Each original impact emitter supplies a ground-contact study. Two consecutive poses from its saved motion field recover the release velocity in all three dimensions. The NeXus collider takes the particles through landing, sideways slip and rest. The witness keeps the ID, release pose, velocity, radius and color, the first-contact tick, and successive position samples in ID order. The animation clocks each release to the original blast. Its longer settling phase lets the viewer follow the last glass lip or bead.

The glass combines settled material, the original contact deposit, the changing leading edge and thin ash. A tagged particle anchors the final moving feature. Emission follows mobile deposits and the locally fed feature. A separate heat map goes to zero at tick 480. The 1,760 px masters use the Factorio orthographic camera and a shared pivot across the glass and glow. The proposed game animation contains 120 poses at four ticks per pose. The cold patch comes from the next pose of the same geometry. A nine-second MP4 holds that patch for its final second. Lighting and volley films use composited terrain and include an emission-disabled view.

The six generic Quill dialogues use the existing CLI provider. Keep their questions, both responses and diagnostics beside the native scene. The underlying visual references are the USGS photographs of [spatter, glass threads and droplets](https://pubs.usgs.gov/pp/1867/a/pp1867a.pdf#page=44) and [spreading and unzipping crustal margins](https://pubs.usgs.gov/sir/2018/5008/sir20185008.pdf#page=26). The installed NeXus build provides native [surface friction and bounce](https://docs.insydium.ltd/blender/nxCollider/).

For a replay, use a fresh staging root with space for the native witnesses and the full-resolution layers. The scripts take the directory as a positional argument. Run `scar_consult.py` on its `quill` child. Launch `scar_native.py` in an isolated, windowed Blender instance with `-- <root>/pilot --pilot`, then run `scar_batch.py <root> --pilot`. After checking the pilot, launch the same native script with `-- <root>/native`, then run `scar_batch.py <root>` and `scar_verify.py <root>`. The release ID check expects the six original native ID arrays in the full-radius impact directory, selectable with `scar_native.py --source`.

Each staged `scar.lua` returns a data-stage factory that accepts the graphics directory prefix. It returns three prototypes and an impact effect. The animated glass and glow have matching crop offsets. A native delayed trigger hands the last pose to a cold ground patch. At integration the paired explosion should own this effect, replacing the projectile's large stock scorch mark and the explosion's medium stock scorch mark together.

### Matching each plume to its ground mark

The collision solve supplies the shape and timing of each particle's skid. The packed blast supplies its placement. The registration step identifies the same particles in the approved explosion, records where each travels during its visible decay, and anchors the native floor track there. This matters particularly for Coronal Rain's seven long falls. Each deposit starts when the associated plume reaches it. The glass, cold patch and glow share these positions.

For a new take using existing native evidence, run `scar_batch.py <new-root> --native <capture-root>/native --quill <capture-root>/quill`. The batch generates registration and material maps, resolves five Cycles poses per family, then renders all 121 poses. `scar_overlap.py <new-root> <previous-root>` compares the footprints against the original packed explosion. Run `scar_verify.py <new-root>` when the terrain films finish.

The original `scar_demo.py` study composites the color masters at dusk. Its east-facing turret casts a short muzzle pulse from the selected projectile's emission map. The six current `final/webp` films use the native night-range recorder described below, including the packed projectile trails.

The exporter blends each colored emission map over its dimmed body. It compares decoded WebP frames with otherwise identical frames in which one light contribution is removed. The checks cover the muzzle pulse, flight, blast, four attached hit maps, detached sparks, two moments of scar cooling, and the settled glass. It replaces each existing demo after verifying playback, the cold hold, and a size strictly below 10,000,000 bytes.

## Per-target hits and separate emission maps

Each splash family has a 96-tick contact animation. Coronal Rain draws three unequal falling rivulets. Occultation draws an open crescent. The Breaking Wheel curls three hooks around an empty centre. Threefold Rupture divides each of its three leaders into forks. Tidal Rebound crests, then pulls back inward. Auroral Bloom opens a fan of five uneven pleats. Each design has 16,384 persistent NeXus particles and 48 exported poses. The regular-final Cycles strips use the Factorio orthographic preset at 64 source pixels per tile.

The hot knots and fading wakes follow the compact brightenings observed along solar flare ribbons. The falling strands use IRIS coronal-rain footage, and the green fan uses the folds and gaps seen in auroral curtains. The retained Quill dialogue proposed staggered starts, a moving bright knot and sparse independent grains. The local NeXus field implements the six paths and was checked in the installed solver. [National Solar Observatory](https://nso.edu/blog/suns-fireworks-how-the-inouye-solar-telescope-is-revealing-the-secret-life-of-solar-flares/) · [NASA IRIS](https://www.nasa.gov/missions/iris/iris-spots-plasma-rain-on-suns-surface/) · [NOAA aurora](https://www.swpc.noaa.gov/phenomena/aurora) · [INSYDIUM nxQuestion script](https://docs.insydium.ltd/blender/nxQuestion/script/)

Each hit has four RGBA16 sheets. The surface and its light map follow the target. The sparks and their light map stay at the original impact position, including when the target dies. Read each sheet across eight columns and six rows. Each 160 × 160 cell lasts two ticks. The maps retain the color of the emitting material. Their alpha comes from a smooth response to the dominant channel and luminance in linear light, multiplied by the original coverage. The projectile and explosion exporters use the same response on their approved color masters. Factorio draws the daytime body and the registered light-only map separately.

The staged `hit_effects.lua` factory adds one cosmetic script effect to the existing area delivery before its splash damage. Pass the selected family and its graphics path to `animations` during data stage. Pass the existing nested area and the same family to `apply_to_area`. Route matching events through `hit_playback.on_script_trigger_effect` in the existing control dispatcher. Native entity-anchored render targets cover vehicles, units and buildings. The engine advances and expires the animations. Existing force and radius selection remain with the gameplay owner.

To replay in a fresh staging directory, run the following from the repository. The graphics destination needs room for full-footprint 16-bit maps. When the approved blast color masters and the bundle share a volume, the exporter hardlinks those existing masters.

```powershell
$work = 'output/plasma-target-hits-replay'
$bundle = 'D:/ESIR/plasma-target-hits-replay'
$blender = 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
& $blender --disable-autoexec --threads 8 --python scripts/art/plasma-projectiles/hit_native.py -- "$work/native"
& $blender --background --factory-startup --disable-autoexec factorioRenderingPreset_v4.blend --threads 8 --python-exit-code 1 --python scripts/art/plasma-projectiles/hit_render.py -- $work --quality final
python -B scripts/art/plasma-projectiles/hit_pack.py $work $bundle
python -B scripts/art/plasma-projectiles/hit_glow.py $bundle
python -B scripts/art/plasma-projectiles/hit_publish.py $bundle --mode canonical
python -B scripts/art/plasma-projectiles/hit_preview.py $bundle
python -B scripts/art/plasma-projectiles/hit_publish.py $bundle --mode gallery
python -B scripts/art/plasma-projectiles/hit_test.py $bundle --layered
```

The canonical step updates the original staged descriptors and places a light map beside each original color sheet, including the earlier small-format explosion studies. The 27-tile production candidates use the full 1,760 px cells. The gallery's WebPs composite exported art on terrain. The private Factorio fixture loads the actual sprites and fires the nested area table extracted from the gameplay projectile.

## Playable midnight firing range

Open `D:/ESIR/plasma-night-range/Open Plasma Night Range.cmd` to enter a private Factorio scenario. Each of the six turrets fires one centered shot through a 50-tile lane. Two biters, a tank and a chest sit within its 13.5-tile splash radius. The targets survive for inspection and return to their starting positions and health before the next shot. The hot scar cools for eight seconds before the cold glass takes over.

Use **Fire all six** in **Overview** for a synchronized comparison. Select a lane and use **Fire lane** for one shot, **Close view** for the flight path, or **Impact view** for the target effects and cooling glass. **Reset range** clears settled scars and restores all targets. The scenario freezes time at midnight and uses each family's separate light maps.

Use **Compare** to put the same family in all six lanes. From left to right, the first four lanes show the whole effect at 0.5×, 0.75×, 1× and 1.25×. The last two show a 1× impact with a 0.5× or 1.5× orb and trail. Choose **Overview**, then **Fire all six**. All lanes use the same target arrangement and damage radius. Once the scars settle, select another family or choose **Six families** to restore the original lineup.

Use **Impact pads** while all six lanes are ready to switch between soil, pavement, metal test plate and shoreline. The shoreline keeps the four targets and the settled scar on dry footing. Droplets and soil kickup can appear in the same explosion.

The default range uses [HELIOS 1.0.0](../../../output/plasma-projectiles/library-100/helios-plasma-effects_1.0.0.zip). Setup verifies the ZIP and installs it in the private `helios-plasma-effects_1.0.0` profile. The range reads the turret chassis and icon from ESIR Graphics 1 and the six firing sounds from ESIR Graphics 2. HELIOS requires only base Factorio. All six turrets register their effects through the [public API](public-pack/README.md). These commands test and open the range with the engine pinned in `.codex/esir/factorio-development.json`.

```powershell
python -B scripts/art/plasma-projectiles/night_range.py test
python -B scripts/art/plasma-projectiles/night_range.py open
```

The [full-frame asset pack with trails](../../../output/plasma-projectiles/trails-final/esir-plasma-effect-assets_0.1.1.zip) is 249,444,138 bytes, leaving 555,862 bytes under the 250,000,000-byte budget. It adds 2,322,418 bytes to the approved `motion20` ZIP. Every original sprite and sound is byte-identical, including all 192 explosion poses and 120 cooling-scar poses per family.

Each family adds four 24-frame atlases. The filament loops beneath the orb while detached particles fade in place. Both color sheets and the particle glow use 64 px/tile. The filament glow uses 32 px/tile at the same world size.

Both the blast and the animated scar explicitly set Factorio's explosion height to zero so their sprites align with the cold ground patch. Run `night_range.py open --witness` for native flight and scar captures plus matched accent captures with and without emission. The range restores the targets and returns control after the volley. Run `night_range.py verify` for scar alignment in `ground-player/script-output/range-review/handoff/registration.json`. The historical v0.1.1 accent measurements can be replayed with `trail_verify.py`.

### Terrain light and kickup

`ground_pack.py --small eclipse-engine --small cobalt-undertow --small viridian-thorn` projects the Regular Final impact cache into the scar's 27.5-tile field. Each family contributes one centered grayscale-and-alpha light sprite. Frame selection and the exclusion of the common outer blast shell retain each family's own plume pattern. The remaining three masks use 256 px. The pack's `ground.lua` describes their scales, color palettes and contact points in world tiles.

Each projectile draws Factorio's circular light texture into the light map at the orb's animation pivot. Its 4.4-tile falloff and family color travel with the orb as it rotates. The range handles each impact once. The ground reflection uses one fixed `rendering.draw_light` target per impact, with a short rise and a fading color envelope. The lane owns the temporary light, emission timing and deterministic random generator across save/load. A shared active count returns the controller to its idle path once all lights have expired. Each scheduled patch samples its material at the birth position, then Factorio advances and expires the emitted particles. The ground response finishes ahead of the scar's 480-tick handoff.

The impact light uses Factorio's sprite, color and world-target parameters. Debris leaves each ground contact with a horizontal movement vector, initial height and vertical speed. Its native particle prototype sets the lifetime and fade. [Factorio light rendering](https://lua-api.factorio.com/latest/classes/LuaRendering.html#draw_light) · [Particle emission](https://lua-api.factorio.com/latest/classes/LuaSurface.html#create_particle) · [Particle properties](https://lua-api.factorio.com/latest/prototypes/ParticlePrototype.html)

Use `ground_review.py <fresh-directory>` for the two-family pilot, fixed-exposure resolution comparison, isolated layers and synchronized four-floor volleys. Run `ground_results.py <directory>/ground-player/script-output/ground-review` for the four-floor WebP, pixel checks and hot-to-cold registration. `ground_benchmark.py <benchmark-directory> <review-directory>` reloads the active-volley save and runs the same repeated volley on the preceding and current controllers.

Run `orb_light_review.py <fresh-directory>` to check the flight-light alignment. It records each family on four bearings at three flight speeds, isolates the terrain illumination, and compares its center to a marker at the orb sheet's pivot at 32 px per tile.

### Record the six complete night demos

Run `night_demo_record.py <new-capture-directory>` to fire a synchronized volley in a private copy of the installed range. The camera records each projectile on every flight tick. A second view follows a hit target, then inspects the registered late ember. Run `night_demo_webp.py <capture-directory> --publish` to replace the six films and index at `D:/ESIR/plasma-scar-settling/registered/final/webp`. The encoder verifies all six files before publication, including single-play timing, the decoded orb, filament and detached particles, the settled hold and the strict 10,000,000-byte ceiling.

For the six 720p HELIOS teasers, run `teaser_record.py`, then `teaser_record.py --hits`, then `teaser_films.py` in the same scripts directory. The first take follows each 1× shot through impact and scar settlement. The second fires the same area hit without the covering blast so the close-up shows the victim's matching color and glow layers. Each film has its own strict 10,000,000-byte budget. The local gallery and decode receipts are in `output/plasma-projectiles/helios-teasers/`.

### Build the public graphics library

Run `library_pack.py` to assemble the effects library, measure its ZIP, and apply source-based quality upgrades within the 262,100,000-byte budget. `library_verify.py <fresh-directory>` checks the exact ZIP with independent consumer mods. The builder records the final SHA-256, excluded media and each upgrade in `output/plasma-projectiles/library-100/pack.json`.

The [0.2.2 comparison](../../../output/plasma-projectiles/helios-event/verification.json) covers particle emissions and native light playback. `event-study/bench.py` replays the [0.2.1 benchmark save](../../../output/plasma-projectiles/library-021/particle-benchmark-fixture.zip) with the optimized reference and the event-timer candidate. The [paired timings](../../../output/plasma-projectiles/helios-event/particle-ups.json) record both archive hashes, the shared save hash and six 1,800-tick runs per condition. The public 0.2.2 ZIP packages the same Lua and art as that candidate.

### Option B shockwaves

The private night range uses the existing particle sprites from base Factorio. Each soil impact releases 288 particles on contact, 648 along the moving front, and 216 during fallout. Pavement supplies 806 particles and metal supplies 408. A shoreline samples the tile at each birth position so dry banks shed soil and water throws droplets.

| Impact | Ground motion |
| --- | --- |
| Coronal Rain | Seven staggered drops throw crowns from separate contact points. |
| Occultation | Two banks peel from the bright rim and sweep toward opposite crescent tips. |
| Breaking Wheel | Three clockwise hooks end in tangential skids. |
| Threefold Rupture | The three pilot jets each fork as the front advances. |
| Tidal Rebound | Heavy chips reverse while the lighter dust continues outward. |
| Auroral Bloom | Five unequal pleats spread from a narrow root with visible gaps between their tips. |

The original 96-particle range controller is retained at `D:/ESIR/plasma-night-range/pre-shockwave-mods-v012` for the B/C pilot replay and the paired benchmark. Both sides of that benchmark use the same 0.1.2 asset ZIP.

For daylight ground detail, run `daylight_films.py <new-capture-directory>`, then `daylight_films.py <capture-directory> --export`. The left view shows a live impact at noon. The right replays its ground particles with the same seed, material, birth ticks, and positions at five times the camera zoom. The gallery at `webp/daylight/index.html` includes the six films on soil, pavement, metal plate and shoreline, plus a synchronized six-way WebP on soil at one camera scale. All seven films play at one-third speed.
