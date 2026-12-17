# Steam logistic and construction bots

Run from the repository root. The source directory defaults to
`$env:USERPROFILE/Documents/Development`. Preparation verifies the SHA-256 of
the four-rotor basket in `steam-logistic-robot.glb` and the forward claw in
`steam-construction-robot.glb`. The pose keys live in the generated Blender
working copies. The renderer uses the repository's Factorio preset.

```powershell
& ./.codex/esir/asset-generators/steam-bots/render.ps1 -Quality final
python -B .codex/esir/asset-generators/steam-bots/pack.py
```

The six 96-pixel-cell atlases, combined prototype snippet, comparison image,
motion review and verification receipt are staged under `output/meshy/steam-bots/`.
The render includes overscan. Packing takes one fixed crop per pass across
both robots, preserving the hull and tool pivots. Release destinations are
under Graphics 6 in `graphics/entities/steam-bots/`.

After promotion, the private graphical fixture checks the shipping sheet
hashes and uses the selected ESIR engine and smoke save to capture a loaded
delivery alongside an active repair. It retains the shots and receipt under
`output/meshy/steam-bots/native/`.

```powershell
python -B .codex/esir/asset-generators/steam-bots/native_review.py
```

Use `native_review.py --flight-yard` for the visible 48-robot scene. Three
powered roboports supply 24 bots of each type. Four delivery lanes replenish,
and two banks of repair targets take turns drawing builders across the yard.
The supervisor records simultaneous flight and retains a screenshot and save
under `output/meshy/steam-bots/flight-yard/`. Close the game normally to release
the private profile.

The flight-yard run retains 144 native frames from one locked camera at five
ticks per frame. Its 1920 × 720 WebP places the yard on the left and each bot in
its own sprite panel. Both rotations hold twice to show the basket and claw.
The encoder checks background registration, decodes every frame against its
source pixels and enforces a 10,000,000-byte ceiling. The clip and verification
receipt are under `output/meshy/steam-bots/showcase/`.

To restyle the clip, pass the retained `fixed-frames` directory to `films.py`.
Use `native_review.py --open-checkpoint <path-to-yard-save>` to reopen the
retained scene.
