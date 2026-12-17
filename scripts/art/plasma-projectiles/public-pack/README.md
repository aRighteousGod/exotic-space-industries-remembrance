# HELIOS (High-Energy Library of Impacts, Orbs, and Scars)

Give a Factorio projectile a glowing orb and particle trail, or use the full explosion, target hits, and cooling scar. Supports Factorio 2.1.25 and later in the 2.1 series.

Add `"helios-plasma-effects >= 1.0.0"` to your mod's `dependencies` in `info.json`. Both examples below run in your mod's data stage, before you pass your projectile to `data:extend`. The pack handles playback. Your mod owns targeting, radius, damage, speed and sound.

## Give an existing projectile a glowing trail

```lua
local plasma = require("__helios-plasma-effects__.lib.graphics")
local fx = plasma.register("captive-sun", {"flight"})
projectile.animation = fx.flight.animation
projectile.smoke = fx.flight.smoke
```

Flight includes the orb, centered light, rotating filament and detached particles. Assigning these fields replaces the projectile's previous animation and smoke.

## Scale a projectile and its impact

Pass an options table as the second argument to `register`. All six families support the same options.

```lua
local plasma = require("__helios-plasma-effects__.lib.graphics")
local small = plasma.register("captive-sun", {scale = 0.5})
local artillery = plasma.register("captive-sun", {scale = 1, flight_scale = 0.5})
local trail = plasma.register("cobalt-undertow", {components = {"flight"}, flight_scale = 1.25})
```

`scale` defaults to 1 and multiplies the visible blast, terrain light, shockwave and both stages of the scar. The orb, halo, filament and detached trail particles inherit that value. `flight_scale` sets their **absolute** multiplier: `scale = 2, flight_scale = 0.5` gives a half-size projectile and double-size impact. Use finite, positive numbers. Omitting `components` selects all five effects. Existing calls, including component lists such as `{"flight"}`, retain their original size.

Different sizes of one family can coexist across weapons and mods. They reuse the same graphics. The original blast was authored for a 13.5-tile splash radius; use `scale = 0.5` to match a 6.75-tile splash. Your mod sets damage and radius. Animation timing and scheduled particle budgets stay fixed; the terrain at each scaled emission point determines the debris. Target-hit flashes continue to fit the victim.

## Add the full impact to existing area damage

```lua
local plasma = require("__helios-plasma-effects__.lib.graphics")
local fx = plasma.register("cobalt-undertow")
projectile.animation = fx.flight.animation
projectile.smoke = fx.flight.smoke

-- Both variables refer to your own lists of instant-delivery target effects.
-- area_effects runs once per victim. impact_effects runs once at the point of impact.
table.insert(area_effects, 1, fx.hit)
for _, effect in ipairs(fx.impact_effects) do
    table.insert(impact_effects, effect)
end
```

See [the complete data-stage example](examples/data.lua) for the two lists in a working projectile definition. Put the hit effect before damage so a lethal hit still plays its sparks. Put the terrain effect on the outer delivery so it fires once per impact, including shots that hit empty ground.

| Family ID | Projectile | Explosion |
| --- | --- | --- |
| `captive-sun` | The Captive Sun | Coronal Rain |
| `eclipse-engine` | The Eclipse Engine | Occultation |
| `shear-star` | The Shear Star | The Breaking Wheel |
| `fractured-helios` | The Fractured Helios | Threefold Rupture |
| `cobalt-undertow` | Cobalt Undertow | Tidal Rebound |
| `viridian-thorn` | Viridian Thorn | Auroral Bloom |

## Components and runtime cost

`register(id, components)` accepts any combination of the names below. Omitting the list selects all five. Registrations from multiple mods accumulate. Each call returns fresh tables you can edit for your own projectile.

| Component | Returned value | Playback |
| --- | --- | --- |
| `flight` | `fx.flight.animation`, `fx.flight.smoke` | Native looping orb and trail |
| `explosion` | `fx.explosion` | One-shot blast with 192 poses |
| `hit` | `fx.hit` | Target-bound flash and sparks |
| `scar` | `fx.scar` | 120 cooling poses over 480 ticks, then a settled ground patch |
| `ground` | `fx.ground` | Shaped terrain light and family-specific shockwave |

`fx.impact_effects` contains the selected explosion, scar and ground effects in playback order. The hit effect belongs on your area delivery. Each ground effect can emit 1,152 particles on soil, 806 on concrete, or 408 on metal. Mixed terrain samples each particle's birth tile.

Requiring the module alone registers nothing. Flight, explosion and scar use engine playback. Registering hit or ground enables a single pack-owned script-effect listener. Ground impacts share one expiring timer per active surface for particle releases. Factorio plays the shaped terrain light at the exact impact position through its fade. The pack uses no tick handler. Each pulse samples the current terrain, so replacing a tile on the emission tick can change the debris. Active impacts resume across save and load. Consumers using this API need no `control.lua`.

The original low-level family modules remain available. Their legacy hit IDs still use the original caller-owned playback convention. Use the public helper's returned triggers together when adopting this API.

## Credits and license

The ESIR plasma project supplies the six projectile, trail, impact, hit and scar sequences and their emission maps. Consumers supply their own turret art and firing sounds. The thumbnail combines the six projectile sprites with an AI-generated magazine backplate. Native terrain particles reference art supplied by the installed base game. The package declares GPL-3.0-or-later. See [LICENSE.md](LICENSE.md).
