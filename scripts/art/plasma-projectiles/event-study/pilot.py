"""Compare custom mask projection from ExplosionPrototype.light and LuaRendering.draw_light."""
from pathlib import Path
import json,os,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from night_range import ENGINE,REPO
from ground_benchmark import run
from build import BASE
OUTPUT,FILE=BASE.parent,BASE.name
root=REPO/"temp/helios-event-r1/pilot"
mods=root/"mods"
fixture=mods/"helios-pilot_0.1.0"
scenario=fixture/"scenarios/test"
scenario.mkdir(parents=True,exist_ok=True)
(scenario/"control.lua").write_text("-- pilot")
(scenario/"description.json").write_text('{"order":"a"}')
if not (mods/FILE).exists():os.link(OUTPUT/FILE,mods/FILE)
(fixture/"info.json").write_text(json.dumps(dict(name="helios-pilot",title="HELIOS optics",author="ESIR",version="0.1.0",factorio_version="2.1",dependencies=["base","esir-plasma-effect-assets"])))
(mods/"mod-list.json").write_text(json.dumps({"mods":[dict(name=n,enabled=n in ("base","helios-pilot","esir-plasma-effect-assets")) for n in ("base","space-age","elevated-rails","quality","helios-pilot","esir-plasma-effect-assets")]}))
(fixture/"data.lua").write_text('''
local file="__esir-plasma-effect-assets__/captive-sun/captive-sun-ground.png"
data:extend{{type="sprite",name="pilot-light",size=256,flags={"light"},filename=file}}
for i,scale in ipairs{1,3.4375,1,3.4375} do
    local light={type="oriented",picture={filename=file,size=256,scale=scale,flags={"light"}},
        size=i<3 and 1 or 3.4375,intensity=.83,color={.97,.88,.23},minimum_darkness=.13,add_perspective=false}
    data:extend{{type="explosion",name="pilot-"..i,flags={"not-on-map"},height=0,
        light_intensity_factor_initial=1,light_intensity_factor_final=1,light_size_factor_initial=1,light_size_factor_final=1,
        animations={{filename="__core__/graphics/empty.png",width=1,height=1,animation_speed=.01}},light=light}}
end
''')
(fixture/"control.lua").write_text('''
local start,s,subject
script.on_event(defines.events.on_tick,function(e)
 local p=game.get_player(1)
 if not p then return end
 if not start then
   start=e.tick;s=game.create_surface("optics",{default_enable_all_autoplace_controls=false})
   p.set_controller{type=defines.controllers.spectator};p.teleport({0,0},s)
   s.request_to_generate_chunks({0,0},2);s.force_generate_chunk_requests()
   local tiles={};for x=-45,45 do for y=-45,45 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end;s.set_tiles(tiles,true,true,true)
   s.daytime=.5;s.freeze_daytime=true;return
 end
 local age=e.tick-start-1
 local i=math.floor(age/6)
 if i>=6 then if age==36 then helpers.write_file("pilot/done.json","{}",false) end;return end
 if age%6==0 then
  if subject and subject.valid then subject.destroy() end
  if i==1 then subject=rendering.draw_light{sprite="pilot-light",surface=s,target={0,0},scale=3.4375,intensity=.83,color={.97,.88,.23},minimum_darkness=.13}
  elseif i>=2 then subject=s.create_entity{name="pilot-"..(i-1),position={0,0}} end
 elseif age%6==3 then
  game.take_screenshot{player=p,surface=s,position={0,0},resolution={512,512},zoom=.5,show_gui=false,hide_clouds=true,hide_fog=true,force_render=true,path="pilot/"..i..".png"}
  game.set_wait_for_screenshots_to_finish()
 end
end)
''')
write=root/"write"; write.mkdir(exist_ok=True)
cfg=root/"config.ini"; cfg.write_text("[path]\nread-data="+(ENGINE.parents[2]/"data").as_posix()+"\nwrite-data="+write.as_posix()+"\n[graphics]\nfull-screen=false\ntexture-compression-level=high-quality\n")
out=write/"script-output/pilot"; (out/"done.json").unlink(missing_ok=True)
run([str(ENGINE),"--config",str(cfg),"--mod-directory",str(mods),"--disable-audio","--load-scenario","helios-pilot/test","--window-size","900x650"],root/"run.log",out/"done.json")
from PIL import Image
import numpy as np
def pix(i):return np.asarray(Image.open(out/f"{i}.png").convert("RGB"),dtype=np.int16)
floor,ref=pix(0),pix(1)
print("ref energy",abs(ref-floor).sum())
for i in range(2,6):
    test=pix(i)
    print(i,abs(test-floor).sum(),abs(test-ref).max(),abs(test-ref).sum(),flush=True)
