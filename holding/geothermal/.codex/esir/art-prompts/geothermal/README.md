# Geothermal asset provenance

The approved feature uses Meshy volumetric sources, Blender procedural animation and deterministic
Factorio rendering, plus individually generated transparent item, technology and group art.
Models and intermediate renders remain in ignored `output/meshy/geothermal/`. The current
alpha pass accepts retained Meshy models and rendered sprites while deferring pipe artwork
polish. Geothermal sprites, icons and feature sounds now ship in **Graphics 7**; earlier
Graphics 6 references below are historical receipts. On November 5, 2026 the user approved
up to 840 credits for this feature, at 30 credits per textured source. Sources are generated
one at a time. `output/meshy/geothermal/meshy-ledger.json` records submissions and actual costs;
the starting balance was 1,380 credits. No paid remesh, split or animation is included.

## Procedural sound sources

`../../asset-generators/geothermal/generate-sounds.py` creates geological rumble
(5 seconds), mantle pulse (6 seconds), and mantle collapse (1.2 seconds) without
third-party recordings. The fixed PCG64 seed is 741926. Source WAVs, encoded OGGs
and peak/RMS/wrap measurements remain in the pinned staging dossier's `sounds/`.
Graphics 6 receives only the three OGGs. Ambience uses the native environment
volume category, nearest-two aggregation, restrained gain and the cosmetic-effects
switch. Audio never controls hazards. In-game mixing/listening remains unverified.

## Inventory sources and replay

The fourteen requested item/fluid subjects were individually generated with the built-in image
tool on November 4-5, 2026. [The source manifest](item-sources.csv) records selected original
filenames and SHA-256 identities. Originals remain in
`C:/Users/Theorun/.codex/generated_images/01a1a9a9-299d-79d2-87ba-512e29405363/`.
Unique project sources and reviews are retained by pinned protected-evidence run
`40e2124259794403938358dd4c923979`.

Generation brief: one isolated Factorio inventory subject, three-quarter view, upper-left light,
tactile industrial materials, readable at 32 pixels, generous transparent margin, no lettering,
border, scene, checkerboard, ground plane or external shadow. `transparent_background=true`.
The casing upgrades used the previous casing as an edit reference to preserve family geometry.
Service-pack and inert-biomass drafts were edited to remove residual external haze; rejected
originals remain in external generation history. This paragraph records the common brief,
rather than claiming a byte-for-byte transcript of each tool submission.

| Source | Subject |
| --- | --- |
| basic-casing | Thick steel bore tube, bolted coupling, stone-colored sleeve. |
| reinforced-casing | Matching casing with ceramic bands and dark sealing collar. |
| refractory-casing | Layered carbon and pale refractory sleeve, restrained amber staining. |
| abyssal-casing | Dense black tube, nested pale collars, narrow violet inspection seam. |
| cutting-head | Heavy circular cutting crown with separated teeth. |
| service-pack | Sealed maintenance case with gasket, filter and fitting. |
| treatment-compound | Mineral-cleaning droplet in copper reagent colors. |
| binary-working-fluid | Recirculating pale blue/gold thermal droplet. |
| sterilant | Opaque pale droplet, cyan-white internal highlight. |
| containment-membrane | Folded ceramic mesh cartridge in a sealed dark frame. |
| hydrothermal-concentrate | Mineral granules with iron, copper and sulfur flecks. |
| inert-mantle-biomass | Dry dark mineral tissue with ochre folds, no live glow. |
| imprint-gel | Violet ampoule with faint angular internal structures. |
| anomalous-fluid | Dark droplet with a contained white-violet thermal seam. |

Replay deterministic exports with
`powershell -File .codex/esir/asset-generators/geothermal/export-icons.ps1`.
The script verifies source identities, runs the existing icon-prep helper, and emits review
previews plus 128/64/32 strips. `-Promote` copies only those fourteen strips to Graphics 6.
The selected strips were visually reviewed and integrated; in-game menu and recipe presentation
remain separate acceptance gates. The four concentrate grades share source art with separate
native mineral-symbol layers. They feed the existing chunk/purification chains.

Geophysical-surveying concept source: `exec-8c3a9853-7fa3-4786-a530-28191267f0a4.png`, copied
as `geophysical-surveying-concept.png`. It is a composition reference, not a shipping technology
icon: the final principal art and survey-wave overlay must be separate transparent layers.

