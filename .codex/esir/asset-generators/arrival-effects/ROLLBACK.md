# Arrival ritual rollback

The implementation does not change the main mod version. It adds a dedicated
`storage.ei.arrival_effects` owner and retires only queued legacy arrival emissions.
Existing character state, terrain and gameplay entities are not converted.

Before reverting, preserve a copy of any save used for testing. Close the game so
the runtime and prototype files cannot change halfway through loading a save.

1. Revert only the arrival-owned hunks in `lib/echo-codex.lua` and `control.lua`.
   The retained `production-v1/pre-integration/` copies show the exact starting
   content, including unrelated changes already present when this task began.
   Compare those copies with the current files; do not overwrite whole files or
   use a broad Git restore in this dirty worktree.
2. Remove the arrival prototype import from `data.lua`, then the new
   `lib/arrival-effects.lua`, `lib/arrival-effects-manifest.lua` and
   `prototypes/arrival-effects.lua` files. Remove only the new
   `graphics/arrival-effects/` and `sounds/arrival-effects/` subdirectories in
   Graphics 8 after verifying no other feature references them. Remove the main
   mod's Graphics 8 dependency if retiring the companion entirely.
3. Revert the corresponding arrival changelog entry, blueprint changes and native
   test catalogue/adapter additions if rolling back the source implementation.
   The durable visual/audio generators and staging evidence can remain available
   for another implementation attempt.
4. Reopen a copy of the save with the previous arrival implementation. Its old
   short-lived effects can resume on a subsequent entry. Orphaned saved arrival
   data is inert when the new owner is absent; do not delete unrelated `storage.ei`
   data. Any already-running new native render handles have bounded lifetimes and
   disappear by the end of their arrival (336 ticks for the Witness Engine,
   288 ticks for the Palimpsest and the Black Suture).

No installed Blender or NeXus configuration needs reverting for this feature.
Simulation caches, source scenes, lossless audio stems, review captures and WebP
deliverables live outside the shipping mod folders. Keep their manifests and
hashes with the retained production run for reproducibility.
