"""Render independently frozen native effects without rebuilding their motion."""
from pathlib import Path
import hashlib
import json
import os
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
import render as shared


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def neutron_trail_material(role,impact=False):
    """Static shading of captured native color, including historical packets."""
    mat=shared.material('neutron_'+role,(.06,.32,1),emission=.4)
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    surface=next(node for node in nodes if node.type=='BSDF_PRINCIPLED')
    native=nodes.new('ShaderNodeAttribute');native.attribute_name='Color'
    if impact:
        # The solver records age attenuation in each history point's blue
        # channel. Both passes consume that signal, including the dark edge.
        channels=nodes.new('ShaderNodeSeparateColor');channels.mode='RGB'
        links.new(native.outputs['Color'],channels.inputs['Color'])
        opacity=nodes.new('ShaderNodeMath');opacity.operation='MULTIPLY';opacity.use_clamp=True
        opacity.inputs[1].default_value=1.28 if role=='base' else .88
        signal=channels.outputs['Blue']
        if role=='glow':
            window=nodes.new('ShaderNodeMapRange');window.interpolation_type='SMOOTHERSTEP'
            window.inputs['From Min'].default_value=.48
            window.inputs['From Max'].default_value=.96
            links.new(signal,window.inputs['Value']);signal=window.outputs['Result']
        links.new(signal,opacity.inputs[0]);links.new(opacity.outputs[0],surface.inputs['Alpha'])
        color=(.022,.11,.51,1) if role=='base' else (.71,.94,1,1)
        surface.inputs['Base Color'].default_value=color
        surface.inputs['Emission Color'].default_value=color
        surface.inputs['Emission Strength'].default_value=.18 if role=='base' else 1.6
        surface.inputs['Roughness'].default_value=1
        surface.inputs['Specular IOR Level'].default_value=0
        return mat
    if role=='base':
        links.new(native.outputs['Color'],surface.inputs['Base Color'])
        links.new(native.outputs['Color'],surface.inputs['Emission Color'])
    else:
        channels=nodes.new('ShaderNodeSeparateColor');channels.mode='RGB'
        links.new(native.outputs['Color'],channels.inputs['Color'])
        color=nodes.new('ShaderNodeMixRGB');color.blend_type='MIX'
        color.inputs[0].default_value=.85;color.inputs[2].default_value=(.82,.96,1,1)
        links.new(native.outputs['Color'],color.inputs[1])
        links.new(color.outputs[0],surface.inputs['Base Color'])
        links.new(color.outputs[0],surface.inputs['Emission Color'])
        power=nodes.new('ShaderNodeMath');power.operation='MULTIPLY';power.inputs[1].default_value=3
        links.new(channels.outputs['Blue'],power.inputs[0]);links.new(power.outputs[0],surface.inputs['Emission Strength'])
        opacity=nodes.new('ShaderNodeMath');opacity.operation='MULTIPLY'
        links.new(channels.outputs['Blue'],opacity.inputs[0]);links.new(channels.outputs['Blue'],opacity.inputs[1])
        links.new(opacity.outputs[0],surface.inputs['Alpha'])
    return mat


def neutron_body_material(role):
    # The maintained preset's Object output reads Combined_World. Retain a
    # diffuse contribution; an emission-only surface is black in that pass.
    return shared.material('neutron_core_'+role,
        (.015,.16,.85) if role=='base' else (.82,.97,1),
        emission=.8 if role=='base' else 2.5)


