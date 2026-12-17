"""Fresh purge foam simulations for the verified FLIP 1.8.9 / Blender 5.3 backend.

Three independent physical sources share a rounded aperture and pale materials.
Native lifetime replaces the historical moving drain. No legacy caches, demo
geometry or licensed library materials are copied into this production recipe.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time
import addon_utils
import bpy

ROOT=Path(__file__).resolve().parents[4]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--family',choices=('spine','particle','splash'),required=True)
parser.add_argument('--resolution',type=int,default=72)
parser.add_argument('--flow',choices=('parallel','fan'),default='fan')
parser.add_argument('--skimming-impact',action='store_true')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
assert bpy.app.version==(5,3,0) and os.environ['ESIR_FLIP_BACKEND']=='flip-1.8.9-blender-5.3.0'
assert os.environ['ESIR_FLIP_PACKAGE_TYPE']=='source'
assert not args.output.exists() and 48<=args.resolution<=128
args.output.mkdir(parents=True)
sys.path.insert(0,os.environ['ESIR_FLIP_ADDON_ROOT'])
addon_utils.enable('flip_fluids_addon',default_set=True,persistent=True)
from flip_fluids_addon.utils import installation_utils,cache_utils
from flip_fluids_addon.utils import version_compatibility_utils as vcu
import flip_fluids_addon
assert tuple(flip_fluids_addon.bl_info['version'])==(1,8,9)
installation_utils.complete_installation()
sys.path.insert(0,str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
from render_resources import configure_render_resources
bpy.context.preferences.filepaths.save_version=0
for obj in list(bpy.data.objects):bpy.data.objects.remove(obj,do_unlink=True)
scene=bpy.context.scene
resources=configure_render_resources(argparse.Namespace(cpu_reserve_percent=10,cpu_threads=6,cycles_compute_device='auto'),scene)
scene.frame_start=1;scene.frame_end=64 if args.family=='spine' else 48
scene.render.fps=30;scene.render.fps_base=1

def box(name,location,size,role):
    bpy.ops.mesh.primitive_cube_add(size=1,location=location)
    obj=bpy.context.object;obj.name=name;obj.scale=size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    bpy.ops.flip_fluid_operators.flip_fluid_add();obj.flip_fluid.object_type=role
    return obj

impact=args.family=='splash'
domain=box('purge_domain',(0,1 if args.skimming_impact else 0,1.3),
    (6,8 if args.skimming_impact else 6 if impact else 2.5,3),'TYPE_DOMAIN')
d=domain.flip_fluid.domain
d.cache.cache_directory=str((args.output/'cache').resolve())
d.simulation.resolution=d.simulation.preview_resolution=args.resolution
d.advanced.threading_mode='THREADING_MODE_FIXED';d.advanced.num_threads_fixed=6
d.surface.enable_lifetime_attribute=True
d.world.enable_viscosity=True;d.world.viscosity=.0001 if args.flow=='fan' else .001
if impact:
    floor=box('impact_floor',(0,1 if args.skimming_impact else 0,-.15),(7,9 if args.skimming_impact else 7,.3),'TYPE_OBSTACLE')
    floor.flip_fluid.obstacle.friction=.15;floor.hide_render=True
else:
    scene.gravity=(0,0,0)
    outlet=box('far_outflow',(2.8,0,1.3),(.4,3,3.5),'TYPE_OUTFLOW');outlet.hide_render=True

# Rounded slit: a thin ellipsoid has no rectangular emitter corners to repeat
# as a slab. Its long axis spans the fan; it is not a chain of authored lobes.
location=(0,-.5,.72) if impact else (-2.3,0,1.25)
bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=location)
source=bpy.context.object;source.name='rounded_foam_aperture'
source.scale=(.48,.11,.14) if impact else (.10,.24,.14)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
bpy.ops.flip_fluid_operators.flip_fluid_add();source.flip_fluid.object_type='TYPE_INFLOW'
inflow=source.flip_fluid.inflow
inflow.inflow_velocity=(0,1.5,-3) if impact else (7,0,0)
inflow.lifetime=.95 if impact else .85 if args.family=='spine' else .6
inflow.lifetime_variance=.16 if impact else .08
emission=((1,True),(scene.frame_end,True)) if args.family=='spine' else ((1,True),(7 if impact else 3,True),(8 if impact else 4,False))
sources=[source]
if args.flow=='fan':
    # Five overlapping portions of one continuous rounded slit have diverging
    # exit velocities. The solver joins them into a fan, instead of repeating
    # five separated jets or drawing round whitewater particles as the body.
    for obj in sources:bpy.data.objects.remove(obj,do_unlink=True)
    sources=[]
    for channel in range(-2,3):
        offset=channel*.10
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,
            location=(offset,-.5,.72) if impact else (-2.3,offset,1.25))
        obj=bpy.context.object;obj.name=f'fan_aperture_{channel+2}'
        obj.scale=(.13,.11,.14) if impact else (.10,.13,.14)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        bpy.ops.flip_fluid_operators.flip_fluid_add();obj.flip_fluid.object_type='TYPE_INFLOW'
        properties=obj.flip_fluid.inflow
        properties.lifetime=.95 if impact else .85 if args.family=='spine' else .6
        properties.lifetime_variance=.16 if impact else .08
        for frame in range(1,scene.frame_end+1):
            speed=1+.06*math.sin(frame*.43+channel*.8)
            properties.inflow_velocity=(channel*.7,(3.5 if args.skimming_impact else 1.5)*speed,-2 if args.skimming_impact else -3) if impact else (7*speed,channel*.55,.08*math.sin(frame*.31+channel))
            properties.keyframe_insert('inflow_velocity',frame=frame)
        sources.append(obj)
    source=sources[2];inflow=source.flip_fluid.inflow
for obj in sources:
    for frame,enabled in emission:
        obj.flip_fluid.inflow.is_enabled=enabled;obj.flip_fluid.inflow.keyframe_insert('is_enabled',frame=frame)
w=d.whitewater
w.enable_whitewater_simulation=True;w.enable_foam=w.enable_spray=True
w.enable_bubbles=w.enable_dust=False;w.enable_lifetime_attribute=True
w.wavecrest_emission_rate=80;w.turbulence_emission_rate=100
w.min_max_whitewater_energy_speed.value_min=.2;w.min_max_whitewater_energy_speed.value_max=1.5
w.foam_advection_strength=1;w.preserve_foam=False
w.min_max_whitewater_lifespan.value_min=.10;w.min_max_whitewater_lifespan.value_max=.35
w.whitewater_lifespan_variance=.03;w.max_whitewater_particles=.12
w.foam_lifespan_modifier=1;w.spray_lifespan_modifier=1
w.spray_emission_speed=.6;w.spray_drag_coefficient=6
d.render.whitewater_view_settings_mode='VIEW_SETTINGS_FOAM_BUBBLE_SPRAY'
d.render.viewport_display=d.render.whitewater_viewport_display='DISPLAY_FINAL'
d.mesh_cache.initialize_cache_objects();d.mesh_cache.initialize_cache_objects_geometry_nodes()
styling={}
for role,color,scale in (('surface',(.78,.88,.86),None),('foam',(.92,.97,.95),.014),('spray',(.84,.94,.93),.010)):
    obj=getattr(d.mesh_cache,role).get_cache_object()
    mat=bpy.data.materials.new('Chemical foam '+role);mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*color,1)
    shader.inputs['Roughness'].default_value=.72;shader.inputs['Specular IOR Level'].default_value=.22
    obj.data.materials.clear();obj.data.materials.append(mat)
    settings={}
    for modifier in obj.modifiers:
        if modifier.type!='NODES':continue
        for socket in modifier.node_group.interface.items_tree:
            if socket.item_type!='SOCKET' or socket.in_out!='INPUT':continue
            if socket.socket_type=='NodeSocketMaterial':vcu.set_geometry_nodes_modifier_value(modifier,socket.identifier,mat)
            if scale is not None and socket.name=='Particle Scale':vcu.set_geometry_nodes_modifier_value(modifier,socket.identifier,scale)
            if socket.name=='Particle Scale Multiplier':vcu.set_geometry_nodes_modifier_value(modifier,socket.identifier,1.0)
            if socket.name=='Particle Display Mode':vcu.set_geometry_nodes_modifier_value(modifier,socket.identifier,'Instancing')
            if socket.name in ('Duplicate and Randomize Particles','Lifetime Based Particle Scaling'):
                vcu.set_geometry_nodes_modifier_value(modifier,socket.identifier,False)
            value=vcu.get_geometry_nodes_modifier_value(modifier,socket.identifier,ignore_errors=True)
            if isinstance(value,(bool,str,float,int)):settings[socket.name]=value
    styling[role]=settings
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str((args.output/'simulation.blend').resolve()))
report={'family':args.family,'backend':os.environ['ESIR_FLIP_BACKEND'],'blender':bpy.app.version_string,
        'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'resolution':args.resolution,
        'frames':scene.frame_end,'fps':30,'lifetime':inflow.lifetime,'lifetime_variance':inflow.lifetime_variance,
        'viscosity':d.world.viscosity,'flow':args.flow,'channels':len(sources),'skimming_impact':args.skimming_impact,
        'domain_dimensions':list(domain.dimensions),'drain':False,'geometry_nodes':styling,'render_resources':resources,
        'source_aperture':list(source.dimensions),'velocity':list(inflow.inflow_velocity),'bake_complete':False}
manifest=args.output/'simulation.json';manifest.write_text(json.dumps(report,indent=2)+'\n')
(args.output/'generator-source.py').write_bytes(Path(__file__).read_bytes())
start=time.monotonic();result=bpy.ops.flip_fluid_operators.bake_fluid_simulation_cmd()
folder=args.output/'cache/bakefiles';counts=[];inventory=[]
for frame in range(1,scene.frame_end+1):
    row={'frame':frame}
    for role,filename in (('surface',f'{frame:06}.bobj'),('foam',f'foam{frame:06}.wwp'),('spray',f'spray{frame:06}.wwp')):
        path=folder/filename;assert path.is_file(),('Missing cache',role,frame)
        values=cache_utils.import_bobj(str(path))[0] if role=='surface' else cache_utils.import_wwp(str(path),100)
        row[role]=len(values)//3
        inventory.append({'name':filename,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size})
    counts.append(row)
assert any(row['surface'] for row in counts),'No connected fluid produced'
if args.family!='spine':assert all(counts[-1][role]==0 for role in ('surface','foam','spray')),'Lifetime did not clear all fluid components'
report.update(bake_complete=True,seconds=time.monotonic()-start,operator_result=list(result),counts=counts,inventory=inventory)
manifest.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'family':args.family,'complete':True,'seconds':report['seconds']}),flush=True)
