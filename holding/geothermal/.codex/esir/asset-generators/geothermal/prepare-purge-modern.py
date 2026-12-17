"""Prepare fresh, verified modern FLIP meshes for the three native foam families.

Art transforms and cyclic material motion are explicit. The travelling packet
loses solver translation; the impact retains solver lifetime and spreading.
The steady spine uses successive solver poses and a periodic surface pattern.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--family',choices=('spine','particle','splash'),required=True)
parser.add_argument('--pilot',action='store_true',help='Five representative production poses, never a shipping cycle')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
assert bpy.app.version==(5,3,0) and not args.output.exists()
args.output.parent.mkdir(parents=True,exist_ok=True)
digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
record=json.loads(args.input.with_suffix('.json').read_text())
receipt=json.loads(args.input.with_name('verified.json').read_text())
assert record['backend']=='flip-1.8.9-blender-5.3.0' and record['package_type']=='source'
assert record['output_sha256']==receipt['input_sha256']==digest(args.input) and receipt['passed']
assert receipt['manifest_sha256']==digest(args.input.with_suffix('.json'))
bpy.ops.wm.open_mainfile(filepath=str(args.input.resolve()),use_scripts=False)
bpy.context.preferences.filepaths.save_version=0
original=bpy.context.scene;scene=bpy.data.scenes.new('Modern chemical foam '+args.family)
production_frames=[1,8,16,24,32] if args.pilot else list(range(1,33))
scene.frame_start=1;scene.frame_end=len(production_frames);scene.render.fps=60
poses=record['poses']
assert len(poses)==32
boxes=[item['world_bounds'] for pose in poses for item in pose['objects'] if item['world_bounds']]
low=Vector([min(box[0][i] for box in boxes) for i in range(3)])
high=Vector([max(box[1][i] for box in boxes) for i in range(3)])
centre=(low+high)/2
if args.family=='splash':
    radius=max(math.hypot(p.x-centre.x,p.y-centre.y) for obj in original.objects
        for p in (obj.matrix_world@v.co for v in obj.data.vertices))
    scale=2.30/radius
elif args.family=='particle':
    spans=[]
    for pose in poses:
        bounds=[item['world_bounds'] for item in pose['objects'] if item['kind']=='surface' and item['world_bounds']]
        if bounds:spans.append(max(b[1][0] for b in bounds)-min(b[0][0] for b in bounds))
    scale=.9/max(spans)
else:scale=2.1/(high.x-low.x)

def material(role,frame):
    mat=bpy.data.materials.new(f'{args.family}_{role}_{frame}');mat.use_nodes=True
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    shader=nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(.58,.72,.69,1) if role=='surface' else (.76,.86,.83,1)
    shader.inputs['Roughness'].default_value=.78
    shader.inputs['Specular IOR Level'].default_value=.18
    coordinates=nodes.new('ShaderNodeTexCoord')
    noise=nodes.new('ShaderNodeTexNoise');noise.noise_dimensions='4D'
    noise.inputs['Scale'].default_value=28;noise.inputs['Detail'].default_value=2
    phase=math.tau*(frame-1)/32
    motion=nodes.new('ShaderNodeVectorMath');motion.operation='ADD'
    motion.inputs[1].default_value=(.18*math.sin(phase),0,0)
    noise.inputs['W'].default_value=.18*math.cos(phase)
    # Object coordinates remain fixed across changing mesh bounds. Generated
    # coordinates would rescale the holes as the impact spreads and dissolves.
    links.new(coordinates.outputs['Object'],motion.inputs[0]);links.new(motion.outputs[0],noise.inputs['Vector'])
    bump=nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.22;bump.inputs['Distance'].default_value=.012
    links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    density=nodes.new('ShaderNodeTexNoise');density.noise_dimensions='4D'
    density.inputs['Scale'].default_value=2.1 if args.family=='splash' else 5;density.inputs['Detail'].default_value=2
    density.inputs['W'].default_value=.18*math.cos(phase)
    links.new(motion.outputs[0],density.inputs['Vector'])
    coverage=nodes.new('ShaderNodeMapRange');coverage.clamp=True
    coverage.inputs['From Min'].default_value=.44 if args.family=='splash' else .28
    coverage.inputs['From Max'].default_value=.66 if args.family=='splash' else .7
    coverage.inputs['To Min'].default_value=0 if args.family=='splash' else .12 if role=='surface' else .1
    coverage.inputs['To Max'].default_value=.72 if args.family=='splash' else .85 if role=='surface' else .5
    links.new(density.outputs['Fac'],coverage.inputs['Value'])
    life=nodes.new('ShaderNodeAttribute');life.attribute_name='flip_lifetime'
    remaining=nodes.new('ShaderNodeMapRange');remaining.clamp=True
    remaining.inputs['From Min'].default_value=0;remaining.inputs['From Max'].default_value=.16
    links.new(life.outputs['Fac'],remaining.inputs['Value'])
    alpha=nodes.new('ShaderNodeMath');alpha.operation='MULTIPLY'
    links.new(coverage.outputs['Result'],alpha.inputs[0]);links.new(remaining.outputs['Result'],alpha.inputs[1])
    geometry=nodes.new('ShaderNodeNewGeometry');front=nodes.new('ShaderNodeMath');front.operation='SUBTRACT'
    front.inputs[0].default_value=1;links.new(geometry.outputs['Backfacing'],front.inputs[1])
    single_surface=nodes.new('ShaderNodeMath');single_surface.operation='MULTIPLY'
    links.new(alpha.outputs[0],single_surface.inputs[0]);links.new(front.outputs[0],single_surface.inputs[1]);alpha=single_surface
    # The native spine repeats short segments. Soften only its extreme ends;
    # do not dissolve the whole connected jet to disguise the loop boundary.
    if args.family=='spine':
        separate=nodes.new('ShaderNodeSeparateXYZ');links.new(coordinates.outputs['Object'],separate.inputs[0])
        position=nodes.new('ShaderNodeMapRange');position.clamp=True
        position.inputs['From Min'].default_value=(low.x-centre.x)*scale
        position.inputs['From Max'].default_value=(high.x-centre.x)*scale
        links.new(separate.outputs['X'],position.inputs['Value'])
        entry=nodes.new('ShaderNodeMapRange');entry.clamp=True;entry.interpolation_type='SMOOTHSTEP'
        entry.inputs['From Min'].default_value=0;entry.inputs['From Max'].default_value=.18
        exit=nodes.new('ShaderNodeMapRange');exit.clamp=True;exit.interpolation_type='SMOOTHSTEP'
        exit.inputs['From Min'].default_value=.82;exit.inputs['From Max'].default_value=1
        exit.inputs['To Min'].default_value=1;exit.inputs['To Max'].default_value=0
        links.new(position.outputs['Result'],entry.inputs['Value']);links.new(position.outputs['Result'],exit.inputs['Value'])
        edge=nodes.new('ShaderNodeMath');edge.operation='MINIMUM'
        links.new(entry.outputs['Result'],edge.inputs[0]);links.new(exit.outputs['Result'],edge.inputs[1])
        multiply=nodes.new('ShaderNodeMath');multiply.operation='MULTIPLY'
        links.new(alpha.outputs[0],multiply.inputs[0]);links.new(edge.outputs[0],multiply.inputs[1]);alpha=multiply
        # Native composition exposed the straight transverse cut as a ribbon.
        # Give the connecting film a narrow continuous core and a spatially
        # varying fringe. The native spine separately keeps its 20% opacity.
        transverse=nodes.new('ShaderNodeMath');transverse.operation='ABSOLUTE'
        links.new(separate.outputs['Y'],transverse.inputs[0])
        width=nodes.new('ShaderNodeMapRange');width.clamp=True
        width.inputs['From Min'].default_value=.2;width.inputs['From Max'].default_value=.8
        width.inputs['To Min'].default_value=.08;width.inputs['To Max'].default_value=.22
        links.new(density.outputs['Fac'],width.inputs['Value'])
        fringe=nodes.new('ShaderNodeMapRange');fringe.clamp=True;fringe.interpolation_type='SMOOTHERSTEP'
        fringe.inputs['From Min'].default_value=.025
        fringe.inputs['To Min'].default_value=1;fringe.inputs['To Max'].default_value=0
        links.new(width.outputs['Result'],fringe.inputs['From Max'])
        links.new(transverse.outputs[0],fringe.inputs['Value'])
        softened=nodes.new('ShaderNodeMath');softened.operation='MULTIPLY'
        links.new(alpha.outputs[0],softened.inputs[0]);links.new(fringe.outputs['Result'],softened.inputs[1]);alpha=softened
    clear=nodes.new('ShaderNodeBsdfTransparent');mix=nodes.new('ShaderNodeMixShader')
    links.new(alpha.outputs[0],mix.inputs[0]);links.new(clear.outputs[0],mix.inputs[1]);links.new(shader.outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],nodes.get('Material Output').inputs['Surface'])
    return mat

inventory=[];empty=[];last_core=None
for frame,production_frame in enumerate(production_frames,1):
    pose=poses[production_frame-1]
    sources=[bpy.data.objects[item['name']] for item in pose['objects']]
    points=[obj.matrix_world@v.co for obj in sources for v in obj.data.vertices]
    if production_frame==32 and args.family!='spine':
        assert not points, 'Final native tail must select an actually empty solver pose'
    if not points:empty.append(frame)
    pivot=centre.copy()
    if args.family=='particle':
        core=[obj.matrix_world@v.co for obj in sources if obj['presentation_role']=='surface' for v in obj.data.vertices]
        if core:
            pivot.x=(min(p.x for p in core)+max(p.x for p in core))/2
            last_core=(pivot.x,pose['simulation_frame'])
        elif last_core:pivot.x=last_core[0]+7*(pose['simulation_frame']-last_core[1])/30
    row={'frame':frame,'production_frame':production_frame,'simulation_frame':pose['simulation_frame'],'components':[]}
    for source in sources:
        obj=source.copy();obj.data=source.data.copy();obj.animation_data_clear()
        role=source['presentation_role'];obj.name=f'geo_{args.family}_{frame:02}_{role}'
        scene.collection.objects.link(obj)
        for vertex in obj.data.vertices:
            p=source.matrix_world@vertex.co
            if args.family=='splash':
                p=Vector(((p.x-centre.x)*scale,(p.y-centre.y)*scale*math.sqrt(2),max(0,p.z)*scale*.4+.015))
            else:
                p=(p-pivot)*scale
                if args.family=='spine':
                    # Native segments repeat along the trajectory. Equalize the
                    # fan's transverse envelope so it cannot tile as triangles;
                    # preserve the solver's uneven surface and advected detail.
                    u=max(0,min(1,(p.x/scale+pivot.x-low.x)/(high.x-low.x)))
                    p.y*=min(2.5,1/(.35+.65*u))
                p.z=p.z*.6+.12
            vertex.co=p
        obj.matrix_world=Matrix.Identity(4)
        obj.data.materials.clear();obj.data.materials.append(material(role,production_frame))
        for poly in obj.data.polygons:poly.material_index=0;poly.use_smooth=True
        for sample in range(1,len(production_frames)+1):
            obj.hide_render=frame in empty or sample!=frame;obj.keyframe_insert('hide_render',frame=sample)
        obj.data.update()
        row['components'].append({'name':obj.name,'role':role,'vertices':len(obj.data.vertices),
            'polygons':len(obj.data.polygons),'expected_visibility':'not-present' if frame in empty or not obj.data.vertices else 'visible'})
    inventory.append(row)
bpy.context.window.scene=scene;scene.frame_set(1);bpy.context.view_layer.update()
bpy.data.libraries.write(str(args.output.resolve()),{scene},path_remap='RELATIVE')
report={'family':args.family,'frames':len(production_frames),'pilot':args.pilot,'production_frames':production_frames,'empty_frames':empty,'generator_sha256':digest(Path(__file__)),
    'source':str(args.input),'source_sha256':digest(args.input),'source_manifest_sha256':digest(args.input.with_suffix('.json')),
    'transfer_receipt_sha256':digest(args.input.with_name('verified.json')),'output_sha256':digest(args.output),
    'backend':record['backend'],'scale':scale,'source_centre':list(centre),'poses':inventory,
    'shadow':'review evidence only','native_loop_frames':3 if args.family=='particle' else None,
    'loop_period':32 if args.family=='spine' else 3 if args.family=='particle' else None,
    'splash_max_ground_radius_tiles':2.30 if args.family=='splash' else None,
    'motion':'successive steady solver poses and cyclic material advection; wrap requires review' if args.family=='spine' else 'ordered solver poses with native fluid lifetime',
    'appearance':'pale rough connected foam; lifetime opacity; no moving drain or authored beads','appearance_verdict':'unverified'}
args.output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'family':args.family,'frames':len(production_frames),'pilot':args.pilot,'empty':empty,'scale':scale}))
