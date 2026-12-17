"""Build four grounded, connected one-tile Bloom overlays without replacing terrain.

Procedural roots meet matching cardinal edge anchors. Every plate, pore and skin
patch either intersects a root or seats on the ground; no imported source changes.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
records=[]


def material(name,color,emission=0):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*color,1)
    shader.inputs['Roughness'].default_value=.78
    if emission:
        shader.inputs['Emission Color'].default_value=(*color,1)
        shader.inputs['Emission Strength'].default_value=emission
    return mat


root_material=material('Mineral black root',(.055,.035,.075))
skin_material=material('Ochre grounded skin',(.15,.075,.025))
plate_material=material('Dry ceramic crust',(.46,.40,.31))
pore_material=material('Restrained violet pore',(.28,.10,.42),.8)


def declare(obj,variation,role,support):
    obj.driver_add('hide_render').driver.expression=f'frame != {variation+1}'
    records.append({'object':obj.name,'variation':variation+1,'role':role,'support':support})


def tube(name,points,radius,variation):
    curve=bpy.data.curves.new(name,'CURVE');curve.dimensions='3D'
    curve.bevel_depth=radius;curve.bevel_resolution=3
    spline=curve.splines.new('POLY');spline.points.add(len(points)-1)
    for i,(point,position) in enumerate(zip(spline.points,points)):
        point.co=(*position,1);point.radius=.8+.2*math.sin(math.pi*i/(len(points)-1))
    obj=bpy.data.objects.new(name,curve);bpy.context.scene.collection.objects.link(obj)
    curve.materials.append(root_material)
    bpy.ops.object.select_all(action='DESELECT');bpy.context.view_layer.objects.active=obj;obj.select_set(True)
    bpy.ops.object.convert(target='MESH');obj.select_set(False)
    declare(obj,variation,'structural root','Lower root surface intersects ground; endpoints join core, trunk or shared tile edge')


def lobe(name,position,scale,mat,variation,role,support):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1,location=position)
    obj=bpy.context.object;obj.name=name;obj.scale=scale;obj.data.materials.append(mat)
    for polygon in obj.data.polygons:polygon.use_smooth=True
    if mat==pore_material:obj.lightgroup='Lights'
    declare(obj,variation,role,support)


for variation in range(4):
    centre=(.035*math.sin(variation*1.7),.035*math.cos(variation*1.3),.014)
    lobe(f'geo_blight_core_{variation}',centre,(.09,.075,.025),root_material,variation,
        'structural core','Core overlaps all four trunks and intersects ground')
    for branch in range(4):
        angle=branch*math.pi/2;points=[]
        for step in range(25):
            t=step/24;bend=.045*math.sin(math.pi*t)*math.sin(2*math.pi*t+variation+branch)
            points.append((centre[0]*(1-t)+.5*t*math.cos(angle)-bend*math.sin(angle),
                centre[1]*(1-t)+.5*t*math.sin(angle)+bend*math.cos(angle),.014))
        tube(f'geo_blight_trunk_{variation}_{branch}',points,.028,variation)
        start=points[11]
        end=(.31*math.cos(angle+.65),.31*math.sin(angle+.65),.012)
        twig=[tuple(start[axis]*(1-t/16)+end[axis]*t/16 for axis in range(3)) for t in range(17)]
        tube(f'geo_blight_twig_{variation}_{branch}',twig,.018,variation)
        if branch==(variation+1)%4:
            lobe(f'geo_blight_crust_{variation}',(start[0],start[1],.045),(.075,.05,.022),plate_material,
                variation,'surface plate','Lower crust intersects the supporting trunk')
        if branch%2==variation%2:
            p=points[7]
            lobe(f'geo_glow_blight_pore_{variation}_{branch}',(p[0],p[1],.043),(.025,.025,.018),pore_material,
                variation,'emissive pore','Pore lower surface overlaps trunk; no detached halo geometry')
        # Irregular flattened skin leaves open ground between its lobes.
        p=points[15]
        lobe(f'geo_blight_skin_{variation}_{branch}',(p[0],p[1],.007),
            (.08+.01*variation,.055,.012),skin_material,variation,'ground membrane',
            'Flattened skin intersects ground and trunk; underlying native tile is unchanged')

# The preset camera foreshortens the ground-plane Y axis by cos(45 degrees).
# Precompensate the whole connected assembly, including lobe translations and
# dimensions, so shared endpoints register on the square native tile grid.
for obj in bpy.data.objects:
    if obj.type=='MESH':
        obj.location.y*=math.sqrt(2);obj.scale.y*=math.sqrt(2)
bpy.context.scene.frame_start=1;bpy.context.scene.frame_end=4;bpy.context.scene.frame_set(1)
args.output.parent.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
args.output.with_suffix('.json').write_text(json.dumps({'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'variations':4,'footprint':[1,1],'source_footprint':[1.1,1.6],
    'ground_y_compensation':math.sqrt(2),'native_edge_anchors':[[.5,0],[-.5,0],[0,.5],[0,-.5]],
    'objects':records,'omitted_meshes':[],'review':'Requires raw and native terrain appearance review'},indent=2)+'\n')