def impact_lens_shading(material,role):
    """A shallow, off-centre flash with a continuous transition into blue."""
    nodes,links=material.node_tree.nodes,material.node_tree.links
    surface=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    coords=nodes.new('ShaderNodeTexCoord')
    ramp=nodes.new('ShaderNodeValToRGB')
    if role=='base':
        field=nodes.new('ShaderNodeVectorMath');field.operation='DOT_PRODUCT'
        field.inputs[1].default_value=(.64,.36,0.)
        links.new(coords.outputs['Generated'],field.inputs[0])
        stops=[(0,(.008,.040,.22,1)),(.54,(.033,.16,.59,1)),(1,(.12,.42,.86,1))]
    else:
        plane=nodes.new('ShaderNodeVectorMath');plane.operation='MULTIPLY'
        plane.inputs[1].default_value=(1.,.78,0.)
        links.new(coords.outputs['Generated'],plane.inputs[0])
        field=nodes.new('ShaderNodeVectorMath');field.operation='DISTANCE'
        field.inputs[1].default_value=(.68,.43,0.)
        links.new(plane.outputs[0],field.inputs[0])
        stops=[(0,(.88,.97,1,.98)),(.19,(.64,.90,1,.91)),(.44,(.14,.53,.93,.53)),
               (.67,(.07,.33,.80,0)),(1,(.07,.33,.80,0))]
    ramp.color_ramp.interpolation='EASE'
    for i,(position,color) in enumerate(stops):
        element=(ramp.color_ramp.elements[0] if i==0 else
                 ramp.color_ramp.elements[-1] if i==len(stops)-1 else ramp.color_ramp.elements.new(position))
        element.position=position;element.color=color
    links.new(field.outputs['Value'],ramp.inputs[0])
    for socket in ('Base Color','Emission Color'):
        links.new(ramp.outputs['Color'],surface.inputs[socket])
    links.new(ramp.outputs['Alpha'],surface.inputs['Alpha'])
    surface.inputs['Specular IOR Level'].default_value=0.
    surface.inputs['Roughness'].default_value=1.
    surface.inputs['Emission Strength'].default_value=.18 if role=='base' else .85


def chemical_history_material():
    """Shade the native per-point age window; never reconstruct its timing."""
    mat=shared.material('hexafluoride_internal_wisp',(.08,.50,.30),emission=0.)
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    surface=next(node for node in nodes if node.type=='BSDF_PRINCIPLED')
    native=nodes.new('ShaderNodeAttribute');native.attribute_name='Color'
    channels=nodes.new('ShaderNodeSeparateColor');channels.mode='RGB'
    links.new(native.outputs['Color'],channels.inputs['Color'])
    # Native blue peaks at .4. Its stored window controls both contributions.
    opacity=nodes.new('ShaderNodeMath');opacity.operation='MULTIPLY';opacity.inputs[1].default_value=.625
    power=nodes.new('ShaderNodeMath');power.operation='MULTIPLY';power.inputs[1].default_value=.75
    links.new(channels.outputs['Blue'],opacity.inputs[0]);links.new(opacity.outputs[0],surface.inputs['Alpha'])
    links.new(channels.outputs['Blue'],power.inputs[0]);links.new(power.outputs[0],surface.inputs['Emission Strength'])
    return mat


