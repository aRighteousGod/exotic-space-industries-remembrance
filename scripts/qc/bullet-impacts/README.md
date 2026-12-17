# Bullet impact offline checks

Run from the repository root:

```powershell
& .tools/lua-5.4.8/lua54.exe scripts/qc/bullet-impacts/test_effects.lua
& .tools/lua-5.4.8/lua54.exe scripts/qc/bullet-visuals/test_scale.lua
python -B .codex/esir/asset-generators/bullet-visuals/coherence_pack.py --root output/bullet-impacts/coherence-r1 audit
```

The impact fixture executes the current exotic magazine and effect factories with
synthetic vanilla donors. It covers 162 combinations: three impact styles, three
flight modes, minimum/default/maximum impact scale, instant/owned/foreign delivery
and Bullet Trails absent/present. Two ammo-type branches per family cover 3,564
payloads. It compares Original prototypes exactly and checks status stickers,
muzzle flashes, scorchmarks, damage, trigger gates, offsets, repeat counts,
probabilities, nested/area exclusions and shared foreign projectile ownership.
Custom layers are checked against the generated atlas catalogue. The independent
flight-scale fixture retains its existing body/effect-size checks.

Optional impact-fixture arguments select a staged finalizer and asset table.
For the earlier set with 24-tick Standard hits throughout, supply both paths
and pass `legacy-24` as the third argument. The default checks the individual
Standard durations and the shared 12-tick Lean duration. The host Lua 5.4
fixtures run outside Factorio.

The coherence packer qualifies selected native sources and Ultra GPU renders,
checks the original 16-bit inputs to the piercing grade, and stages all 88
atlases. Its audit checks pair geometry, frame counts, both variants, clear
terminal frames, retained hashes and the two offline Lua fixtures. The
promotion receipt identifies the exact staged files installed in Graphics 6.

The flight-to-contact viewer checks embedded atlas bounds and single, 10-hit/s
and 20-hit/s schedules. The separate `coherence_playback.cjs` check opens the
generated HTML in Edge, records advancing frames on all four grounds and
samples visible contact and terminal pixels at 1× and 4×. The earlier
`full-r1` audit and its simulated-canvas viewer fixture remain documented in
the [original production dossier](../../../.codex/esir/asset-generators/bullet-impacts/README.md#original-custom-set).

No new native Factorio, graphical game, multiplayer, performance, save-transition
or package-deployment evidence is claimed. See the retained run's audit and
promotion receipt for the exact file identities and inspection boundary.