## Technology principal sources

[The technology manifest](technology-sources.csv) records original identities and the intended
separate symbol family. Replay with `asset-generators/geothermal/export-technologies.ps1`.
Sources use the same external generation directory and protected project staging as item art.
Exports are 512/256/128/64/32 mip strips; native icon layers will compose the separate symbols.
The common generation brief is a square principal illustration of the unlocked machine/process
over an isolated dark geological cutaway, upper-left light, severe industrial materials,
readable at 64 pixels, transparent margin, no text/numerals, diagram overlays, scene, haze,
outer shadow or background plane. Each source was generated separately with alpha requested.

| Technology | Principal subject |
| --- | --- |
| Geophysical surveying | Brass recording drum and ground probes over layered rock. |
| Exploratory boring | Braced derrick, short test bore and extracted core. |
| Steam extraction | Pressure wellhead and small steam engine over shallow heat. |
| Reservoir circulation | Paired production/return wells and separate exchanger circuits. |
| Well servicing | Filter canisters, dosing manifold and maintenance locker. |
| Reservoir tomography | Organized dark-alloy sensors over exposed fault planes. |
| Binary conversion | Enclosed turbine and separate recirculating working-fluid loop. |
| Mineral recovery | Filter press and mineral collection tray over a brine-bearing layer. |
| Enhanced geothermal systems | Advanced gantry and controlled hot-rock fracture network. |
| Sealed circulation | Armored bore head with buried continuous U-tube. |
| Subcrustal thermobiology | Armored sample cylinder, dormant black/ochre/violet cyst and sterilant. |
| Intrusion drilling | Refractory lance tower with concentric shields reaching an incandescent intrusion. |
| Industrial heat | Refractory bore cap, four heat lugs and insulated heat-pipe receiver. |
| Subcrustal containment | Paired ceramic pylons, sealed cap and membrane barrier over dormant roots. |
| Deep thermal confinement | Three insulated quench vessels, redundant return loops and reinforced deep casing. |
| Abyssal tomography | Armored probe identifies separate thermal, anomalous and biological horizons. |
| Abyssal access | Containment derrick, handling arms and sealing jaws above a deeply cased shaft. |
| Anomalous conversion | Enclosed separator, turbine, heat-recovery rings and return purification. |
| Contained cultivation | Sealed glass bioreactor, feed locks and armored sterilization jacket around mantle tissue. |
| Assimilation studies | Imprint-gel ampoule, membrane cartridge and contained living pump imitation. |

The surveying principal was edited to remove baked survey-wave symbols. The mineral-recovery
principal was edited to remove surrounding haze. Intrusion drilling was edited only to restore
the cropped top cap and provide a complete transparent margin; anomalous conversion received
the same framing correction. Rejected concepts remain in
external generation history and are not shipping art. Final in-game review remains separate.

[Six symbol sources](symbol-sources.csv) are separate 128/64/32 strips: amber survey arcs,
amber/cyan circulation arrows, a drill tip above a thermal boundary, a ceramic containment
ring, an ochre-edged mantle root, and a gear merging into roots. Each was generated separately
as a bold front-facing pictogram with transparent margin, upper-left bevel light, and no text,
scene or badge. The survey symbol received a transparency-cleanup edit. RGB haze visible in
the generator's display is outside its alpha silhouette; exported alpha previews were checked.
The replay script verifies and exports these layers after the twenty principal illustrations.
`review-technologies.py` composes the same native layer scales at 128 and 64 pixels into a
staged contact sheet. All twenty compositions were inspected before promotion. This export
review is not a rendered in-game research/menu acceptance receipt.

## Additional inventory sources

On November 5, eleven additional public inventory sources were generated one at a
time with the built-in image tool, copied into the protected geothermal staging
directory, and exported to 128/64/32 strips. Their source hashes and original
filenames are in `item-sources.csv`. Source and 128-pixel previews were inspected.
Integration and in-game review follow the active native test run.

