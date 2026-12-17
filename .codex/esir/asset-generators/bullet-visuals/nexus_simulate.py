"""Fresh native particle/volume recipes for the approved ammunition redesign.

Run through normal Blender's MCP/event loop. NeXus integrates particle positions
and produces trail history and fluid grids; no renderer reconstructs their motion.
Each immutable revision owns its recipe, native cache and independent exports.
"""
from pathlib import Path
from contextlib import nullcontext
import hashlib
import importlib
import json
import math
import sys

import bpy

SKILL=Path.home()/'.codex/skills/blender-nexus/scripts'
sys.path.insert(0,str(SKILL))
import nexus_runtime as nx
import nexus_transfer as transfer
import nexus_shapes
import nexus_witness
import nexus_trail_export

PERIODS=(48,72,96,120)


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,default=str)+'\n',encoding='utf-8')


def emitter(name,location,rate=60,life=8,speed=0,radius=.012,pulse=0):
    settings={'ID_NX_EMITTER_BIRTHRATE':rate,'ID_NX_EMITTER_SPEED':speed,
        'ID_NX_EMITTER_SUBFRAME_EMIT':False,
        'ID_NX_EMITTER_SPEED_VAR':0,'ID_NX_EMITTER_RADIUS':radius,
        'ID_NX_EMITTER_SHAPE_RECT_W':.002,'ID_NX_EMITTER_SHAPE_RECT_H':.002,
        'ID_NX_EMITTER_SHAPE_ROTATION':'Y_NEG','ID_NX_EMITTER_FULL_LIFETIME':False,
        'ID_NX_EMITTER_LIFETIME':life,'ID_NX_EMITTER_LIFETIME_VAR':0,
        'create_point_cloud':True,'point_cloud_props':'ALL'}
    if pulse:settings.update(ID_NX_EMITTER_EMITTYPE='PULSE',ID_NX_EMITTER_PULSE_START=2,
        ID_NX_EMITTER_PULSE_LENGTH=1,ID_NX_EMITTER_PULSE_INTERVAL=pulse)
    return {'name':name,'type':'NX_EMITTER','location':location,'settings':settings}


def trail(name,sources,length,width):
    return {'name':name,'type':'NX_TRAIL','settings':{'trail_display':'SPLINES',
        'trail_emitters':[{'obj':{'object':source},'trail_algorithm':'NO_CONNECTIONS',
            'trail_full_scene':False,'trail_length_mode':'TIME','trail_length':length,
            'trail_frame_sampling':1,'trail_spline_type':'LINEAR','trail_thickness_mode':'VALUE',
            'trail_thickness_value':width,'trail_color':(.06,.28,1,1)} for source in sources]}}


def arc_recipe(period,fork_age=4):
    objects=[]
    for i,side in enumerate((-1,1)):
        for child in (False,True):
            strength=1. if side<0 else .70
            # The first published native point follows one integration step.
            # Cancel that launch displacement so independently scaled effects
            # start at the body origin, including body .25 / effect 2.
            origin=(-side*.9*strength/60.,.4*strength/60.,0.)
            source=emitter(f'Arc_Root_{i}_{int(child)}',origin,rate=60,
                life=6 if child else 8,radius=.010 if child else .020,pulse=8)
            source['settings'].update(ID_NX_EMITTER_PULSE_START=2+i*4,ID_NX_EMITTER_SHOT_COUNT=1)
            source['script_role']='ARC_'+('LEFT_' if i==0 else 'RIGHT_')+('CHILD' if child else 'PARENT')
            objects.append(source)
    sources=[o['name'] for o in objects]
    for name,role,width in [('Arc_NativeTrails','base',.026),('Arc_NativeCore','glow',.009)]:
        output=trail(name,sources,7,width)
        for i,source in enumerate(output['settings']['trail_emitters']):
            source['trail_thickness_value']=width*(.68 if i%2 else 1.)*(1. if i<2 else .70)
        objects.append(dict(output,render_role=role))
    code=f'''float age=particle.time*60.0;
float side=(particle.emitter==__ARC_LEFT_PARENT__ || particle.emitter==__ARC_LEFT_CHILD__) ? -1.0 : 1.0;
bool child=(particle.emitter==__ARC_LEFT_CHILD__ || particle.emitter==__ARC_RIGHT_CHILD__);
// Quill's bounded birth-event pattern, adapted to the native planar sources.
// No living leader changes identity when another source starts a discharge.
float birthTick=floor((doc.time-particle.time)*60.0+0.5);
float event=mod(floor((birthTick-(side>0.0 ? 4.0 : 0.0))/8.0+0.5),{float(period)/8.0});
float seed=event*19.19+7.13+(side>0.0 ? 3.71 : 0.0);
float jag=sin(floor(age+0.25)*2.71+seed);
// beta3 reports age1 on the first retained update. Flight/residue split
// on sample4; the shorter tracer splits on sample2 before its child expires.
float fork=step({float(fork_age)},age);
float strength=side<0.0 ? 1.0 : 0.70;
float launch=mix(0.9,2.6,step(2.0,age));
vec2 leader=vec2(side*(launch+step(2.0,age)*jag*0.7),-0.4+step(2.0,age)*jag*3.4);
float branchSide=sin(seed+1.3)<0.0 ? -1.0 : 1.0;
// A shorter-lived child needs decisive separation before its native expiry.
// Keep the shared trunk and leader unchanged; only the distal fork diverges.
vec2 branch=vec2(side*(0.40+jag*0.20),branchSide*(4.20+0.60*jag));
vec2 target=(child && fork>0.0 ? branch : leader)*strength;
particle.velocity+=vec3(target-particle.velocity.xy,-particle.position.z*10.0)*min(1.0,doc.delta*60.0);
particle.color=vec3(0.06,0.28,1.0);
'''
    return objects,code


