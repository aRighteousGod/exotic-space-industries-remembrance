"""Soft, overlapping colored billows with material alpha rather than hard disks."""
import math
import random


def puff(api,name,center,radius,color,alpha,seed,role='base'):
    rng=random.Random(seed)
    shape=[(math.cos(i*math.tau/32)*radius*(.94+rng.random()*.08),
            math.sin(i*math.tau/32)*radius*(.80+rng.random()*.08)) for i in range(32)]
    mat=api.shared.material(name,color,emission=1.15 if role=='glow' else .18,alpha=alpha)
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    bsdf=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    coords=nodes.new('ShaderNodeTexCoord')
    center_node=nodes.new('ShaderNodeVectorMath');center_node.operation='SUBTRACT'
    center_node.inputs[1].default_value=(.5,.5,0)
    links.new(coords.outputs['Generated'],center_node.inputs[0])
    flatten=nodes.new('ShaderNodeVectorMath');flatten.operation='MULTIPLY'
    flatten.inputs[1].default_value=(1,1,0)
    links.new(center_node.outputs['Vector'],flatten.inputs[0])
    length=nodes.new('ShaderNodeVectorMath');length.operation='LENGTH'
    links.new(flatten.outputs['Vector'],length.inputs[0])
    fade=nodes.new('ShaderNodeMath');fade.operation='SUBTRACT';fade.inputs[0].default_value=.53
    links.new(length.outputs['Value'],fade.inputs[1])
    ramp=nodes.new('ShaderNodeMath');ramp.operation='MULTIPLY';ramp.inputs[1].default_value=3.6;ramp.use_clamp=True
    links.new(fade.outputs[0],ramp.inputs[0])
    opacity=nodes.new('ShaderNodeMath');opacity.operation='MULTIPLY';opacity.inputs[1].default_value=alpha
    links.new(ramp.outputs[0],opacity.inputs[0]);links.new(opacity.outputs[0],bsdf.inputs['Alpha'])
    return api.polygon_object(name,[shape],[mat],center,0,lambda x,y:0,role=role)


def cloud(api,name,center,radius,color,shade,alpha,seed):
    x,y=center
    return [
        puff(api,name+'_shadow',(x+radius*.10,y-radius*.08,.012),radius,shade,alpha*.66,seed),
        puff(api,name+'_billow',(x-radius*.08,y+radius*.03,.018),radius*.94,color,alpha*.85,seed+1),
        puff(api,name+'_lobe',(x+radius*.28,y-radius*.19,.022),radius*.66,color,alpha*.64,seed+2),
        puff(api,name+'_reaction',(x-radius*.17,y+radius*.13,.026),radius*.39,
             tuple(min(1,c*1.16+.015) for c in color),alpha*.30,seed+3,role='glow'),
    ]
