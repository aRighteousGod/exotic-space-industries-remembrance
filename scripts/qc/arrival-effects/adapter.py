"""Arrival acceptance in a private source copy; never mutate a shared source view."""
from adapters import append_main, read, replace, write


def stage(repo, main, helper, profile):
    if profile.get("arrival_choices"):
        write(helper/"data-final-fixes.lua",'''local enabled=settings.startup["ei-arrival-effects-enabled"].value
assert(enabled==(mods["esir-qc-native-tests"]~="0.0.2"))
for _,variant in ipairs(require("__exotic-space-industries-remembrance__.lib.arrival-effects-manifest").variants) do
 assert((data.raw.sound[variant.sound]~=nil)==enabled)
 for _,layer in ipairs(variant.layers) do assert((data.raw.animation[layer.prototype]~=nil)==enabled) end
end
local beam=data.raw.beam["ei-arrival-classic-beam"]
assert((beam~=nil)==enabled)
assert((data.raw.font["ei-arrival-warning"]~=nil)==enabled)
assert(not beam or (not beam.action and not beam.action_triggered_automatically))
''')
    if profile.get('test_atlas'):
        # Explicit diagnostic profile while production renders are running. Its
        # receipt cannot be used as acceptance of the shipped images or sounds.
        from PIL import Image, ImageDraw
        atlas=Image.new('RGBA',(256,336))
        draw=ImageDraw.Draw(atlas)
        for frame in range(336):
            x=frame%16*16;y=frame//16*16
            draw.rectangle((x,y,x+15,y+15),fill=(frame%256,frame//256*127,255-frame%256,255))
            draw.text((x,y),str(frame),fill='white')
        atlas.save(helper/'arrival-timing.png')
        write(main/'lib/arrival-effects-manifest.lua','''local result={fps=60,frames=288,variants={}}
for _,name in ipairs{"witness-engine","palimpsest","black-suture"} do
 local layers={}
 for _,layer in ipairs{"ground","rear","front","luminous"} do
  for part=0,(name=="witness-engine" and 2 or 1) do
   local key=layer.."-"..part
   layers[#layers+1]={name=key,prototype="ei-arrival-"..name.."-"..key,offset=part*144,frames=part==2 and 48 or 144,render_layer="object"}
  end
 end
 result.variants[#result.variants+1]={name=name,sound="utility/confirm",light_color={.3,.1,.5},layers=layers,
    frames=name=="witness-engine" and 336 or nil,light_phases=name=="witness-engine" and {36,90,168,276} or nil}
end
return result
''')
        write(helper/'data-final-fixes.lua','''for _,name in ipairs{"witness-engine","palimpsest","black-suture"} do
 for _,layer in ipairs{"ground","rear","front","luminous"} do
  for part=0,(name=="witness-engine" and 2 or 1) do
   local id="ei-arrival-"..name.."-"..layer.."-"..part
   local animation={filename="__esir-qc-native-tests__/arrival-timing.png",width=16,height=16,y=part*144,frame_count=part==2 and 48 or 144,line_length=16,animation_speed=1}
   animation.type="animation";animation.name=id
   data:extend{animation}
  end
 end
end
''')
    # Synthetic actor records permit a bounded 16-arrival load in one native engine.
    # They do not establish agreement among sixteen network clients.
    path=main/'lib/arrival-effects.lua'
    body=read(path)
    body=replace(body,'local player = game.get_player(record.player_index)',
        'local player = (storage.arrival_qc_actors or {})[record.player_index] or game.get_player(record.player_index)')
    write(path,body)
    write(helper/'arrival-checks.lua',read(repo/'scripts/qc/arrival-effects/checks.lua'))
    write(helper/'arrival-choices.lua',read(repo/'scripts/qc/arrival-effects/choices.lua'))
    append_main(main,'''\nlocal arrival_qc=require("__esir-qc-native-tests__.arrival-checks")
local arrival_owner=require("lib/arrival-effects")
local arrival_echo=require("lib/echo-codex")
-- --test-save creates a local test player absent from the server checkpoint.
-- Exclude that harness bootstrap from the synthetic cohort's RNG assertions;
-- explicit production entry-callback checks enable the real queue below.
local arrival_original_queue=arrival_echo.queue_arrival
arrival_echo.queue_arrival=function(index)
    if storage.arrival_qc_entry_hooks then arrival_original_queue(index) end
end
remote.add_interface("esir-native-tests", {step=function(tick)
    if arrival_owner.has_due(tick) then arrival_owner.update(tick) end
    return arrival_qc.step(tick,arrival_owner,arrival_echo)
end})
''')
    return {'evidence':'Actual arrival owner, native render handles and scheduler; synthetic actors for 16-way load',
            'configuration_startup_booleans':{'ei-arrival-effects-enabled':False} if profile.get('arrival_choices') else {},
            'parameters':{'diagnostic_timing_atlas':bool(profile.get('test_atlas')), 'choices':bool(profile.get('arrival_choices'))},
            'limits':'Synthetic-cohort RNG excludes the native test runner bootstrap player; explicit entry callback tests use the real queue. Not sixteen network clients; graphical and audio review are separate'}