def volume_material(key,role,impact=False):
    mat=bpy.data.materials.new(f'{key}_{role}_native_volume');mat.use_nodes=True
    nodes,links=mat.node_tree.nodes,mat.node_tree.links;nodes.clear()
    output=nodes.new('ShaderNodeOutputMaterial');volume=nodes.new('ShaderNodeVolumePrincipled')
    links.new(volume.outputs['Volume'],output.inputs['Volume'])
    density_field=nodes.new('ShaderNodeAttribute');density_field.attribute_name='density'
    support_density=density_field.outputs['Fac']
    if impact:
        # A constant density floor represents the transparent end of the
        # material's optical response. It applies equally to every native pose.
        floor=nodes.new('ShaderNodeMath');floor.operation='SUBTRACT'
        floor.inputs[1].default_value=.006
        links.new(support_density,floor.inputs[0])
        positive=nodes.new('ShaderNodeMath');positive.operation='MAXIMUM'
        positive.inputs[1].default_value=0.
        links.new(floor.outputs[0],positive.inputs[0]);support_density=positive.outputs[0]
    temperature=nodes.new('ShaderNodeAttribute');temperature.attribute_name='temperature'
    density=nodes.new('ShaderNodeMath');density.operation='MULTIPLY'
    density.inputs[1].default_value={'oxyfluoride':(40,30),'hexafluoride':(18,6),'corrosive':(8,2.5)}[key][role=='glow']
    if impact and key=='oxyfluoride':
        density.inputs[1].default_value=23. if role=='base' else 6.
    absorption=support_density
    if impact and key in {'hexafluoride','corrosive'}:
        response=nodes.new('ShaderNodeMath');response.operation='POWER'
        response.inputs[1].default_value=.72 if key=='hexafluoride' else .59
        links.new(support_density,response.inputs[0]);absorption=response.outputs[0]
        density.inputs[1].default_value=({'hexafluoride':(10.5,3.2),'corrosive':(13.,4.2)}
                                        [key][role=='glow'])
    links.new(absorption,density.inputs[0]);links.new(density.outputs[0],volume.inputs['Density'])
    colors={'oxyfluoride':(1,.21,.012),'hexafluoride':(.055,.52,.26),'corrosive':(.27,.46,.015)}
    volume.inputs['Color'].default_value=(*colors[key],1)
    volume.inputs['Blackbody Intensity'].default_value=0
    if key in {'hexafluoride','corrosive'}:
        # A thin chemical veil needs one explicit density sample. Its former
        # doubled extinction and dense glow copy obscured the native wisps.
        volume.inputs['Density Attribute'].default_value=''
    if key=='oxyfluoride':
        # Density is already sampled explicitly. The default attribute would
        # multiply it again, concentrating the image into opaque rounded cores.
        volume.inputs['Density Attribute'].default_value=''
        shift=nodes.new('ShaderNodeMath');shift.operation='SUBTRACT'
        shift.inputs[1].default_value=700 if role=='base' else (1710 if impact else 1800)
        links.new(temperature.outputs['Fac'],shift.inputs[0])
        heat=nodes.new('ShaderNodeMath');heat.operation='MULTIPLY';heat.use_clamp=True
        heat.inputs[1].default_value=1/1400 if role=='base' else (1/600 if impact else 1/400)
        links.new(shift.outputs[0],heat.inputs[0])
        mask=heat.outputs[0]
        if role=='glow':
            narrow=nodes.new('ShaderNodeMath');narrow.operation='POWER';narrow.inputs[1].default_value=2
            links.new(mask,narrow.inputs[0]);mask=narrow.outputs[0]
            hot_density=nodes.new('ShaderNodeMath');hot_density.operation='MULTIPLY'
            links.new(density.outputs[0],hot_density.inputs[0]);links.new(heat.outputs[0],hot_density.inputs[1])
            links.new(hot_density.outputs[0],volume.inputs['Density'])
            ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(1,.20,.005,1)
            ramp.color_ramp.elements[1].color=(1,1,.95,1)
            ramp.color_ramp.elements.new(.45 if impact else .25).color=(1,.65,.06,1)
            ramp.color_ramp.elements.new(.83 if impact else .50).color=(1,.98,.85,1)
            links.new(heat.outputs[0],ramp.inputs[0])
            links.new(ramp.outputs['Color'],volume.inputs['Color'])
            links.new(ramp.outputs['Color'],volume.inputs['Emission Color'])
        elif impact:
            thermal=nodes.new('ShaderNodeValToRGB')
            thermal.color_ramp.elements[0].color=(.28,.032,.005,1)
            thermal.color_ramp.elements[1].color=(1,.69,.15,1)
            thermal.color_ramp.elements.new(.36).color=(.89,.12,.006,1)
            thermal.color_ramp.elements.new(.76).color=(1,.35,.024,1)
            links.new(heat.outputs[0],thermal.inputs[0])
            links.new(thermal.outputs['Color'],volume.inputs['Color'])
            links.new(thermal.outputs['Color'],volume.inputs['Emission Color'])
        else:
            volume.inputs['Color'].default_value=(1,.20,.008,1)
            volume.inputs['Emission Color'].default_value=(1,.20,.008,1)
        # Explicit density support keeps emission out of empty/cold grid cells.
        support=nodes.new('ShaderNodeMath');support.operation='MULTIPLY'
        links.new(support_density,support.inputs[0]);links.new(mask,support.inputs[1])
        power=nodes.new('ShaderNodeMath');power.operation='MULTIPLY';power.inputs[1].default_value=12 if role=='base' else 100
        links.new(support.outputs[0],power.inputs[0]);links.new(power.outputs[0],volume.inputs['Emission Strength'])
    elif key=='corrosive' and impact:
        power=nodes.new('ShaderNodeMath');power.operation='MULTIPLY'
        power.inputs[1].default_value=.45 if role=='base' else 1.2
        links.new(absorption,power.inputs[0]);links.new(power.outputs[0],volume.inputs['Emission Strength'])
        volume.inputs['Emission Color'].default_value=(.29,.45,.048,1)
    elif role=='glow':
        power=nodes.new('ShaderNodeMath');power.operation='MULTIPLY';power.inputs[1].default_value=.5
        links.new(support_density,power.inputs[0]);links.new(power.outputs[0],volume.inputs['Emission Strength'])
        volume.inputs['Emission Color'].default_value=(*colors[key],1)
    return mat


