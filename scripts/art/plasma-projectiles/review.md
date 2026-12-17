# Plasma flight art review

The first and second takes use the same 96-tick clock, gameplay scale, and Regular Final render profile. Frame numbers below use the player's 1–96 frame numbering. Each Quill exchange used the project's generic consultation route and returned a graph marked clean with no diagnostics. The NeXus scenes contain locally adapted versions.

| Candidate | Independent review of the first take | Change in the second take |
| --- | --- | --- |
| The Captive Sun | At frames 16–21 the three arch traces converge into a spike. Several similarly bright patches compete on the face. | Reduce secondary surface highlights, carry a larger white-gold bead to the crest, then separate two cooler pieces across the viewer's sightline. |
| The Eclipse Engine | Through frames 1–8 the crescent reads immediately, but the action stays along its right rim. The dark hemisphere looks stationary through frames 17–33. | Move an asymmetric pink strand across the near hemisphere. Use the native strand's positions to light nearby cells, with a narrow bright center and a wider local falloff. |
| The Shear Star | The broad bands show rotation. Side flecks at frames 13–21 lose their connection to the surface and the right-hand trail straightens around frames 29–37. | Stretch the leading knot along a short curved tangent, retain its warm highlight, and diverge cooler daughter paths after a shared first trajectory. |
| The Fractured Helios | The bright S-shaped seam reads well. At frames 17–25 it is the only visible plate boundary. | Open a second curved seam in two phases. Stagger three droplet launches at its junction, each carrying a different lateral velocity. |

The first 640-pixel volley camera moved past the muzzle before the third launch. The revised 960-pixel view holds the camera through ticks 16–18, then follows the middle projectile. Both terrain strips retain game-scale sprite sizing.

## Final findings

| Candidate | Accepted feature in the final atlas | Minimum transparent margin |
| --- | --- | --- |
| The Captive Sun | The bright bead crests and moves clear to the left in frames 16–23. The arch and surface knot remain identifiable during the turn. | 4 px |
| The Eclipse Engine | A rose-white filament crosses the dark face in frames 1–8 and recedes into the right limb through frames 15–25. Both backgrounds preserve the crescent. | 10 px |
| The Shear Star | The knot grows on the right edge in frames 13–16. A bright amber piece clears the silhouette in frames 19–21, with the purple ion sparks subordinate. | 11 px |
| The Fractured Helios | The fork opens across the face in frames 17–22, exposing the luminous interior at the three-way vent, then closes during the turn. | 11 px |

The independent reviewer passed all four designs, inspected the 95 → 96 → 1 → 2 sequence in each packed atlas and saw three distinct cores in each terrain row at decoded volley ticks 16, 17 and 18. Both MP4s for each design played through at 1× in Edge. The reviewer inspected sampled video frames and lossless ordered poses. Browser playback reported 2–15 dropped frames per 288-frame loop and 2 per 144-frame volley. Independent offline decoding counted the full eight video streams and verified the three cores against the corresponding atlas pixels.

Each clean-reopened Blender presentation showed its matching surface and native particle meshes on all 96 ticks. Each atlas contained 96 distinct RGBA frames. The measured wrap change fell below the 95th percentile of ordinary adjacent-frame changes for all four. The Captive Sun's first optical glow reached the edge of a cell; the final bounded filter retained four pixels of clear padding. These are staged-art and composited-video results.

## Extended collection

Four two-turn NeXus Quill dialogues considered the shell opening, separated auroral leaders, draining arches, and delayed secondary fragments. The replies and their challenges are retained under `output/plasma-projectiles/spectral/quill-*`. The visual reviewer compared all six projected native impacts at ticks 10, 25, and 44. In the first take, Breaking Wheel, Threefold Rupture, and Auroral Bloom spent much of the opening as small, similar kernels. Advancing the native launch curves brought the hooks, three branches, and broad fans into view by tick 25. Sparse peripheral grains broke up each edge. The second projection passed that comparison.

The Cobalt Undertow and Viridian Thorn flight studies were also inspected at the 64-pixel terrain scale. The revised blue face carries two unequal active regions across its folded currents. The green face carries a bright fork across its rotating sails. The reviewer followed both flights through the packed 190 → 191 → 0 → 1 sequence. Each retained its face and orbit through the wrap.

In the packed impact sequences, Coronal Rain's upright plumes spread and fall through ticks 84–144. Occultation's center extinguishes as the open crescent expands. Breaking Wheel sheds six hooked arms into a detached spiral. Threefold Rupture separates its initially joined branches into three crimson fans by ticks 35–44. Tidal Rebound opens its blue center and breaks the shell rim into grains.

Auroral Bloom opens broad green fans through ticks 25–44 and dissolves into a hollow wreath. The independent reviewer passed both new flight sheets and all six impacts on both terrain composites. All six impact sheets have fully transparent first and last frames. Both new flight sheets contain 192 distinct poses.

Each final preview contains one approach and one explosion. All six decoded 240-frame movies showed one contiguous visible burst and a clear end. In Edge, every gallery player reached four seconds after one play event and stayed paused at the end. The second play event occurred on an explicit restart.

## Full splash-radius impacts

At 393,216 particles per impact, the first 27-tile render exposed bands in the outer spray. Hashing each particle coordinate independently broke up the bands. On the next pass, three bursts opened with a sharp cut at three o'clock. Their emission delay used the same value as their angle. Giving delay an independent distribution removed the cut. The reviewer confirmed the fix in the packed images at ticks 15 and 23, then checked that the six silhouettes stayed distinct through tick 53.