| Source | Subject |
| --- | --- |
| core-sample | Layered drilled rock cylinder in a weathered steel sampling cradle. |
| deep-completion | Nested carbon and refractory sealing collars inside a four-bolt clamp. |
| bore-cap | Squat bolted steel lid, lifting eye and pale ceramic gasket. |
| rescue-tool | Powered maintenance gripper, insulated handles and a cyan service cartridge. |
| emergency-purge | Pale cleaning canister, steel cage, top valve and cyan inspection window. |
| dormant-sample | Dry black and ochre mineral specimen in a thick-glass insulated vial. |
| live-mantle-material | An edit of the inert fragment with supple ochre layers and internal violet veins. |
| breach-residue | Angular black glassy slag with pale crust and muted violet mineral seams. |
| brine | Amber-brown mineral-rich droplet with contained sediment and salt crystals. |
| sealed-working-fluid | Slate-blue/silver droplet with a broad pale closed-loop curve. |
| thermal-carrier | Dense graphite droplet with an internal amber thermal band. |

The common brief specifies one isolated inventory subject, a strong three-quarter
silhouette, upper-left light, tactile industrial materials, readability at 32 pixels,
transparent margins and background, and no text, border, scenery, ground, cast shadow
or external haze. Per-source JSON files retain the submitted prompts where present.
The live-material edit references the accepted inert-biomass source directly.

Two stimulation-pack generation attempts were rejected by the image tool's output
moderation. Their request IDs were `4d098e64-14e6-4fde-b9f2-215fbb8bf426` and
`673bed97-a3c6-4344-a808-411b9d22efc7`. The first requested an industrial pressure
charge kit, and the second requested a hydraulic pressure kit. No output image
was retained. Its planned inventory presentation composes the accepted reinforced
casing source with the existing explosives ingredient icon through native icon layers.

## Category icon generation

Built-in image generation, transparent background, 2026-11-04. Prompt: isolated geothermal
category icon, steel bore collar, layered-rock cutaway, amber thermal seam, two circulation
pipes, industrial silhouette readable at 32 pixels, upper-left light, steel/ceramic/amber,
transparent margin; no text, border, scenery, checkerboard, ground or external cast shadow.

Original: `C:/Users/Theorun/.codex/generated_images/01a1a9a9-299d-79d2-87ba-512e29405363/exec-99da34b2-8a26-4a67-8f57-158d7e50715d.png`.
Project source: `output/meshy/geothermal/geothermal-group-source.png` (original alpha retained).
Exported with `esir-item-icon-prep/scripts/build_factorio_item_icon.py` to the staged
`geothermal-group-strip.png` and `geothermal-group-128.png`. The inspected 128-pixel preview
was copied to Graphics 6 `graphics/other/geothermal-group.png`. Retain the source and final
artwork; they are not disposable QC scratch.

## First concrete generation request

Asset: survey station, 3×3 tiles. Meshy 7.1 text-to-3D preview, standard geometry, 30,000 target
triangles, bottom origin, GLB output, followed by 4K textured refine with PBR. Preview 20 credits
plus refine 10 credits = **30 credits**. No paid remesh, split, rigging or animation is needed;
Blender owns drum/probe motion and light masks. A maximum of 28 source generations would cost
840 credits; derivatives reduce this count, and retries require unused approved budget.
The actual submitted preview prompt is kept below, within the API's 600-character limit.

> Isolated industrial geothermal survey station for Exotic Space Industries: Remembrance, 3x3 tile footprint. Low tripod geophones around a brass recording drum and weighted ground-contact probe, compact drill-fluid power enclosure. Weathered oxidized steel, ceramic insulation, restrained brass and amber. Severe functional engineering, thick structure, high orthographic readable silhouette. Flat foundation, ground origin. Distinct drum, probe and valve parts. No people, terrain, lettering, logos, smoke, background or baked shadow. Non-emissive base, separate luminous parts.

## Shared machinery direction

Create one isolated, production-ready 3D game asset for an industrial geothermal installation in
Exotic Space Industries: Remembrance. Severe functional engineering, thick load-bearing structure,
readable silhouette from a high orthographic camera, weathered steel and ceramic insulation,
restrained material colors, clear pipe collars and maintenance access. Ground-level origin and
flat foundation. Separate rotating, reciprocating, valve, fan, and luminous components where
applicable. No surrounding landscape, people, lettering, logos, baked smoke, baked cast shadow,
or background objects. Mechanical function must remain legible at small sprite scale. Preserve
the specified footprint and pipe-port locations. Supply a textured GLB with non-emissive base
materials and separately identifiable emissive parts.