def import_effect(path):
    root=path.parent;bundle=json.loads((root/'components.json').read_text());args=shared.preset.parse_args()
    key=bundle['family'];mapping=[];created=[];sources=[];preserved_mesh_faces=0;volume_groups=[]
    oxy_group=os.environ.get('ESIR_NATIVE_OXY_LIGHTGROUP','World')
    assert oxy_group in {'World','unassigned'}
    selected=[int(v) for v in os.environ.get('ESIR_NATIVE_POSES','').split(',') if v] or list(range(len(bundle['frames'])))
    particles=json.loads((root/'particles-verification.json').read_text())
    assert particles['passed'] and particles['native_witness_checks']
    selected_components=[c for c in ['trails','volumes','meshes'] if c in bundle['components']]
    for component in selected_components:
        source=root/bundle['components'][component]['file'];manifest=json.loads(source.with_suffix('.json').read_text())
        verification=json.loads((root/(component+'-verification.json')).read_text())
        assert verification['passed'] and verification['neXus_loaded'] is False
        assert verification['input_sha256']==sha(source)==manifest['blend_sha256']
        assert verification['manifest_sha256']==sha(source.with_suffix('.json'))
        imported=shared.original_import(source);objects={o.name:o for o in imported}
        sources.append({'component':component,'path':str(source),'sha256':sha(source)})
        for output_index,index in enumerate(selected):
            pose=manifest['poses'][index]
            for role,offset in [('base',1),('glow',0)]:
                frame=(output_index+1)*2-offset
                for entry in pose['objects']:
                    native_role=bundle.get('roles',{}).get(entry['source'])
                    if native_role and native_role!=role:continue
                    if entry['empty'] and component!='volumes':continue
                    original=objects[entry['name']]
                    obj=original.copy();obj.data=original.data.copy();obj.animation_data_clear()
                    bpy.context.scene.collection.objects.link(obj)
                    obj.name=f'native_{component}_{output_index}_{role}'
                    if component=='volumes' and key in {'oxyfluoride','hexafluoride','corrosive'}:
                        assert 'World' in bpy.context.scene.view_layers['Object'].lightgroups
                        # The maintained Object PNG exports Combined_World.
                        # Assign only copied volumes, leaving source and preset intact.
                        obj.lightgroup='' if key=='oxyfluoride' and oxy_group=='unassigned' else 'World'
                        volume_groups.append({'object':obj.name,'role':role,'group':obj.lightgroup})
                    # Static role shading preserves native positions and topology.
                    native_materials=list(obj.data.materials)
                    native_indices=[p.material_index for p in obj.data.polygons] if component=='meshes' else None
                    # Clearing Blender material slots resets polygon indices.
                    # Replace mesh slots in place so native face regions survive.
                    if component!='meshes' or key=='neutron' and bundle['kind']=='body':obj.data.materials.clear()
                    if component=='volumes':mat=volume_material(key,role,bundle['kind']=='impact')
                    elif component=='meshes' and key=='neutron' and bundle['kind']=='body':
                        obj.data.materials.append(neutron_body_material(role))
                    elif component=='meshes' and bundle['kind']=='body':
                        # The rigid body's two native generators already own
                        # separate base/glow surfaces and static materials.
                        assert key in {'arc','corrosive','compound'} and bundle.get('rigid_body')
                        for i,original_mat in enumerate(native_materials):obj.data.materials[i]=original_mat.copy()
                    elif component=='meshes':
                        for i,original_mat in enumerate(native_materials):
                            mat=original_mat.copy()
                            node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
                            node.inputs['Alpha'].default_value=1 if role=='base' or i==2 else 0
                            node.inputs['Emission Strength'].default_value=(5 if key=='oxyfluoride' else 1.5) if role=='glow' else .25
                            if key=='neutron' and bundle['kind']=='impact':
                                if 'neutron_residual_' in original_mat.name:
                                    tint=(.12,.52,.92,1)
                                    for socket in ('Base Color','Emission Color'):
                                        node.inputs[socket].default_value=tint
                                    node.inputs['Specular IOR Level'].default_value=0
                                    node.inputs['Emission Strength'].default_value=.45
                                    node.inputs['Alpha'].default_value=.65
                                else:
                                    impact_lens_shading(mat,role)
                            if key=='cryo':
                                # Static presentation of the qualified native facets.
                                # Colored mid-values survive on dark terrain; the
                                # opposing face group catches a restrained cyan glint.
                                color=[(.03,.30,.50),(.15,.68,.95),(.60,.94,1)][i]
                                node.inputs['Base Color'].default_value=(*color,1)
                                node.inputs['Emission Color'].default_value=(*color,1)
                                node.inputs['Alpha'].default_value=1 if role=='base' else [0,.22,1][i]
                                node.inputs['Emission Strength'].default_value=.65 if role=='base' else [.35,.9,1.5][i]
                                if bundle['kind']=='impact' and i<2:
                                    # The same real fracture plane appears on both sides.
                                    # Reserve the pale glint for the third facet group.
                                    color=[(.005,.052,.14),(.095,.50,.76)][i]
                                    for socket in ('Base Color','Emission Color'):
                                        node.inputs[socket].default_value=(*color,1)
                                    node.inputs['Specular IOR Level'].default_value=[.15,.32][i]
                                    node.inputs['Roughness'].default_value=[.47,.32][i]
                                    node.inputs['Emission Strength'].default_value=([.06,.31] if role=='base' else [0,.4])[i]
                                    node.inputs['Alpha'].default_value=1 if role=='base' else [0,.065][i]
                            obj.data.materials[i]=mat
                    else:
                        if key=='hexafluoride':
                            # Native, age-tapered trajectory history supplies
                            # internal curl structure, not a silhouette outline.
                            assert 'Color' in obj.data.attributes,'Native chemical history color missing'
                            mat=chemical_history_material()
                            obj.lightgroup='World'
                        elif key=='neutron':
                            assert 'Color' in obj.data.attributes,'Native neutron color missing'
                            mat=neutron_trail_material(role,bundle['kind']=='impact')
                        else:mat=shared.material(key+'_'+role,(.05,.20,1) if role=='base' else (.72,.91,1),
                                emission=.7 if role=='base' else 2)
                        if role=='glow' and 'radius' in obj.data.attributes:
                            for value in obj.data.attributes['radius'].data:value.value*=.36
                    if component!='meshes':obj.data.materials.append(mat)
                    if native_indices is not None:
                        assert [p.material_index for p in obj.data.polygons]==native_indices,'Native face material assignment changed'
                        preserved_mesh_faces+=len(native_indices)
                    obj['bullet_role']=role
                    shared.pose_visibility(obj,frame);created.append(obj)
        for obj in imported:bpy.data.objects.remove(obj,do_unlink=True)
    for i,index in enumerate(selected):
        for role,offset in [('base',1),('glow',0)]:
            source_frames=bundle['frames']+([bundle['seam_evidence_frame']] if bundle.get('seam_evidence_frame') else [])
            mapping.append({'frame':(i+1)*2-offset,'index':i,'source_frame':source_frames[index],
                'kind':bundle.get('kind','flight'),'role':role,'evidence_only':index>=len(bundle['frames'])})
    shared.PREPARATION.update(family=key,native_motion=True,reconstructed_motion=False,
        native_color_consumed=key in {'neutron','hexafluoride'} and 'trails' in bundle['components'],
        source_fps=60,animation_speed=1,sources=sources,mapping=mapping,
        source_manifest_sha256=sha(root/'components.json'),generator_sha256=sha(Path(__file__)),
        mesh_material_indices_preserved=True,verified_mesh_face_assignments=preserved_mesh_faces,
        volume_lightgroups=volume_groups,
        selected_native_poses=selected,quality=args.quality)
    out=Path(args.output_dir);out.mkdir(parents=True,exist_ok=True)
    (out/'presentation.json').write_text(json.dumps(shared.PREPARATION,indent=2)+'\n')
    return created


shared.preset.import_model=import_effect
if __name__=='__main__':shared.preset.main()
