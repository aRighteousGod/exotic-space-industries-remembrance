"""Verify promoted purge media without applying draft graphics to native prototypes."""
import hashlib
from pathlib import Path


def verify_media(root,catalogue):
    """Pin every expected file inside Graphics7; never copy or repair shipping art."""
    graphics=(Path(root)/'exotic-space-industries-remembrance-graphics-7/graphics').resolve()
    rows=[];seen=set()
    for entry in catalogue['files']:
        path=(graphics/entry['target']).resolve()
        if not path.is_relative_to(graphics) or path in seen:
            raise ValueError('Invalid or repeated shipping media target '+entry['target'])
        seen.add(path)
        actual=hashlib.sha256(path.read_bytes()).hexdigest()
        if actual!=entry['sha256']:raise ValueError('Shipping media differs: '+entry['target'])
        rows.append({'path':str(path.relative_to(root)),'sha256':actual})
    if not rows:raise ValueError('Empty shipping media inventory')
    return rows


def native_assertions(catalogue,lua):
    """Check loaded catalogue and actual prototype paths, without registrar calls."""
    expected=lua(catalogue['purge'])
    paths=lua(['__exotic-space-industries-remembrance-graphics-7__/graphics/'+r['target']
               for r in catalogue['files']])
    return '''local shipped=require("__exotic-space-industries-remembrance__/prototypes/geothermal-purge-assets")
local function equal(a,b)
    if type(a)~=type(b) then return false end
    if type(a)~="table" then return a==b end
    for key,value in pairs(a) do if not equal(value,b[key]) then return false end end
    for key in pairs(b) do if a[key]==nil then return false end end
    return true
end
assert(equal(shipped.purge,'''+expected+'''),"Loaded shipping purge catalogue differs from accepted artwork")
local seen={}
local function collect(value)
    if type(value)=="string" then seen[value]=true
    elseif type(value)=="table" then for _,child in pairs(value) do collect(child) end end
end
collect(data.raw["fluid-turret"]["ei-geothermal-purge-turret"])
collect(data.raw.stream["ei-geothermal-sterilant-stream"])
if shipped.purge.foam and shipped.purge.foam.target_pullback then
    local config=require("__exotic-space-industries-remembrance__/lib/geothermal-config")
    local profile=assert(data.raw["mod-data"][config.purge_foam_profile_prefix.."ei-geothermal-purge-turret"],
        "Shipping purge cosmetic profile is missing").data
    assert(profile.stream=="ei-geothermal-sterilant-stream", "Shipping purge gameplay stream differs")
    local visual=assert(data.raw.stream[profile.visual], "Shipping purge cosmetic stream is missing")
    assert(not visual.action and not visual.initial_action and not visual.created_effect,
        "Shipping cosmetic stream acquired gameplay effects")
    collect(visual)
end
collect(data.raw.explosion["ei-geothermal-foam-splash"])
collect(data.raw.explosion["ei-geothermal-foam-splash-sustained"])
for _,path in ipairs('''+paths+''') do assert(seen[path],"Shipping media is not used by native purge prototypes: "..path) end
log("ESIR_PURGE_SHIPPING_PATHS_VERIFIED")
'''
