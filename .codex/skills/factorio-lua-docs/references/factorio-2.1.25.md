# Factorio 2.1.25 Development Notes

Verified on 2026-11-23 against the installed Steam executable (build 88022),
adjacent base data and bundled documentation. The explicitly refreshed hosted
runtime/prototype JSON matches the bundled copies byte-for-byte; both use format 6.
The index has 18,477 entries, including 149 define groups and 1,415 define values
per stage. Historical caches and native acceptance receipts retain their versions.

## Contracts to check when editing consumers

- **Pipes:** `PipePrototype.circuit_connector`, when supplied, now requires 16
  definitions. Main and frozen `PipePictures` fields use `SpriteVariations`.
  `random_variation_on_create` and `draw_window` both default to true. Recheck
  custom pipe graphics and connector tables before reusing 2.1.24 examples.
  [PipePrototype](https://lua-api.factorio.com/2.1.25/prototypes/PipePrototype.html),
  [PipePictures](https://lua-api.factorio.com/2.1.25/types/PipePictures.html).
- **GUI lifecycle:** `LuaPlayer.opened` also supports `LuaRecord`; `on_gui_opened`
  and `on_gui_closed` can provide an optional `record`. Entity-bound panels must
  continue to distinguish entity opens from other GUI kinds and close stale roots.
  Sprite and sprite-button elements support `opacity`; camera elements support
  `zoom_limits`, updated by assigning the complete limits table.
  [LuaControl.opened](https://lua-api.factorio.com/2.1.25/classes/LuaControl.html#opened),
  [LuaGuiElement](https://lua-api.factorio.com/2.1.25/classes/LuaGuiElement.html),
  [GUI events](https://lua-api.factorio.com/2.1.25/events.html#on_gui_opened).
- **Rendering:** `sprite_width`/`sprite_height` specify dimensions in tiles and
  are mutually exclusive with their respective scale fields. `x_scale`/`y_scale`
  can therefore be nil. Writing `animation_frame` recalculates the offset;
  changing `animation_speed` preserves the current frame, and zero pauses it.
  Offsets are relative to tick zero, and effective speed includes the animation
  prototype's speed. Verify synchronization code against these contracts.
  [LuaRenderObject](https://lua-api.factorio.com/2.1.25/classes/LuaRenderObject.html),
  [LuaRendering](https://lua-api.factorio.com/2.1.25/classes/LuaRendering.html).
- **Selection and logistics:** splitters expose `exchange_input_lines` and
  `exchange_output_lines`; output exchange needs an appropriate filter-icon
  `scale_for_many`. Selection modes can disable `draw_selection_counts`, blueprint
  items can disable `draw_collision_indicators`, and transport lines expose their
  owner-relative `index`. These additions do not imply an ESIR behavior change.
  [SplitterPrototype](https://lua-api.factorio.com/2.1.25/prototypes/SplitterPrototype.html),
  [SelectionModeData](https://lua-api.factorio.com/2.1.25/types/SelectionModeData.html),
  [BlueprintItemPrototype](https://lua-api.factorio.com/2.1.25/prototypes/BlueprintItemPrototype.html),
  [LuaTransportLine.index](https://lua-api.factorio.com/2.1.25/classes/LuaTransportLine.html#index).

## Helper survey and verification boundary

The installed trees contain 25 core lualib modules, 105 Base prototype Lua files,
114 Space Age prototype files, 9 Quality prototype files, 36 Recycler Lua files
(including scenarios), and 12 Elevated Rails prototype files. The selected helper
exports, `meld` semantics and Lua 5.2.1 sandbox guidance were rechecked locally.
Equal file counts do not establish byte identity with the previous release.

Use the development profile for the exact executable and version. Its engine
directory is a junction to Steam, so recheck executable and adjacent base data
after Steam updates. Native test capabilities first appeared in 2.1.24; updating
active suite targets to 2.1.25 does not rerun or upgrade their historical receipts.
Standalone runners with older exact pins need their guards and receipt consumers
ported together before use. This refresh is documentation/tooling evidence, not
full gameplay, graphics, save-upgrade or multiplayer acceptance.