def vapor_recipe(key,period,root,component_mode='primary',kind='flight'):
    fire=key=='oxyfluoride'
    chemical=key=='hexafluoride'
    profile={
        'oxyfluoride':dict(life=8,speed=3.5,radius=.038,smoke=.9,decay=12.,curl=.45,turbulence_scale=.12),
        'hexafluoride':dict(life=14,speed=2.1,radius=.029,smoke=.7,decay=8.,curl=.60,turbulence_scale=.18),
        'corrosive':dict(life=10,speed=1.7,radius=.065,smoke=1.8,decay=12.,curl=.35,turbulence_scale=.24),
    }[key]
    if chemical:
        turn_ticks,life,sweep={'flight':(12,14,210),'tracer':(3,4,135),'residue':(6,8,180)}[kind]
        profile['life']=life
    objects=[]
    for side in (-1,1):
        # The chemical sweep has stronger lateral launch. Start near the axis
        # so the first integrated source footprint remains near the heel.
        origin=(side*.004,-.14,.025) if chemical else (side*.045,-.132 if fire else -.19,.025)
        source=emitter(f'{key}_Emitter_{side}',origin,rate=120,
            life=profile['life'],speed=profile['speed'],radius=profile['radius'],pulse=24 if chemical else 12)
        source['settings']['ID_NX_EMITTER_PULSE_START']=2 if side<0 else (14 if chemical else 8)
        source['settings']['ID_NX_EMITTER_PULSE_LENGTH']=2 if chemical else 3
        source['script_role']='VAPOR_LEFT' if side<0 else 'VAPOR_RIGHT'
        objects.append(source)
    sources=[o['name'] for o in objects]
    settings={'ID_NX_EXPLOSIAFX_VOXELSIZE':.01 if fire or chemical else .015,'explosiafx_domain_size':(.9,1.7,.6),
        'ID_NX_EXPLOSIAFX_CHANNEL_SMOKE':True,'ID_NX_EXPLOSIAFX_CHANNEL_TEMP':True,
        'ID_NX_EXPLOSIAFX_CHANNEL_FUEL':fire,'ID_NX_EXPLOSIAFX_CHANNEL_COLOR':False,
        'ID_NX_EXPLOSIAFX_RETIME':100.,'ID_NX_EXPLOSIAFX_BUOYANCY_GRAVITY':0.,
        'ID_NX_EXPLOSIAFX_DISSIPATION_SMOKE':profile['decay'],'ID_NX_EXPLOSIAFX_DISSIPATION_TEMP':4.,
        'ID_NX_EXPLOSIAFX_DISSIPATION_FUEL':3.,'ID_NX_EXPLOSIAFX_NXBURNING_BURNRATE':8.,
        'ID_NX_EXPLOSIAFX_NXBURNING_TEMPPRODUCTION':1800.,
        'ID_NX_EXPLOSIAFX_NXBURNING_SMOKEPRODUCTION':.15,
        'ID_NX_EXPLOSIAFX_NXBURNING_GASEXPANSION':.12,
        'ID_NX_EXPLOSIAFX_NXBURNING_IGNITIONTEMP':650.,
        'ID_NX_EXPLOSIAFX_MINSUBSTEPS':2,'ID_NX_EXPLOSIAFX_MAXSUBSTEPS':8 if fire or chemical else 4,
        'explosiafx_render_volume_mode':'LIVE','explosiafx_render_cache_dir':str(root/'live-vdb'),
        'explosiafx_source_objects':[{'obj':{'object':name},'explosiafx_sourcexp_smoke':profile['smoke'],
            'explosiafx_sourcexp_temperature':1700. if fire else 320.,
            'explosiafx_sourcexp_fuel':.4 if fire else 0.,'explosiafx_sourcexp_pressure':0.,
            'explosiafx_sourcexp_velocity_objpercent':40. if chemical else 100.} for name in sources]}
    if fire or chemical:
        # Target one voxel per substep in the finer grid, capped at eight.
        # This is native solver quality; exported animation remains one tick/frame.
        settings['ID_NX_EXPLOSIAFX_CFLNUMBER']=1.
    if chemical:settings['ID_NX_EXPLOSIAFX_SOURCE_MOTIONGAPFILL']=1
    objects.append({'name':key+'_Fluid','type':'NX_EXPLOSIAFX','location':(0,-.65,0),
        'settings':settings,'native_turbulence_scale':profile['turbulence_scale']})
    if key in {'oxyfluoride','hexafluoride'}:
        for side,shape in [(-1,'chip' if fire else 'flake'),(1,'chip')]:
            shard=key+'_'+shape
            if not any(o['name']==shard for o in objects):
                objects.append({'name':shard,'type':'CUBE','template_kind':shape})
            source=emitter(key+f'_Cinder_{side}',(side*.08,-.30,.03),rate=60,life=10,
                speed=2.8,radius=(.022 if side<0 else .016) if fire else (.032 if side<0 else .022),pulse=12)
            source['settings']['ID_NX_EMITTER_PULSE_START']=5 if side<0 else 11
            source['settings']['emitter_particle_rotation_mode']='UP_VECTOR'
            source['script_role']='VAPOR_LEFT' if side<0 else 'VAPOR_RIGHT'
            objects.extend([source,nexus_shapes.generator(key+f'_Cinders_{side}',source['name'],shard)])
        # Age-driven Range preserves repeatable birth orientation. Original
        # witnesses found birth drift even with a single whole-turn Spin axis.
        objects.append(nexus_shapes.age_spin(key+'_Spin',10,(2.4,.45,1.2)))
    color=(1.,.48,.06) if fire else ((.12,.68,.40) if key=='hexafluoride' else (.47,.72,.02))
    # The solids are an independent native stream; gas-profile tuning does not
    # silently change their already separate motion recipe.
    motion=profile if component_mode=='primary' else dict(speed=2.8,curl=.5)
    code=f'''float phase=6.28318530718*mod(doc.time*60.0-1.0,{float(period)})/{float(period)};
float age=particle.time*60.0;
float side=particle.emitter==__VAPOR_LEFT__ ? -1.0 : 1.0;
float roll=sin(age*{0.70 if fire else (0.95 if key=='hexafluoride' else .48)}+phase);
vec3 target=vec3(side*(0.12+{motion['curl']}*roll),-{motion['speed']}*(1.0+0.16*cos(age*0.6)),0.04*sin(age*0.7+phase));
particle.velocity+=(target-particle.velocity)*min(1.0,doc.delta*16.0);
particle.color=vec3({','.join(str(c) for c in color)});
'''
    if chemical and component_mode=='primary':
        code=f'''float age=particle.time*60.0;
float side=particle.emitter==__VAPOR_LEFT__ ? -1.0 : 1.0;
float birthTick=floor((doc.time-particle.time)*60.0+0.5);
float birthPhase=6.28318530718*mod(birthTick-1.0,{float(period)})/{float(period)};
// A bounded source heading sweep, followed by downstream release. NeXus
// integrates the particles and transports the gas; this is not a drawn arc.
float theta=0.20+{math.radians(sweep)}*clamp(age/{float(turn_ticks)},0.0,1.0)+0.10*sin(birthPhase);
vec2 turning=vec2(side*3.2*cos(theta),-3.2*sin(theta));
vec2 downstream=vec2(side*0.20,-2.1);
vec2 target=mix(turning,downstream,smoothstep({float(turn_ticks)},{float(life)},age));
particle.velocity+=vec3(target-particle.velocity.xy,-particle.velocity.z)*min(1.0,doc.delta*60.0);
particle.color=vec3({','.join(str(c) for c in color)});
'''
        # Record an internal age window in native history color. The first
        # samples and late tip stay dark, avoiding a continuous body-to-hook
        # support. The fluid color channel is disabled, so gas inputs stay fixed.
        code+=f'''float accent=smoothstep({profile['life']*.12},{profile['life']*.28},age)
    *(1.0-smoothstep({profile['life']*.58},{profile['life']*.88},age));
particle.color*=accent;
'''
    if component_mode=='primary':
        if fire:
            # Keep the widest source support near the heel, then narrow it.
            # Midlife swelling created a detached bulb instead of a flame tongue.
            code+=f'particle.radius={profile["radius"]}*(1.25-0.50*clamp(age/{float(profile["life"])},0.0,1.0));\n'
        elif chemical:
            code+=f'particle.radius={profile["radius"]}*(1.15-0.30*clamp(age/{float(profile["life"])},0.0,1.0));\n'
            # Preserve early deposition but remove the broad replenished cap
            # while the late heading blend slows the source's forward travel.
            code+=f'particle.radius*=1.0-0.92*smoothstep({profile["life"]*.5},{profile["life"]*.9},age);\n'
        else:
            code+=f'particle.radius={profile["radius"]}*(0.8+0.6*sin(3.14159265359*clamp(age/{float(profile["life"])},0.0,1.0)));\n'
    assert component_mode in {'primary','shards'}
    if component_mode=='shards':
        assert key in {'oxyfluoride','hexafluoride'}
        objects=objects[3:]
    else:
        objects=objects[:3]
        if chemical:
            # Native history supplies a restrained internal curl filament.
            # Its independent thin width is native; gas radius remains larger.
            # Per-vertex color keeps the visible accent inside the gas history.
            support=trail(key+'_CurlHistory',sources,8 if kind=='flight' else profile['life'],.006)
            for item in support['settings']['trail_emitters']:
                item.update(trail_thickness_mode='VALUE',trail_vertex_color_mode='PER_VERTEX',
                    trail_no_thickness_color_data=False)
            objects.append(dict(support,render_role='base'))
    return objects,code


