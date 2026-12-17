--==============================================================================
-- ESIR FILE MAP
-- owns: Hurricane manufacturer animation adapted to the reclamation furnace
-- loaded_by: prototypes/planet-fulgora/scrap-salvage.lua
-- cadence: data stages only
-- storage_roots: none
--==============================================================================
-- blueprint: .codex/esir/blueprints/recycling.md#contract
-- blueprint-ref: .codex/esir/blueprints/recycling.md#salvage
local path = ei_graphics_6_path.."graphics/entities/reclamation-furnace/"
local layers = {}
for _, suffix in ipairs({"animation", "color1", "color2", "color3"}) do
    layers[#layers+1] = {
        filenames = {path.."reclamation-furnace-hr-"..suffix.."-1.png", path.."reclamation-furnace-hr-"..suffix.."-2.png"},
        width = 270, height = 282, line_length = 8, lines_per_file = 8,
        frame_count = 128, animation_speed = 1/3, scale = 0.5, shift = {0,-0.2},
    }
end
layers[#layers+1] = {
    filename = path.."reclamation-furnace-hr-shadow.png", width = 1200, height = 700,
    frame_count = 1, repeat_count = 128, animation_speed = 1/3,
    scale = 0.35, shift = {0,-0.2}, draw_as_shadow = true,
}
return {
    animation = {layers = layers},
    frozen_patch = {
        filename = path.."reclamation-furnace-hr-frozen-2.png", width = 270, height = 282,
        scale = 0.5, shift = {0,-0.2},
    },
    working_visualisations = {{
        fadeout = true, constant_speed = false,
        animation = {
            filenames = {path.."reclamation-furnace-hr-emission-1.png", path.."reclamation-furnace-hr-emission-2.png"},
            width = 270, height = 282, line_length = 8, lines_per_file = 8,
            frame_count = 128, animation_speed = 1/3, scale = 0.5, shift = {0,-0.2},
            draw_as_glow = true, blend_mode = "additive",
        },
    }},
}
