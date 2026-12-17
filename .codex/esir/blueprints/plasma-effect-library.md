<a id="contract"></a>
# Public plasma graphics library

The standalone asset pack exports native graphics factories at data stage. The pack owns runtime playback for explicitly registered target hits and ground impacts. Consumers own damage, teams, projectile selection and firing. The private night range consumes the same API.

## Implementation sources

- [Public graphics registration](../../../scripts/art/plasma-projectiles/public-pack/lib/graphics.lua)
- [Native cooling scar handoff](../../../scripts/art/plasma-projectiles/public-pack/lib/scar_handoff.lua)
- [Shared playback dispatcher](../../../scripts/art/plasma-projectiles/public-pack/control.lua)
- [Native timer and terrain lights](../../../scripts/art/plasma-projectiles/public-pack/lib/event_native.lua)

<a id="registration"></a>
## Registration

Each consumer selects a family and any subset of flight, explosion, scar, hit and ground. The shared prototype table deduplicates native prototypes across mods. A family-specific mod-data prototype records the union of hit and ground requests. Repeated calls return fresh mutable effect tables. A data-only consumer can use flight, blast and scar with zero playback subscriptions.

Scale 1 retains the original prototype and effect IDs. Other impact sizes have distinct blasts, scar handoffs, lights and ground trigger IDs. Flight size independently keys the detached wake. Hit graphics still fit their target. Each family's registration marker records its ground size variants, allowing the dispatcher to recover them after load or configuration changes. All sizes share the surface timer, pulse schedule and original particle budgets. Each shot samples terrain at its scaled birth positions and applies the same scale to debris motion and gravity.

The scar entry schedules the visible cooling explosion through a one-tick native trigger. This gives directly created scars and projectile impacts the same engine update order. The animation plays 120 poses over 480 ticks, then its native handoff places the full-resolution ground patch at the same position.

<a id="subscriptions"></a>
## Subscriptions and save lifecycle

Initialization and configuration changes rebuild the effect-ID lookup from the final marker prototypes. A nonempty lookup subscribes one script-effect handler. Ground registration also subscribes to surface removal. Ordinary load restores subscriptions from storage. Configuration changes discard impacts whose registration disappeared.

Ground playback compiles each family's ordered particle pulses and normalized anchor directions when its Lua modules load. Each tick, the dispatcher shares terrain classifications among impacts on the same surface. It discards them when the callback returns, so the next tick sees any terrain edits. Saves retain the shot RNG and fractional particle budgets. Rebuilding the schedule preserves the order in which the emitter consumes both.

<a id="native-expiry"></a>
## Event-driven ground playback

HELIOS and the main night range use the event-driven dispatcher. Registration admits a stationary neutral timer with an expiry action and a family-specific native light sequence. Each surface shares one timer among all pending shots. Due-tick buckets retain the original insertion and RNG order. The expiry handler samples current tiles and releases its per-surface state after the final pulse. Clearing or deleting a surface discards its queue before native entities disappear. Native explosions play the 131 nonzero light phases using the existing shaped mask. A migration completes the first outstanding update for an older saved impact and schedules its remaining particle and scripted-light work.

The light begins at the projectile's exact contact point. The dispatcher disables grid snapping and every native light phase permits off-grid placement so fractional coordinates survive the handoff.

## Verification

The independent instrumented Factorio fixture reads the pack's real handler registrations and fires registered and unrelated IDs. It covers installation alone, art-only use, a hit-only consumer, two consumers selecting the same family, simultaneous half-size and full-size impacts across save/load, and removal of both consumers. The native night range fires the original lineup and six size combinations for each family. It checks flight and trail scales, target hits, terrain light placement and whether exactly one cooling or settled scar exists on each tick across the handoff.

The [particle replay fixture](../../../scripts/art/plasma-projectiles/shockwave_parity.lua) compares the ordered particle arguments and final RNG position against a reference ZIP. It covers soil, overlapping impacts on different surfaces and terrain replacement during a volley. The [headless benchmark](../../../scripts/art/plasma-projectiles/particle_benchmark.py) measures simulation time separately from replay parity.