def finite(objects,key,kind):
    """Native one-shot emission and expiry, before the solver runs."""
    count=6 if kind=='tracer' else 12
    # Single-source packets and chemical chips have no ID-dependent separation.
    # Keep one per source; doubling them adds overlapping density, not detail.
    single_particle=key=='neutron' or (key in {'oxyfluoride','hexafluoride'}
        and not any(entry['type']=='NX_EXPLOSIAFX' for entry in objects))
    for entry in objects:
        settings=entry.get('settings',{})
        if entry.get('native_range_settings'):
            entry['native_range_settings']['range_time_end']=4 if kind=='tracer' else 8
        if entry['type']=='NX_EMITTER':
            count_per_shot=min(settings.get('ID_NX_EMITTER_SHOT_COUNT',1 if single_particle else 2),2)
            birth_offset=min(max(settings.get('ID_NX_EMITTER_PULSE_START',2)-2,0),1)
            settings.update(ID_NX_EMITTER_EMITTYPE='SHOT',ID_NX_EMITTER_SHOT_START=2+birth_offset,
                ID_NX_EMITTER_SHOT_DURATION=1,ID_NX_EMITTER_SHOT_COUNT=count_per_shot,
                ID_NX_EMITTER_LIFETIME=4 if kind=='tracer' else 8)
            if key=='arc' and entry.get('script_role','').endswith('_CHILD'):
                settings['ID_NX_EMITTER_LIFETIME']=3 if kind=='tracer' else 6
            x,y,z=entry.get('location',(0,0,0))
            entry['location']=(x*.40 if kind=='tracer' else x*.65,y*.40,z)
        if entry['type']=='NX_TRAIL':
            for source in settings['trail_emitters']:source['trail_length']=min(source['trail_length'],3 if kind=='tracer' else 5)
        if entry['type']=='NX_EXPLOSIAFX':
            settings.update(ID_NX_EXPLOSIAFX_DISSIPATION_SMOKE=35.,ID_NX_EXPLOSIAFX_DISSIPATION_TEMP=35.,
                ID_NX_EXPLOSIAFX_DISSIPATION_FUEL=35.)
            if key in {'oxyfluoride','hexafluoride','corrosive'} and kind=='tracer':
                # Six-tick chemical tracers need faster native density clearance;
                # keep heat and fuel response, longer residue and flight.
                settings['ID_NX_EXPLOSIAFX_DISSIPATION_SMOKE']=100.
            # Stop native grid injection before the finite texture ends, leaving
            # the remaining ticks for solver-owned advection and dissipation.
            for source in settings['explosiafx_source_objects']:
                for channel in ['smoke','temperature','fuel']:
                    prefix='explosiafx_sourcexp_'+channel+'_framelimit_'
                    source.update({prefix+'enabled':True,prefix+'min':2,
                        prefix+'max':3 if kind=='tracer' else 5})
    return count


