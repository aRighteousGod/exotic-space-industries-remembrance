"""Clean Blender renderer: preset camera/light rig, independent cached geometry.

blender --background --factory-startup --threads 14 --python render.py -- ...
Run substantial workers sequentially. Does not load NeXus or save preferences.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback
import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(REPO/'.codex/skills/meshy-blender-spritesheet/scripts'))
sys.path.insert(0,str(Path.home()/'.codex/skills/blender-nexus/scripts'))
from geometry import build, LAYERS, window
from render_resources import configure_render_resources
from render_factorio_preset import ensure_factorio_props
from nexus_common import GpuLock, gpu_memory


def materials(variant):
    palette={
        'witness-engine':[(.10,.075,.14),(.28,.23,.31),(.7,.68,.48),(.12,.012,.30),(.40,.008,.018)],
        'palimpsest':[(.065,.045,.085),(.25,.30,.31),(.10,.30,.35),(.16,.035,.28),(.40,.17,.02)],
        'black-suture':[(.018,.014,.025),(.32,.13,.06),(.45,.32,.20),(.17,.016,.045),(.28,.006,.012)]}[variant]
    mats=[]
    for i,color in enumerate(palette+[(.001,.001,.002)]):
        m=bpy.data.materials.new('ritual_'+str(i)); m.use_nodes=True
        p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        p.inputs['Base Color'].default_value=(*color,1)
        p.inputs['Metallic'].default_value=.35 if i==0 else (.7 if i==1 else .15)
        p.inputs['Roughness'].default_value=.18 if variant=='black-suture' else .28
        if 2<=i<=4:
            p.inputs['Emission Color'].default_value=(*color,1)
            p.inputs['Emission Strength'].default_value=.9 if i==2 else .55
        if i==5:
            p.inputs['Metallic'].default_value=0
            p.inputs['Roughness'].default_value=1
            p.inputs['Specular IOR Level'].default_value=0
        mats.append(m)
    return mats


def setup(args):
    ensure_factorio_props()
    preset=REPO/'factorioRenderingPreset_v4.blend'
    with bpy.data.libraries.load(str(preset),link=False) as (source,target): target.scenes=['Default Scene']
    original=target.scenes[0]
    original.factorio_animationFrames=288; original.factorio_directions=1
    original.factorio_oScale=10.5; original.factorio_tilesize=64
    for name,value in {'frames':288,'dir':1,'factorio_animationFrames':288,'factorio_directions':1,'factorio_oScale':10.5,'factorio_tilesize':64}.items(): original[name]=value
    bpy.context.window.scene=original; original.frame_set(1)
    bpy.context.view_layer.update()
    camera=original.camera
    if camera is None: raise RuntimeError('Preset camera missing')
    camera_matrix=camera.matrix_world.copy()
    scene=bpy.data.scenes.new('Arrival '+args.variant); bpy.context.window.scene=scene
    scene.world=original.world.copy() if original.world else bpy.data.worlds.new('Preset world')
    scene.view_settings.view_transform=original.view_settings.view_transform
    scene.view_settings.look=original.view_settings.look
    scene.view_settings.exposure=original.view_settings.exposure
    scene.view_settings.gamma=original.view_settings.gamma
    cam=bpy.data.objects.new('Arrival preset camera',camera.data.copy()); scene.collection.objects.link(cam)
    cam.matrix_world=camera_matrix; cam.parent=None; cam.animation_data_clear(); cam.data.animation_data_clear()
    cam.data.type='ORTHO'; cam.data.ortho_scale=10.5; scene.camera=cam
    # Keep the original projection and lighting, center on the arrival origin.
    forward=cam.matrix_world.to_3x3()@Vector((0,0,-1))
    cam.location=-forward*30
    for obj in original.objects:
        if obj.type=='LIGHT' and obj.name in ('Sun 1','Sun 2'):
            copy=bpy.data.objects.new(obj.name,obj.data.copy()); scene.collection.objects.link(copy)
            copy.matrix_world=obj.matrix_world.copy(); copy.animation_data_clear(); copy.data.animation_data_clear()
    if not any(o.type=='LIGHT' for o in scene.objects): raise RuntimeError('Preset baked-light suns missing')
    scene.render.fps=60; scene.render.fps_base=1; scene.frame_start=1; scene.frame_end=288
    scene.render.engine='CYCLES'; scene.cycles.samples=args.samples
    scene.cycles.use_denoising=True; scene.cycles.max_bounces=4
    scene.cycles.transparent_max_bounces=4
    scene.render.film_transparent=True; scene.render.resolution_x=672; scene.render.resolution_y=672
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'
    scene.render.image_settings.color_depth='8'; scene.render.use_compositing=False
    scene.render.use_persistent_data=True
    resource=configure_render_resources(argparse.Namespace(cpu_threads=14,cpu_reserve_percent=10,cycles_compute_device='auto'),scene)
    if resource['cycles_device']['scene_device']!='GPU': raise RuntimeError('GPU rendering unavailable; no CPU fallback')
    # Screen-right ground vector and perpendicular depth vector retain preset view.
    right=cam.matrix_world.to_3x3()@Vector((1,0,0)); right.z=0; right.normalize()
    away=Vector((-right.y,right.x,0))
    basis=Matrix(((right.x,away.x,0),(right.y,away.y,0),(0,0,1)))
    return scene,basis,resource,{'file':str(preset),'sha256':hashlib.sha256(preset.read_bytes()).hexdigest(),
        'camera_matrix':[list(r) for r in cam.matrix_world],'ortho_scale':10.5,'resolution':[672,672],'pixels_per_tile':64}


def add_simulation(geometry,sim,frame,variant):
    path=sim/'evaluated'/f'{frame:04d}.json'
    if not path.exists(): raise RuntimeError('Missing evaluated simulation frame: '+str(path))
    row=json.loads(path.read_text()); fade=window(.05,.45,3.6,4.78,(frame-1)/60)
    if frame in (1,288): return []
    volumes=[]
    previous={}
    earlier=sim/'evaluated'/f'{max(1,frame-6):04d}.json'
    for entry in json.loads(earlier.read_text())['components']:
        if entry['kind']=='pointcloud':
            data=np.load(earlier.parent/entry['file'])
            if 'attr_nx_id' not in data: raise RuntimeError('Particle ID channel missing')
            previous=dict(zip(data['attr_nx_id'].tolist(),data['positions']))
    for entry in row['components']:
        if entry['kind']=='volume':
            volumes.append(entry); continue
        data=np.load(path.parent/entry['file'])
        if entry['kind']=='pointcloud':
            if 'attr_nx_id' not in data: raise RuntimeError('Particle ID channel missing')
            positions=data['positions']; ids=data['attr_nx_id']
            for i,(p,identity) in enumerate(zip(positions,ids)):
                p=p.copy()
                if variant=='black-suture':
                    p=np.array((np.sign(p[0])*(.4+abs(p[0])*.45),p[2]*.15-.22,(p[1]+.7)*1.1+.15))
                if np.linalg.norm(p[:2])>4.8: continue
                layer='front' if p[1]<-.2 else 'rear'
                geometry.shard(layer,tuple(p),(.014*fade,.014*fade,.026*fade),material=2 if i%11==0 else 1)
                if variant!='black-suture' and int(identity)%4==0 and int(identity) in previous:
                    old=previous[int(identity)]
                    if np.linalg.norm(old-p)<1.5:
                        geometry.tube('luminous',[tuple(old),tuple(p)],.004*fade,2 if i%11==0 else 3,4)
        elif entry['kind']=='mesh' and len(data['polygon_sizes']):
            positions=data['positions'].copy()
            native=positions.copy()
            split=window(.55,1.5,2.8,4.2,(frame-1)/60)
            positions[:,0]=np.sign(native[:,0])*(.4*split+np.abs(native[:,0])*.45)
            positions[:,1]=native[:,2]*.15-.22
            positions[:,2]=(native[:,1]+.7)*1.1+.15
            positions[:,0]*=fade;positions[:,2]*=fade
            faces=[]; offset=0
            for n in data['polygon_sizes']:
                faces.append(tuple(data['loops'][offset:offset+n])); offset+=n
            geometry.mesh('rear',positions,faces,0)
    return volumes


def realize(scene,basis,geometry,mats):
    for layer,part in geometry.parts.items():
        obj=scene.objects.get('arrival_'+layer)
        if not obj:
            obj=bpy.data.objects.new('arrival_'+layer,bpy.data.meshes.new(layer)); scene.collection.objects.link(obj)
        old=obj.data; mesh=bpy.data.meshes.new(layer)
        mesh.from_pydata(part['vertices'],[],part['faces']); mesh.update()
        for mat in mats: mesh.materials.append(mat)
        for p,material in zip(mesh.polygons,part['materials']): p.material_index=material; p.use_smooth=material!=0
        obj.data=mesh; obj.matrix_world=basis.to_4x4()
        if old.users==0: bpy.data.meshes.remove(old)


def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--variant',required=True); parser.add_argument('--simulation',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True); parser.add_argument('--frames',default='1-288'); parser.add_argument('--samples',type=int,default=32)
    parser.add_argument('--layers',default=','.join(LAYERS))
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    args.output.mkdir(parents=True,exist_ok=True)
    frame_list=list(range(1,289)) if args.frames=='1-288' else [int(f) for f in args.frames.split(',')]
    layers=args.layers.split(','); report={'variant':args.variant,'fps':60,'frames':288,'rendered':[],'state':'running'}
    dest=args.output/'render-manifest.json'; started=time.monotonic()
    if args.resume:
        if args.frames!='1-288' or layers!=list(LAYERS): raise ValueError('Resume requires the full production frame/layer set')
        report=json.loads(dest.read_text())
        completed=[row['frame'] for row in report['rendered']]
        if report['variant']!=args.variant or completed!=list(range(1,len(completed)+1)):
            raise ValueError('Resume inventory is not a contiguous matching prefix')
        for frame in completed:
            for layer in layers:
                if not (args.output/layer/f'{frame:04d}.png').is_file(): raise ValueError('Missing completed frame')
        attempt=len(list(args.output.glob('render-attempt-*.json')))+1
        (args.output/f'render-attempt-{attempt:02d}.json').write_bytes(dest.read_bytes())
        report.pop('error',None);report['state']='running'
        report.setdefault('resumptions',[]).append({'completed_frames':len(completed),'reason':'Release retained VDB data and idle native GPU allocations'})
        frame_list=frame_list[len(completed):]
    lock=GpuLock()
    try:
        if any(d['free']<1024**3 for d in gpu_memory()): raise RuntimeError('Insufficient VRAM headroom')
        scene,basis,resources,preset=setup(args); mats=materials(args.variant)
        report.update(resources=resources,preset=preset,simulation=str(args.simulation.resolve()),native_extension_loaded=any('insydium_nexus' in k for k in bpy.context.preferences.addons.keys()))
        for frame in frame_list:
            tick=time.monotonic(); scene.frame_set(frame)
            g=build(args.variant,frame)
            volumes=add_simulation(g,args.simulation,frame,args.variant)
            realize(scene,basis,g,mats)
            # Native VDB is retained and rendered as a bounded, low-density rear veil.
            for obj in list(scene.objects):
                if obj.type=='VOLUME':
                    old_volume=obj.data
                    bpy.data.objects.remove(obj,do_unlink=True)
                    if old_volume.users==0: bpy.data.volumes.remove(old_volume)
            for entry in volumes:
                if 'density' not in entry['grids']: raise RuntimeError('Required smoke density grid missing')
                volume=bpy.data.volumes.new('arrival cached volume'); volume.filepath=str((args.simulation/'evaluated'/entry['file']).resolve())
                obj=bpy.data.objects.new('arrival_volume',volume); scene.collection.objects.link(obj)
                obj.matrix_world=basis.to_4x4()@Matrix(entry['matrix'])
                mat=bpy.data.materials.get('arrival smoke')
                if mat is None:
                    mat=bpy.data.materials.new('arrival smoke'); mat.use_nodes=True; nodes=mat.node_tree.nodes; nodes.clear()
                    out=nodes.new('ShaderNodeOutputMaterial'); vol=nodes.new('ShaderNodeVolumePrincipled')
                    vol.inputs['Color'].default_value=(.12,.10,.18,1)
                    attr=nodes.new('ShaderNodeAttribute'); attr.attribute_name='density'
                    mul=nodes.new('ShaderNodeMath'); mul.operation='MULTIPLY'; mul.inputs[1].default_value=.3
                    mat.node_tree.links.new(attr.outputs['Fac'],mul.inputs[0]); mat.node_tree.links.new(mul.outputs[0],vol.inputs['Density'])
                    mat.node_tree.links.new(vol.outputs['Volume'],out.inputs['Volume'])
                next(n for n in mat.node_tree.nodes if n.type=='MATH').inputs[1].default_value=.9*window(0,.3,3.4,4.78,(frame-1)/60)
                volume.materials.append(mat)
            for layer in layers:
                for obj in scene.objects:
                    if obj.type=='MESH': obj.hide_render=obj.name!='arrival_'+layer
                    elif obj.type=='VOLUME': obj.hide_render=layer!='rear'
                folder=args.output/layer; folder.mkdir(exist_ok=True)
                scene.render.filepath=str((folder/f'{frame:04d}.png').resolve())
                bpy.ops.render.render(write_still=True)
            memory=gpu_memory()
            if any(d['free']<1024**3 for d in memory): raise RuntimeError('VRAM headroom fell below 1 GiB')
            report['rendered'].append({'frame':frame,'seconds':time.monotonic()-tick,'gpu':memory,
                'vertices':{k:len(v['vertices']) for k,v in g.parts.items()}})
            dest.write_text(json.dumps(report,indent=2))
            if frame==frame_list[len(frame_list)//2]:
                for obj in scene.objects: obj.hide_render=False
                bpy.ops.wm.save_as_mainfile(filepath=str((args.output/'representative-scene.blend').resolve()),copy=True)
        report['state']='complete'
    except Exception:
        report.update(state='failed',error=traceback.format_exc()); raise
    finally:
        report['wall_seconds']=sum(row['seconds'] for row in report['rendered']); dest.write_text(json.dumps(report,indent=2)); lock.close()


if __name__=='__main__': main()