Across all six packed sequences, the reviewer measured a peak visible reach of 13.45–13.48 tiles in sixteen directions at an alpha threshold above 12/255. Each final sprite was clear at tick 191. The radius overlays and outer-band density measurements in the full-resolution gallery use the packed sprites.

All six terrain previews and the synchronized comparison played through once to the four-second end in Edge. The reviewer saw no second flare during the fade or clear hold. Offline decoding counted all 240 frames in each film. At 1× the browser reported 2–4 dropped presentation frames per individual film and three in the comparison.

## Ground-contact scar consultations

Six fresh two-turn Quill consultations informed the scar recipes. Rain separates a moving head from its pinned tail. Its first turn supplied a graph and the follow-up supplied advice about tracking emissive color separately. The other five follow-ups returned graphs. The crescent keeps its first contact point fixed under the curling lip. The wheel assigns a different role to sliding chips and deposited ridges. Threefold separates traveling chips from lifted plates. Tidal pins part of the deposited rim during the inward wash. Viridian sets its thin tips while the root still feeds a branch. The production shader and heat fields implement these ideas locally. Native collision witnesses and the rendered passes provide the motion evidence.

The independent Coronal Rain pilot review found clear lanes on both terrains. The last warm bead was difficult to distinguish on concrete at game scale. The production pass extends the local bead's decay while preserving the earlier cooling of the surrounding fissures.

Factorio 2.1.25 tested all six staged factories with small stand-in animation cells. With delay 480, the explosion disappeared at tick 480 and the corpse first appeared at 481. Using delay 479 gave every family a last hot tick of 479 and exactly one cold corpse from tick 480.

The full NeXus run matched 393,216 original particle IDs per family. All 2,359,296 particles contacted the floor. The independent reviewer watched the nine-second ground-deposit film and checked all eighteen full-resolution Cycles key poses on dirt and concrete. Rain retained unequal tapered drips, Occultation an open crescent, the Wheel its hooked spokes, Threefold its three disconnected tears, Tidal an uneven rim, and Bloom notched petal plates. At 7.67 seconds every scar still had a local ember. At eight seconds every glow layer was clear and the glass shape remained.

In the first Coronal terrain film the seven bright plumes continued down and outward past the marks. The contact solve had sampled the ballistic arcs too soon. The registered take anchors each NeXus skid to the matching original particle during its visible descent. The independent reviewer picked seven separate red tips in the original blast at ticks 156 and 168. All seven overlapped the corrected glass. The rightmost tip landed at (+9.9, −4.5) tiles, over local mean glass alpha 0.98. The corrected Cycles body and glow were inspected on both terrains at ticks 144, 156 and 260. In the original tick-168 burst, 80.6% of the red-weighted light falls on the registered mature glass above 28% opacity, up from 10.9% previously.

In the finished Captive Sun WebP the reviewer measured 1.8 screen pixels between the last projectile centre and the first visible burst centre. Three browser captures spanning the final cold hold and the end of playback were identical. The registered Coronal Rain terrain and offset-hit films also completed one playthrough with both scars visible during the second hit.

A private Factorio 2.1.25 fixture loaded the six production scar factories with their real atlas and cold-patch files. Each hot entity remained through tick 479 and exactly one cold patch was present from tick 480. The gameplay-scale media use the exported sprites on composited terrain. The native fixture measures entity timing separately.

The independent reviewer played all six shot-to-scar WebPs in Edge. Each played once for 10.099 seconds and held its cold footprint at the end. The files range from 8,201,914 to 9,135,400 bytes. For each family, three decoded burst poses and the cold footprint matched their source positions with a best offset of zero pixels. All six panels of the synchronized MP4 matched their individual films with zero frames of lag.

For the matching target hits, the NeXus witness retained a stable set of 16,384 particle IDs per family across all 48 poses. Cycles rendered the attached and free populations in separate registered rows. Every color and light atlas decoded back to its intended 16-bit pixels. The hit layers clear on the final pose. The projectile light maps retain smooth motion across their wrap and each full-size blast light map opens and closes transparent.

Factorio 2.1.25 loaded the separate projectile, explosion, and hit layers together. For each family a single native splash reached a biter, a tank, a character, a reinforced chest and a lethal wooden chest once each. The out-of-range control chest retained its health and received no event. The surface animation followed the relocated tank. All five spark pairs, including the fatal contact, persisted in world space, and the engine cleared all four render layers after playback expired.

The independent reviewer played all six 3.5-second WebPs and the synchronized glow film in Edge. The moving biter carried the surface light while sparks stayed behind. The stationary chest held the light over its body. At field scale the brightest part of the blast can briefly obscure an individual hit, so each film also includes a moving close-up, a night view and the isolated hit map.

The updated complete turret-shot WebPs now include the four targets in the same dusk scene as the turret and the registered glass. Edge playback confirmed the muzzle flash, projectile travel, four separate contacts, and the last hot fissure cooling in place in every family. Coronal Rain, The Breaking Wheel and Tidal Rebound briefly obscure some targets at peak spray. Each contact is visible before the spray expands. The full sequences play once for 10.099 seconds and range from 8.05 to 9.20 MB. Each decoded file passed eleven checks against frames with individual contributions removed, and its cold hold stayed visually fixed.