def arc_impact_recipe(tier,variant):
    """Unequal rooted forks; Standard adds delayed secondary afterstrokes."""
    assert tier in {'lean','standard'} and variant in {'a','b'}
    count=12 if tier=='lean' else 24
    life=7 if tier=='lean' else 12
    objects=[];roles=[]
    angles=[.2,2.7,4.4] if variant=='a' else [1.0,3.5,5.6]
    if tier=='standard':angles += [a+.65 for a in angles]
    for i,angle in enumerate(angles):
        strength=[1.,.78,.57][i%3]*(1. if i<3 else .65)
        for child in (False,True):
            # The first retained point follows one native integration step.
            # A fixed source-role direction makes that step cancel the offset,
            # without normalizing a near-zero position at the shared root.
            launch=2.72*strength/60.
            entry=emitter(f'Impact_{i}_{int(child)}',(-launch*math.cos(angle),-launch*math.sin(angle),.025),
                rate=0,life=life-(1 if tier=='lean' else 2) if child else life,
                radius=.010 if child else .020)
            entry['settings'].update(ID_NX_EMITTER_EMITTYPE='SHOT',ID_NX_EMITTER_SHOT_START=2 if i<3 else 7,
                ID_NX_EMITTER_SHOT_DURATION=1,ID_NX_EMITTER_SHOT_COUNT=1)
            entry['script_role']=f'IMPACT_{i}_'+('CHILD' if child else 'PARENT')
            objects.append(entry)
        roles.append(f'''if (particle.emitter==__IMPACT_{i}_PARENT__ || particle.emitter==__IMPACT_{i}_CHILD__) {{
    angle={angle};strength={strength};seed={i*.91+(0. if variant=='a' else 1.23)};
    child=particle.emitter==__IMPACT_{i}_CHILD__;
}}''')
    sources=[o['name'] for o in objects]
    for name,role,width in [('Impact_Discharge','base',.025),('Impact_Core','glow',.008)]:
        # Standard's longer parents must not lose the impact root from a
        # sliding history window before their native particle lifetime ends.
        output=trail(name,sources,6 if tier=='lean' else 12,width)
        for i,source in enumerate(output['settings']['trail_emitters']):
            trunk=i//2
            source['trail_thickness_value']=width*(1.0-.18*(trunk%3))*(1.0 if trunk<3 else .65)*(.60 if i%2 else 1.)
        objects.append(dict(output,render_role=role))
    code=f'''float age=particle.time*60.0;
float angle=0.0;float strength=0.0;float seed=0.0;bool child=false;
{chr(10).join(roles)}
vec2 radial=vec2(cos(angle),sin(angle));
vec2 tangent=vec2(-radial.y,radial.x);
float jag=sin(floor(age)*2.71+seed);
vec2 leader=radial*(2.8-age*0.08)+tangent*step(2.0,age)*jag*2.3;
vec2 branch=radial*1.2+tangent*{1.0 if variant=='a' else -1.0}*(3.2+0.6*jag);
vec2 target=(child && age>={3.0 if tier=='lean' else 4.0} ? branch : leader)*strength;
particle.velocity+=(vec3(target,0.0)-particle.velocity)*min(1.0,doc.delta*60.0);
particle.color=vec3(0.06,0.28,1.0);
'''
    return objects,code,count


