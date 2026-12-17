# Scrap salvage icon direction

The shipping palette uses distinct casing colors and silhouettes so the
salvage items remain recognizable on belts. This is the maintained direction for
future variants; exact generated source paths and hashes remain in the protected
feature evidence, run `6701726c6e8b4611a9120dcc81709480`.

## Prompt template

Create one isolated Factorio inventory item: a worn industrial [OBJECT], viewed
from a consistent three-quarter isometric angle, lit from the upper left. Use
[PALETTE] across large, readable surfaces and [SILHOUETTE] for its outer shape.
Keep the machinery concrete and intelligible: broken housings, exposed gears,
wound conductors and fractured metal. Preserve clean negative space. Transparent
background; no floor, cast ground shadow, labels, text, frame or other objects.
The object must remain distinct at 32 pixels and on a crowded belt. Avoid making
every object the same blue-gray casing with a red indicator.

| Object | Broad palette | Silhouette |
| --- | --- | --- |
| Seized drive unit | Orange, black, cream | Compact motor and exposed gearing |
| Burnt storm regulator | Deep violet, icy cyan | Tall twin-coil regulator |
| Crushed control cabinet | Forest green, white | Upright open cabinet |
| Buckled traverse carriage | Yellow, black, white | Long, low bent carriage |
| Stalled pneumatic controller | Crimson, cream | Dense valve block with a gauge |
| Gear cassette | Blue, silver | Round cluster of exposed gears |
| Winding pack | Copper, ivory, graphite | Upright spool of conductor |
| Power cradle | Lime, black | Low tray with cylindrical contacts |
| Logic rack | Magenta, cyan | Open rack of circuit trays |
| Structural cage | White, gray | Hollow rectangular frame |
| Lattice cartridge | Cyan, black | Long open lattice |
| Pressure sequencer | Brass, dark brown | Horizontal row of valves |
| Iron scrap | Rust red, dark brown | Jagged, irregular cuttings |
| Steel scrap | Bright silver, dark gray | Broad folded metal ribbons |

Prepare transparent 128/64/32 horizontal mip strips through the repository's
item-icon helper. Review both the small icons and an actual belt capture. Retain
natural metal highlights without allowing them to erase the broad color cue.

## Shared secondary finds, 23 November 2026

Generated with the built-in image tool, one transparent asset per prompt. The
protected source art and icon receipts are in run
`f6c8c694ec8c4b59bc48f0736f45b8b7`, under
`output/scrap-secondary-finds-2026-11-23`. Shipping icons use the same 128/64/32
strip format. Static review includes dark and light surfaces at actual mip sizes;
this extension does not claim a new native belt capture.

Each exact prompt joins this prefix, the subject below, and the common suffix:

```text
Use case: stylized-concept. Asset type: one finished Factorio inventory icon for ESIR industrial scrap salvage. Subject: [SUBJECT] Style: detailed rendered game sprite, tangible worn industrial materials, consistent three-quarter isometric view from above, strong upper-left lighting, restrained realistic finish. Isolated single centered item filling about 80% of a square canvas with clean padding, readable at 32 pixels, strong outer silhouette and broad color blocks. Genuinely transparent background and clean alpha. No ground, floor, ground shadow, text, labels, border, watermark, extra objects, spark effects or glow. This is shippable item art, not a diagram or concept sheet.
```

- **fused-contact-strips**: a small fused copper electrical contact comb: four thick bent parallel copper fingers joined to a short blackened bar, one broken finger. Broad warm orange copper faces, charcoal scorch marks, a little verdigris, angular comb silhouette.
- **scored-glass-scrap**: a compact overlapping group of three chunky angular cyan industrial glass shards, one thick triangular shard upright, chipped beveled edges, scratched broad faces. Saturated aqua/cyan translucent glass with very pale crisp edge highlights. Clearly broken shards, no frame.
- **cracked-ceramic-spacers**: three thick chalk-white ceramic insulating rings with broad terracotta fracture faces, one ring broken open like a C and two stacked unevenly, a little industrial grime. Distinct circular holes, warm white dominant surfaces, no metal housing.
- **carbonized-sealant**: a compact tangled pair of thick curled industrial gasket strips, irregular C-shaped loops of black carbonized rubber with broad amber ochre exposed inner edges and peeling char. A readable coiled ribbon silhouette, rugged dry material, not liquid.
- **spent-carbon-media**: a compact cluster of five chunky spent activated carbon filter pellets, different short cylinder orientations, graphite-black porous sides with crisp silver-gray rim highlights and a pale dusty chipped end. Keep five clearly readable chunky pellets, no bag or container.
- **fouled-steel-mesh**: one folded silver steel filter mesh with large visibly open diamond perforations, bent into a broad zigzag ribbon, dark greasy deposits along one edge. Bright steel highlights, dark holes, some brown fouling. Distinct perforated accordion silhouette, not solid sheet metal.

The maintained flowchart renderer is
`../asset-generators/scrap-salvage/render_flow.py`. Run it with `--output` pointing
to a new registered evidence directory; it checks that every current salvage item
is represented and that the WebP stays below 10 MB.