| Source family | Footprint | Subject and separable motion |
| --- | --- | --- |
| Survey station | 3×3 | Tripod geophones, recording drum, weighted probe; drum rotation and probe pulse. |
| Thermal boring rig | 7×7 | Braced derrick, rotary table, winch, rod rack and fluid manifold; spindle/carriage. |
| Advanced rig derivative | 7×7 | Enclosed twin-rail gantry, automatic casing rack, ceramic collar; carriage/casing feed. |
| Thermal lance | 9×9 | Refractory tower, concentric shields and central lance; shield/lance movement. |
| Abyssal rig derivative | 9×9 | Black shaft, segmented collars, handling arms, sealing jaws; jaws/collars. |
| Production wellhead | 3×3 | Pressure flange, large hot outlet, guarded wheel, amber slit; valve. |
| Reinjection derivative | 3×3 | Downward return manifold, accumulator and ceramic inlet. |
| Sealed-loop derivative | 3×3 | Protected concentric inlet/outlet, sealed cap, no exposed vent. |
| Heat-export derivative | 3×3 | Four heat lugs, refractory ribs, no fluid mouth. |
| Exchanger | 5×5 | Two separate circuits, mineral-stained brine bundle, clean insulated water manifold. |
| Binary turbine | 7×5 | Enclosed rotor hall, receiver, return condenser, paired fans. |
| Condensing turbine | 5×3 | Horizontal rotor, conspicuous lower condenser and water return. |
| Service skid | 3×3 | Filter canisters, dosing piston, sealed parts locker. |
| Relief/collector | 3×3 | Pressure chimney, valve block, removable capture hood and bypass. |
| Containment pylon | 2×2 | Anchored ceramic rings and protected luminous core. |
| Sterile barrier | 1×1 | Armored membrane wall, cartridge, joining edges, no baked hologram. |
| Purge turret | 3×3 | Rotating spray nozzle, twin reservoirs, separate neutral ownership trim. |
| Quench assembly | 5×5 | Three expansion vessels, isolation valves, redundant return loops. |
| Anomalous separator/converter | 7×7 | Split vessel, narrow inspection chamber, heat rings and quench plumbing. |
| Cultivation vessel | 5×5 | Armored sealed bioreactor, segmented glass, feed locks, separate contained organism. |

## Shared Bloom direction

One isolated non-humanoid industrial-horror organism for a top-down factory game. Mineral-black
tissue, ochre membranes, pale ceramic-like plates, restrained violet veins, heavy readable
silhouette, no human anatomy or face. Adaptation to pressure, heat and consumed machinery.
Separate major deforming lobes, feeding tendrils and luminous regions. No landscape, text,
smoke or baked shadow.

| Source | Footprint | Subject |
| --- | --- | --- |
| Root heart | 5×5 | Pressure-swollen chamber gripping a ruptured bore with thick radial roots and industrial fragments. |
| Growth node | 2×2 | Mineral cyst, three feeding tendrils and pulsing pore. |
| Scavenger | 1×1 | Six short gripping limbs, blunt mineral cutter and flexible rear sac. |
| Carrier | 2×2 | Heavy plated mound, gripping limbs and two protected resource sacs. |
| Siphon | 3×3 | Living pump manifold, muscular loops, hard intake and swallowed pipe valves. |
| Brood loom | 5×5 | Ribbed assembler imitation, extrusion chamber and tendril gantries. |
| Furnace organ | 4×4 | Ceramic armored furnace, glowing throat and attack vents. |
| Encasement kit | modular | Root bands, opaque membranes, partial shells for small/medium/large machinery, four stages. |

## Render contract

Static port-bearing machines: four orientations. Working/organ loops: 32 frames. Mobile units:
16 directions, separate 16-frame move and attack cycles. Separate base, shadow, glow and relevant
ownership masks. Use the local Factorio preset and framing checks. Steam/dust/quake/growth
particles are native effects. Building inventory icons derive from the approved model.
Item icons export to the existing 128/64/32 mip strip; technology sources are 512 pixels with
mipmaps. The Geothermal group icon is a distinct transparent 128×128 PNG named
`geothermal-group.png`, reviewed beside Nuclear and Alien at two UI scales.