def start(root,key,period=48,qualification=False,kind='flight',tier=None,variant=None,component_mode='primary'):
    assert not nx._ACTIVE,'Finish the current managed simulation first'
    importlib.reload(nexus_shapes)
    root=Path(root).resolve()
    assert period==8 if kind=='body' else period in PERIODS
    assert not root.exists(),'A new native revision directory is required'
    root.mkdir(parents=True)
    original=bpy.context.scene.name
    if kind=='body':
        if key=='neutron':objects,code=nexus_shapes.neutron_core_recipe(period,emitter)
        else:
            import nexus_bodies
            importlib.reload(nexus_bodies)
            objects,code=nexus_bodies.recipe(key,period,emitter,nexus_shapes.generator)
    elif kind=='impact':
        if key=='arc':
            objects,code,finite_count=arc_impact_recipe(tier,variant)
        else:
            import coherent_impacts
            importlib.reload(coherent_impacts)
            objects,code,finite_count=coherent_impacts.recipe(key,tier,variant,root,component_mode)
    elif key=='arc':objects,code=arc_recipe(period,fork_age=2 if kind=='tracer' else 4)
    elif key in {'oxyfluoride','hexafluoride','corrosive'}:objects,code=vapor_recipe(key,period,root,component_mode,kind)
    else:objects,code=nexus_shapes.kinetic_recipe(key,period,emitter,trail)
    if kind!='impact':finite_count=finite(objects,key,kind) if kind in {'tracer','residue'} else None
    objects.append({'name':key+'_NativeForces','type':'NX_QUESTION','settings':{
        'ID_NX_QUESTION_ITERATIONS':1,'ID_NX_QUESTION_ITERATION_WEIGHT':100.}})
    # Blender object names are global across scenes. A revision must never edit
    # or attach its script to the preceding revision's similarly named object.
    tag=hashlib.sha256(str(root).encode()).hexdigest()[:6]
    renames={o['name']:f'{key[:3]}_{tag}_{i}' for i,o in enumerate(objects)}
    def renamed(value):
        if isinstance(value,list):return [renamed(v) for v in value]
        if isinstance(value,dict):return {k:(renames[v] if k in {'name','object'} and isinstance(v,str) and v in renames else renamed(v)) for k,v in value.items()}
        return value
    objects=renamed(objects)
    assert max(len(str(root/'cache/cache'/('x'*17+o['name'])/(o['name']+'_000000.nxc'))) for o in objects)<240
    first=2 if qualification or finite_count else period*3+2
    last=first+finite_count-1 if finite_count else (25 if qualification else first+period-1)
    spec={'name':f'ESIR NeXus {key} {root.name}','fps':60,'frame_start':1,'frame_end':last+1,'objects':objects}
    # Capture the authoring modules before the live graph build. Later family
    # revisions can be edited independently while this build is in progress.
    sources={'recipe-source.py':Path(__file__).read_bytes()}
    for name in ['nexus_shapes.py','nexus_witness.py','nexus_bodies.py']:
        sources[name]=Path(__file__).with_name(name).read_bytes()
    if kind=='impact' and key!='arc':
        sources['coherent_impacts.py']=Path(coherent_impacts.__file__).read_bytes()
    nx.build(spec)
    for entry in objects:
        if entry.get('render_role'):bpy.data.objects[entry['name']]['bullet_role']=entry['render_role']
    if kind=='impact' and key!='arc':
        coherent_impacts.configure_templates(objects,key)
    else:
        nexus_shapes.configure_templates(objects,key)
    timing=nx.module('libs.nexus_time');rate=nx.module('libs.nexus_rate')
    timing.update_fps_cache(bpy.context.scene)
    for obj in bpy.context.scene.objects:
        props=obj.nexus_modifier
        if obj.get('nexus_modifier_type')=='NX_EMITTER':
            for field in ['ID_NX_EMITTER_LIFETIME','ID_NX_EMITTER_LIFETIME_VAR','ID_NX_EMITTER_PULSE_START',
                          'ID_NX_EMITTER_PULSE_LENGTH','ID_NX_EMITTER_PULSE_INTERVAL',
                          'ID_NX_EMITTER_SHOT_START','ID_NX_EMITTER_SHOT_DURATION']:
                timing.set_prop_time_mode(props,field,'FRAMES')
            rate.set_rate_mode(props,'ID_NX_EMITTER_BIRTHRATE','PER_SECOND')
            rate.set_rate_mode(props,'ID_NX_EMITTER_SHOT_COUNT','PER_FRAME')
        elif obj.get('nexus_modifier_type')=='NX_TRAIL':
            for item in props.trail_emitters:timing.set_prop_time_mode(item,'trail_length','FRAMES')
        elif obj.get('nexus_modifier_type')=='NX_SPIN':
            entry=next(o for o in objects if o['name']==obj.name)
            if entry.get('native_range_settings'):
                assert len(props.spin_layers)==1 and props.spin_layers[0].layer_uid
                layer=props.spin_layers[0]
                nx.assign(layer,entry['native_range_settings'])
                for field in ['range_time_start','range_time_end']:
                    timing.set_prop_time_mode(layer,field,'FRAMES')
                obj.update_tag()
                spec.setdefault('post_build_native_settings',[]).append({'object':obj.name,
                    'default_range_preserved':True,'layer_uid':layer.layer_uid,
                    'time_mode':'FRAMES','settings':entry['native_range_settings']})
        elif obj.get('nexus_modifier_type')=='NX_EXPLOSIAFX':
            # Preserve the installed default force layers and their native IDs.
            # Frequency zero holds the Simplex field still while fluid evolves.
            layers=[item for item in props.explosiafx_force_layers
                if item.enabled and item.item_type=='TURBULENCE' and item.turbulence_type=='SIMPLEX']
            assert len(layers)==1,'Expected the installed default Simplex layer'
            before=float(layers[0].frequency);layers[0].frequency=0.
            obj.update_tag()
            spec.setdefault('post_build_native_settings',[]).append({
                'object':obj.name,'collection':'explosiafx_force_layers',
                'match':{'item_type':'TURBULENCE','turbulence_type':'SIMPLEX'},
                'property':'frequency','before':before,'after':float(layers[0].frequency),
                'collection_replaced':False})
            entry=next(o for o in objects if o['name']==obj.name)
            if entry.get('native_turbulence_scale') is not None:
                before=float(layers[0].length_scale)
                layers[0].length_scale=entry['native_turbulence_scale'];obj.update_tag()
                spec['post_build_native_settings'].append({'object':obj.name,
                    'collection':'explosiafx_force_layers',
                    'match':{'item_type':'TURBULENCE','turbulence_type':'SIMPLEX'},
                    'property':'length_scale','before':before,'after':float(layers[0].length_scale),
                    'collection_replaced':False})
    # Bind role constants from the registered native emitters, never list order.
    # The original-bake witness checks these indices again after cache startup.
    role_sources=[o for o in objects if o.get('script_role')]
    role_indices={}
    if role_sources:
        handler=nx.module('handlers.pipeline')
        assert handler.ensure_pipeline_for_scene(bpy.context.scene)
        handler.sync_all_objects(bpy.context.scene)
        for entry in role_sources:
            obj=bpy.data.objects[entry['name']]
            index=handler.get_emitter_index(bpy.context.scene,obj)
            assert isinstance(index,int) and index>=0,'Native source role is not registered'
            assert entry['script_role'] not in role_indices
            role_indices[entry['script_role']]=index
            code=code.replace('__'+entry['script_role']+'__',str(index))
            obj['esir_script_emitter_index']=index
            obj['esir_script_role']=entry['script_role']
        assert len(set(role_indices.values()))==len(role_indices)
    applied=nx.script(renames[key+'_NativeForces'],code)
    assert applied.get('applied'),applied
    if role_sources:
        assert all(handler.get_emitter_index(bpy.context.scene,bpy.data.objects[o['name']])==role_indices[o['script_role']]
            for o in role_sources),'Source identity changed during script synchronization'
        spec['native_source_roles']=role_indices
    names=[o['name'] for o in objects if o['type']=='NX_EMITTER']
    write(root/'recipe.json',spec)
    (root/'forces.glsl').write_text(code)
    for name,content in sources.items():
        (root/name).write_bytes(content)
    body_spec=None
    if kind=='body' and key!='neutron':
        body_spec={k:v for k,v in nexus_bodies.SPECS[key].items() if k in {'length','width','shape'}}
    write(root/'session.json',{'original_scene':original,'scene':bpy.context.scene.name,'family':key,
        'period':period,'kind':kind,'tier':tier,'variant':variant,'component_mode':component_mode,
        'qualification':qualification,'source_frames':list(range(first,last+1)),
        'seam_evidence_frame':last+1,
        'emitters':names,'generator_sha256':hashlib.sha256(sources['recipe-source.py']).hexdigest(),
        'script':applied,'native_motion':True,'position_assignment':False,
        'body_spec':body_spec,'rigid_body':body_spec is not None})
    nexus_witness.install(root,bpy.context.scene)
    try:
        return nx.start(str(root/'cache'),cache=True,timeout=1200,
            cache_settings={'ID_NX_CACHE_RECORD_DATA':'ID_NX_CACHE_RECORD_DATA_ALL',
                'ID_NX_CACHE_VOXEL_CHANNEL_FUEL':key=='oxyfluoride'},
            witness={'objects':names,'frames':list(range(first,last+2))})
    except Exception:
        nexus_witness.restore();raise


