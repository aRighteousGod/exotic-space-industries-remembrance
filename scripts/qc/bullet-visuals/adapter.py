"""Run the ESIR flight fixture against the sibling SALVO source manifest."""
import hashlib
import json
import re
from adapters import read, write, replace


def stage(repo, main, helper, profile):
    source=repo/'scripts/qc/bullet-visuals'
    authored=repo/'.codex/esir/asset-generators/bullet-visuals/integration'
    config=json.loads(read(repo/'.codex/esir/factorio-development.json'))
    pack=repo/config['salvo_source']
    inventory=pack.parent/'docs/verification/art-sha256.json'
    hashes=json.loads(read(inventory))
    catalogue=read(pack/'lib/bullet-visual-assets.lua')
    families=re.findall(r'\{key="([^"]+)",ammo="([^"]+)"',catalogue)
    expected=profile.get('expected_families',11)
    if len(families)!=expected:raise ValueError('Incomplete SALVO flight catalogue')
    write(helper/'bullet-families.lua','return {\n'+''.join(
        '{key='+json.dumps(key)+',ammo='+json.dumps(ammo)+'},\n' for key,ammo in families)+'}\n')
    for relative,digest in hashes.items():
        if relative.startswith('graphics/bullet-visuals/') and hashlib.sha256((pack/relative).read_bytes()).hexdigest()!=digest:
            raise ValueError('Shipping atlas differs from its manifest: '+relative)
    setting='data:extend{require("lib/bullet-visual-config").startup_setting_definition()}'
    if setting not in read(main/'settings.lua'):
        write(main/'settings.lua',read(main/'settings.lua')+'\n'+setting+'\n')
    for kind in ('body','effect'):
        scale_setting='data:extend{require("lib/bullet-visual-config").'+kind+'_scale_startup_setting_definition()}'
        if scale_setting not in read(main/'settings.lua'):
            write(main/'settings.lua',read(main/'settings.lua')+'\n'+scale_setting+'\n')
    hook='require("scripts/data-final-updates/ballistic-divergence")'
    candidate=read(main/'data-final-fixes.lua')
    visual_hook='require("scripts/data-final-updates/bullet-visuals")'
    candidate=replace(candidate,visual_hook+'\n','')
    # Match the repository's require spelling while retaining the exact boundary.
    if hook not in candidate:hook="require('scripts/data-final-updates/ballistic-divergence')"
    addition='\nlocal bullet_visual_probe=require("__esir-qc-native-tests__.probe")\nbullet_visual_probe.capture()\nrequire("scripts/data-final-updates/bullet-visuals")\nbullet_visual_probe.verify()\n'
    write(main/'data-final-fixes.lua',replace(candidate,hook,hook+addition))
    for name in ('probe.lua','runtime.lua','physics.lua','data.lua'):
        write(helper/({'runtime.lua':'native-suite.lua'}.get(name,name)),read(source/name))
    if profile.get('foreign'):
        write(helper/'data.lua',read(helper/'data.lua')+'''
local ammo=data.raw.ammo["ei-compound-ammo"]
local delivery=ammo.ammo_type.action.action_delivery
data:extend{{type="projectile",name="esir-bullet-qc-shared-flight",flags={"not-on-map"},acceleration=0,
 collision_box={{-.05,-.25},{.05,.25}},force_condition="not-same",
 animation={filename="__core__/graphics/empty.png",width=1,height=1},
 light={intensity=.01,size=.1,color={1,0,0}},smoke={{name="smoke-fast",frequency=.0625,position={0,0}}},
 action={type="direct",action_delivery={type="instant",target_effects=table.deepcopy(delivery.target_effects)}}}}
delivery.type="projectile";delivery.projectile="esir-bullet-qc-shared-flight";delivery.starting_speed=1;delivery.target_effects=nil
local other=table.deepcopy(ammo);other.name="esir-bullet-qc-unrelated-ammo";data:extend{other}
''')
    if profile.get('capture'):
        write(helper/'native-suite.lua',read(authored.parent/'native_review.lua'))
    if profile.get('alignment'):
        write(helper/'data-final-fixes.lua','''
local families=require("__exotic-space-industries-remembrance__.lib.bullet-visual-assets")
for i,f in ipairs(families) do
 local p=data.raw.explosion["ei-bullet-tracer-"..f.key]
 p.height=(i-1)%3-1
 p.correct_rotation=i>6
end
''')
    fidelity=profile['fidelity'];ballistic=profile['ballistic']
    assert fidelity in ('off','lean','standard') and isinstance(ballistic,bool)
    write(helper/'settings-updates.lua',
        'local s=data.raw["string-setting"]["ei-bullet-visual-fidelity"]\n'
        f's.default_value="{fidelity}";s.allowed_values={{"{fidelity}"}};s.hidden=true\n'
        f'data.raw["bool-setting"]["ei-ballistic-divergence"].default_value={str(ballistic).lower()}\n'
        'data.raw["bool-setting"]["ei-ballistic-divergence"].forced_value='+str(ballistic).lower()+'\n')
    result={'parameters':{'fidelity':fidelity,'ballistic':ballistic,'families':expected,'alignment':profile.get('alignment',False)},
        'evidence':'SALVO shipping atlas hashes and ESIR integration',
        'asset_manifest_sha256':hashlib.sha256(inventory.read_bytes()).hexdigest()}
    if profile.get('capture'):
        result['rendered_output']='bullet-review'
        result['postcheck']='bullet-visuals-review'
    else:result['postcheck']='bullet-visuals-functional'
    return result
