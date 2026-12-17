"""Render an analytic elliptical kernel for every recorded NeXus particle."""
import math
import bpy
import numpy as np
from variant_art import footprints, camera_center

def material():
    mat=bpy.data.materials.new("Native particle optical coverage")
    mat.use_nodes=True
    nodes=mat.node_tree.nodes
    links=mat.node_tree.links
    def connect(src,dst):
        links.new(src,dst)
    def ramp(value,start,end,low,high):
        node=nodes.new("ShaderNodeMapRange")
        node.clamp=True
        for i,x in enumerate((start,end,low,high),1):
            node.inputs[i].default_value=x
        connect(value,node.inputs[0])
        return node.outputs[0]
    def math_node(operation,*inputs):
        node=nodes.new("ShaderNodeMath")
        node.operation=operation
        for i,value in enumerate(inputs):
            connect(value,node.inputs[i])
        return node.outputs[0]
    coords=nodes.new("ShaderNodeTexCoord")
    distance=nodes.new("ShaderNodeVectorMath")
    distance.operation="DISTANCE"
    connect(coords.outputs["UV"],distance.inputs[0])
    distance.inputs[1].default_value=(.5,.5,0.)
    edge=distance.outputs["Value"]
    inner=ramp(edge,0.,.21,0.,1.)
    outer=ramp(edge,.21,.5,1.,0.)
    core=nodes.new("ShaderNodeVertexColor")
    core.layer_name="Core"
    shoulder=nodes.new("ShaderNodeVertexColor")
    shoulder.layer_name="Shoulder"
    mix=nodes.new("ShaderNodeMixRGB")
    connect(inner,mix.inputs[0])
    connect(core.outputs["Color"],mix.inputs[1])
    connect(shoulder.outputs["Color"],mix.inputs[2])
    difference=math_node("SUBTRACT",shoulder.outputs["Alpha"],core.outputs["Alpha"])
    shape=math_node("MULTIPLY_ADD",difference,inner,core.outputs["Alpha"])
    alpha=math_node("MULTIPLY",outer,shape)
    light=nodes.new("ShaderNodeEmission")
    connect(mix.outputs[0],light.inputs[0])
    surface=nodes.new("ShaderNodeMixShader")
    connect(alpha,surface.inputs[0])
    connect(nodes.new("ShaderNodeBsdfTransparent").outputs[0],surface.inputs[1])
    connect(light.outputs[0],surface.inputs[2])
    connect(surface.outputs[0],nodes.get("Material Output").inputs[0])
    return mat

def page(scene,mat,path,key,variant,role,ticks,poses,shade=footprints,center=None,tile=256,span=2.65):
    cols=min(8,len(ticks))
    rows=math.ceil(len(ticks)/cols)
    particles=[]
    dx,dy=camera_center(key,role) if center is None else center
    for i,tick in enumerate(ticks):
        offset=((i%cols-(cols-1)*.5)*span-dx,((rows-1)*.5-i//cols)*span-dy)
        chunk=shade(key,variant,role,tick,poses,offset)
        if chunk is not None:
            if span>2.65:
                assert np.max(np.abs(chunk[0][:,:,:2]-offset))<span/2,(key,role,tick,"particle crossed render cell")
            particles.append(chunk)
    scene.render.resolution_x=cols*tile
    scene.render.resolution_y=rows*tile
    scene.camera.data.ortho_scale=max(rows,cols)*span
    scene.render.filepath=str(path)
    if not particles:
        # A partial final page can consist entirely of the transparent tail.
        bpy.ops.render.render(write_still=True)
        return
    xyz,core,shoulder=(np.concatenate(parts) for parts in zip(*particles))
    count=len(xyz)
    mesh=bpy.data.meshes.new("One kernel per NeXus ID")
    mesh.from_pydata(xyz.reshape(-1,3).tolist(),[],np.arange(count*4).reshape(-1,4).tolist())
    mesh.materials.append(mat)
    uv=mesh.uv_layers.new(name="Footprint")
    uv.uv.foreach_set("vector",np.tile(np.array([0,0,1,0,1,1,0,1],np.float32),count))
    for label,rgba in (("Core",core),("Shoulder",shoulder)):
        layer=mesh.color_attributes.new(name=label,type="FLOAT_COLOR",domain="POINT")
        layer.data.foreach_set("color",np.repeat(rgba.astype(np.float32),4,axis=0).ravel())
    obj=bpy.data.objects.new("Native emitter footprints",mesh)
    scene.collection.objects.link(obj)
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.meshes.remove(mesh)