def inspect_output(root):
    root=Path(root);session=json.loads((root/'session.json').read_text())
    status=nx.status(str(root/'cache'))
    assert status['state']=='complete',status['state']
    assert status['resources_restored']
    bpy.context.scene.frame_set(session['source_frames'][-1])
    nx.module('handlers.pipeline').ensure_pipeline_ready_for_cpu_read(bpy.context.scene,bpy.context)
    graph=bpy.context.evaluated_depsgraph_get();rows=[]
    for obj in bpy.context.scene.objects:
        if obj.type not in {'MESH','CURVES','CURVE','POINTCLOUD','VOLUME'}:continue
        geometry=obj.evaluated_get(graph).evaluated_geometry()
        row={'name':obj.name,'type':obj.type,'parent':obj.parent.name if obj.parent else None}
        for kind in ['pointcloud','mesh','curves','volume']:
            data=getattr(geometry,kind)
            if data is not None:
                row[kind]=len(data.vertices) if kind=='mesh' else (str(data.filepath) if kind=='volume' else len(data.points))
        rows.append(row)
    write(root/'evaluated-output.json',rows)
    return rows


def freeze_components(root):
    root=Path(root).resolve();session=json.loads((root/'session.json').read_text())
    assert bpy.context.scene.name==session['scene']
    status=nx.status(str(root/'cache'))
    assert status['state']=='complete' and status['resources_restored']
    if not (root/'native-source.blend').exists():nx.save_scene(str(root/'native-source.blend'))
    points=[o.name for o in bpy.context.scene.objects if o.parent and o.parent.name in session['emitters']
            and o.type=='MESH']
    trails=[o.name for o in bpy.context.scene.objects if o.parent
            and o.parent.get('nexus_modifier_type')=='NX_TRAIL' and o.type in {'CURVES','CURVE','MESH'}]
    volumes=[o.name for o in bpy.context.scene.objects if o.type=='VOLUME']
    meshes=[o.name for o in bpy.context.scene.objects if o.parent
        and o.parent.get('nexus_modifier_type')=='NX_GENERATOR' and o.type=='MESH']
    particle_attributes=['nx_id','nx_color','nx_velocity','nx_life','nx_time']
    if any(o.get('nexus_modifier_type')=='NX_SPIN' for o in bpy.context.scene.objects):
        particle_attributes.append('nx_rotation')
    groups={'particles':(points,particle_attributes),'trails':(trails,[]),'volumes':(volumes,[]),'meshes':(meshes,[])}
    frames=session['source_frames']+([session['seam_evidence_frame']] if session.get('seam_evidence_frame') else [])
    if not any((root/(kind+'.json')).exists() for kind,(names,_) in groups.items() if names):
        # One native playback traversal keeps particles, generated geometry and
        # VDB output on the same evaluated frame, avoiding repeated warm-up.
        all_names=[name for names,_ in groups.values() for name in names]
        importlib.reload(nexus_trail_export)
        context=nexus_trail_export.original_trails(root,frames) if trails else nullcontext([])
        with context as native_empty:
            combined=transfer.freeze(str(root/'components-all.blend'),frames,all_names,realize_mesh=bool(meshes))
        for kind,(names,attributes) in groups.items():
            if not names:continue
            selected=set(names);poses=[]
            target_scene=bpy.data.scenes.new('NeXus independent '+kind)
            target_scene.render.fps=combined['fps'];target_scene.render.fps_base=combined['fps_base']
            target_scene.render.threads_mode='FIXED';target_scene.render.threads=14
            target_scene.frame_start=1;target_scene.frame_end=len(frames)
            target_scene.unit_settings.scale_length=combined['unit_scale']
            for pose in combined['poses']:
                entries=[entry for entry in pose['objects'] if entry['source'] in selected]
                declared=kind=='trails' and pose['source_frame'] in native_empty
                for entry in entries:
                    if declared:assert entry['empty'],'Original native empty trail exported geometry'
                    if not entry['empty']:assert set(attributes)<=set(entry['attributes'])
                    obj=bpy.data.objects[entry['name']]
                    target_scene.collection.objects.link(obj)
                poses.append(dict(pose,objects=entries,declared_empty=declared))
            target_scene.frame_set(1)
            target=root/(kind+'.blend')
            bpy.data.libraries.write(str(target),{target_scene},path_remap='RELATIVE_ALL',fake_user=True,compress=True)
            write(target.with_suffix('.json'),dict(combined,poses=poses,required_attributes=attributes,
                blend_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                combined_source_sha256=combined['blend_sha256']))
    outputs={}
    for kind,(names,attributes) in groups.items():
        if not names:continue
        target=root/(kind+'.blend')
        if target.with_suffix('.json').exists():
            manifest=json.loads(target.with_suffix('.json').read_text())
            assert hashlib.sha256(target.read_bytes()).hexdigest()==manifest['blend_sha256']
            if kind=='trails':
                report=json.loads((root/'trail-export-publication.json').read_text())
                assert report['restored'] and report['native_positions_modified'] is False
                assert report['exporter_sha256']==hashlib.sha256((root/'trail-export-source.py').read_bytes()).hexdigest()
                assert set(frames)<={r['frame'] for r in report['frames']}
                native={r['frame']:r['native_witness']['trails']['sha256'] for r in status['frames']
                    if r.get('native_witness',{}).get('trails',{}).get('file')}
                assert all(r['native_buffer_sha256']==native[r['frame']] for r in report['frames'])
        elif kind=='trails' and (root/'trail-witness').exists():
            importlib.reload(nexus_trail_export)
            with nexus_trail_export.original_trails(root,frames) as empty:
                manifest=transfer.freeze(str(target),frames,names,required_attributes=attributes,empty_frames=empty)
        else:manifest=transfer.freeze(str(target),frames,names,required_attributes=attributes,realize_mesh=kind=='meshes')
        outputs[kind]={'file':target.name,'manifest':target.with_suffix('.json').name,
            'sha256':manifest['blend_sha256'],'objects':names,'frames':len(manifest['poses'])}
    assert 'particles' in outputs
    if session.get('kind')=='body' or session.get('component_mode')=='shards':required='meshes'
    else:required={'arc':'trails','neutron':'trails','cryo':'meshes','morphium':'meshes','compound':'meshes',
        'oxyfluoride':'volumes','hexafluoride':'volumes','corrosive':'volumes'}[session['family']]
    assert required in outputs,outputs
    write(root/'components.json',{'family':session['family'],'period':session['period'],
        'kind':session.get('kind','flight'),
        'frames':session['source_frames'],'seam_evidence_frame':session.get('seam_evidence_frame'),
        'components':outputs,'native_motion':True,
        'body_spec':session.get('body_spec'),'rigid_body':session.get('rigid_body',False),
        'roles':{o.name:o.parent.get('bullet_role') for o in bpy.context.scene.objects if o.parent and o.parent.get('bullet_role')}})
    return outputs


def release_pipeline(root):
    root=Path(root).resolve();session=json.loads((root/'session.json').read_text())
    assert (root/'components.json').exists() and (root/'native-source.blend').exists()
    assert nx.status(str(root/'cache'))['state']=='complete'
    scene=bpy.data.scenes[session['scene']]
    nx.module('handlers.pipeline').destroy_pipeline(scene)
    original=session['original_scene']
    bpy.context.window.scene=bpy.data.scenes[original]
    write(root/'pipeline-release.json',{'released':True,'scene':scene.name,'source_and_cache_retained':True})
