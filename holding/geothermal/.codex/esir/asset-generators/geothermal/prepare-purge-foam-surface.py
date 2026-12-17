"""Four-pose research pilot: connected foam coverage with cellular pores.

Original node construction informed by Blender's Voronoi/Noise documentation,
Meta North Star's coverage/detail separation and Yingst/Alford/Parberry's
clustered foam dissipation. No third-party artwork or code is copied.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy

parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.save_version=0
mat=bpy.data.materials.new('Connected sterilizing foam');mat.use_nodes=True
nodes=mat.node_tree.nodes;nodes.clear();links=mat.node_tree.links


def node(kind,name):
    result=nodes.new(kind);result.label=name;return result


def wire(value,socket):
    if isinstance(value,(int,float,tuple)):socket.default_value=value
    else:links.new(value,socket)


def math_node(operation,a,b=0):
    result=node('ShaderNodeMath',operation);result.operation=operation
    wire(a,result.inputs[0]);wire(b,result.inputs[1]);return result.outputs[0]


def remap(value,minimum,maximum):
    result=node('ShaderNodeMapRange','Smooth coverage threshold');result.interpolation_type='SMOOTHSTEP'
    wire(value,result.inputs['Value']);wire(minimum,result.inputs['From Min']);wire(maximum,result.inputs['From Max'])
    result.clamp=True;return result.outputs[0]


uv=node('ShaderNodeTexCoord','Surface coordinates').outputs['UV']
center=node('ShaderNodeVectorMath','Centered square');center.operation='SUBTRACT'
wire(uv,center.inputs[0]);wire((.5,.5,0),center.inputs[1])
length=node('ShaderNodeVectorMath','Physical radius');length.operation='LENGTH';wire(center.outputs[0],length.inputs[0])
noise=node('ShaderNodeTexNoise','Large connected coverage');noise.noise_dimensions='4D'
wire(uv,noise.inputs['Vector']);noise.inputs['Scale'].default_value=5;noise.inputs['Detail'].default_value=3
noise.inputs['Roughness'].default_value=.65
warp=node('ShaderNodeVectorMath','Irregular cell distortion');warp.operation='SCALE'
wire(noise.outputs['Color'],warp.inputs[0]);warp.inputs['Scale'].default_value=.22
coords=node('ShaderNodeVectorMath','Warped cellular coordinates');coords.operation='ADD'
wire(uv,coords.inputs[0]);wire(warp.outputs[0],coords.inputs[1])
cells=node('ShaderNodeTexVoronoi','Connected bubble walls');cells.voronoi_dimensions='2D';cells.feature='DISTANCE_TO_EDGE'
wire(coords.outputs[0],cells.inputs['Vector']);cells.inputs['Scale'].default_value=38
walls=math_node('SUBTRACT',1,remap(cells.outputs['Distance'],.02,.13))
detail=node('ShaderNodeTexNoise','Microfoam texture');wire(coords.outputs[0],detail.inputs['Vector'])
detail.inputs['Scale'].default_value=75;detail.inputs['Detail'].default_value=2
age=node('ShaderNodeValue','Dissipation threshold')
radius=node('ShaderNodeValue','Expanding splash radius')
coverage=remap(noise.outputs['Fac'],age.outputs[0],math_node('ADD',age.outputs[0],.14))
ragged_radius=math_node('MINIMUM',.48,math_node('ADD',radius.outputs[0],math_node('MULTIPLY',math_node('SUBTRACT',noise.outputs['Fac'],.5),.28)))
envelope=math_node('SUBTRACT',1,remap(length.outputs['Value'],math_node('SUBTRACT',ragged_radius,.035),ragged_radius))
# Large connected coverage carries the shape. Cell walls modulate the surface;
# they do not become isolated opaque circles or a naked wire lattice.
porosity=math_node('ADD',.15,math_node('MULTIPLY',walls,.80))
alpha=math_node('MULTIPLY',envelope,math_node('MULTIPLY',coverage,porosity))
shader=node('ShaderNodeBsdfPrincipled','Pale wet lather');shader.inputs['Roughness'].default_value=.58
shader.inputs['Specular IOR Level'].default_value=.28
ramp=node('ShaderNodeValToRGB','Cool relief');ramp.color_ramp.elements[0].color=(.27,.48,.5,1)
ramp.color_ramp.elements[1].color=(.70,.82,.80,1);wire(math_node('ADD',.25,math_node('MULTIPLY',walls,.75)),ramp.inputs[0])
wire(ramp.outputs['Color'],shader.inputs['Base Color'])
bump=node('ShaderNodeBump','Foam relief');bump.inputs['Strength'].default_value=.25;bump.inputs['Distance'].default_value=.045
wire(math_node('ADD',math_node('MULTIPLY',walls,.8),math_node('MULTIPLY',detail.outputs['Fac'],.2)),bump.inputs['Height'])
wire(bump.outputs['Normal'],shader.inputs['Normal'])
clear=node('ShaderNodeBsdfTransparent','Open pores');mix=node('ShaderNodeMixShader','True alpha')
wire(alpha,mix.inputs[0]);wire(clear.outputs[0],mix.inputs[1]);wire(shader.outputs[0],mix.inputs[2])
output=node('ShaderNodeOutputMaterial','Output');wire(mix.outputs[0],output.inputs['Surface'])

bpy.ops.mesh.primitive_grid_add(x_subdivisions=64,y_subdivisions=64,size=5)
obj=bpy.context.object;obj.name='geo_connected_foam_sheet';obj.data.materials.append(mat)
for vertex in obj.data.vertices:
    x,y=vertex.co.x,vertex.co.y;r=math.hypot(x,y)/2.5
    vertex.co.z=.035+.10*max(0,1-r)*math.sin(r*8)**2;vertex.co.y*=math.sqrt(2)
for frame,(extent,threshold,w) in enumerate(((.24,.42,0),(.43,.43,.12),(.45,.49,.25),(.46,.57,.36)),1):
    radius.outputs[0].default_value=extent;radius.outputs[0].keyframe_insert('default_value',frame=frame)
    age.outputs[0].default_value=threshold;age.outputs[0].keyframe_insert('default_value',frame=frame)
    noise.inputs['W'].default_value=w;noise.inputs['W'].keyframe_insert('default_value',frame=frame)
bpy.context.scene.frame_end=4;bpy.context.scene.frame_set(1)
args.output.parent.mkdir(parents=True,exist_ok=True);bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
args.output.with_suffix('.json').write_text(json.dumps({'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'pilot':True,'frames':4,'method':'single connected surface; warped cellular detail and eroding coverage mask',
    'native_radius_limit':2.5,'paid_generation':False},indent=2)+'\n')
