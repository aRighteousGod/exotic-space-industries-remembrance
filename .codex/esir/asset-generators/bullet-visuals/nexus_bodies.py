"""Approved rigid body templates, instantiated by native NeXus particles.

The eight native poses preserve the existing atlas timing. These bodies do not
need invented motion or flickering highlights to establish their silhouettes.
"""
import bpy


BODY_KEYS=('neutron','arc','corrosive','compound')
SPECS={
    'arc':{'length':.40,'width':.15,'shape':'compact-conductor',
        'outline':[(-.075,-.20),(.075,-.20),(.075,.155),(.045,.20),(-.075,.17)],
        'dark':(.025,.060,.24),'face':(.16,.42,1.),'glow':(.48,.75,1.)},
    'corrosive':{'length':.36,'width':.175,'shape':'sheared-viscous-plug',
        'outline':[(-.067,-.18),(.045,-.18),(.080,-.15),(.0875,-.04),
                   (.078,.14),(.052,.18),(-.05,.15),(-.085,.10),(-.0875,-.08)],
        'dark':(.10,.16,.012),'face':(.40,.58,.025),'glow':(.62,.85,.10)},
    'compound':{'length':.48,'width':.16,'shape':'shouldered-penetrator',
        'outline':[(-.08,-.24),(.08,-.24),(.08,.02),(.052,.02),
                   (.052,.17),(0,.24),(-.052,.17),(-.052,.02),(-.08,.02)],
        'dark':(.008,.095,.14),'face':(.10,.55,.66),'glow':(.34,.92,1.)},
}


def recipe(key,period,emitter,generator):
    assert key in SPECS and period==8
    objects=[]
    for role in ['base','glow']:
        source=emitter('Body_'+role,(0,0,0),rate=0,life=period*6,radius=.10)
        source['settings'].update(ID_NX_EMITTER_EMITTYPE='SHOT',ID_NX_EMITTER_SHOT_START=2,
            ID_NX_EMITTER_SHOT_DURATION=1,ID_NX_EMITTER_SHOT_COUNT=1)
        template=key+'_'+role+'_Template'
        objects += [source,{'name':template,'type':'CUBE','body_template':True,'body_role':role}]
        output=generator('Body_'+role+'_Geometry',source['name'],template)
        output['settings']['generator_layers'][0]['rotation_source']='CUSTOM'
        if key=='corrosive' and role=='base':
            output['settings']['generator_layers'][0]['shading_mode']='DEFAULT'
        output['render_role']=role;objects.append(output)
    return objects,'particle.velocity *= 0.0;\n'


def clip(polygon,seam,left):
    result=[]
    for a,b in zip(polygon[-1:]+polygon[:-1],polygon):
        inside_a=a[0]<=seam if left else a[0]>=seam
        inside_b=b[0]<=seam if left else b[0]>=seam
        if inside_a!=inside_b:
            t=(seam-a[0])/(b[0]-a[0]);result.append((seam,a[1]+t*(b[1]-a[1])))
        if inside_b:result.append(b)
    return result


def material(name,color,alpha=1.,metallic=0.):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    node.inputs['Base Color'].default_value=(*color,1)
    node.inputs['Emission Color'].default_value=(*color,1)
    node.inputs['Emission Strength'].default_value=.25
    node.inputs['Alpha'].default_value=alpha
    node.inputs['Metallic'].default_value=metallic
    node.inputs['Roughness'].default_value=.34
    return mat


def configure(entry,key):
    spec=SPECS[key];obj=bpy.data.objects[entry['name']];mesh=obj.data
    mesh.clear_geometry();mesh.materials.clear()
    width,length=spec['width'],spec['length'];role=entry['body_role']
    seam=-width*.23
    def height(x,y):
        span=width*.27 if x<=seam else width*.73
        return .008+width*.18*max(0.,1.-abs(x-seam)/span)
    vertices=[];faces=[];indices=[]
    def face(points,index):
        start=len(vertices);vertices.extend(points)
        faces.append(tuple(range(start,start+len(points))));indices.append(index)
    if role=='glow':
        # One broad interior reflection/energized face, with no surrounding rim.
        x0,x1=width*.01,width*(.23 if key!='corrosive' else .18)
        y0,y1=-length*.31,length*(.26 if key!='compound' else .02)
        patch=[(x0,y0),(x1,y0),(x1,y1),(x0,y1+length*.04)]
        face([(x,y,(.039 if key=='corrosive' else height(x,y))+.0015) for x,y in patch],0)
        mesh.materials.append(material(entry['name']+'_light',spec['glow'],
            alpha=.38 if key=='corrosive' else .65))
    elif key=='corrosive':
        # Smooth filled curvature and a soft value roll distinguish this plug
        # from the adjacent green crystal/metal ammunition.
        outline=spec['outline'];count=len(outline)
        vertices.extend([(x,y,0.) for x,y in outline])
        vertices.extend([(x*.65,y*.88,.032) for x,y in outline])
        vertices.extend([(0,0,.044),(0,0,-.018)])
        for i in range(count):
            j=(i+1)%count
            faces.extend([(i,j,count+j,count+i),(count+i,count+j,2*count),(j,i,2*count+1)])
            indices.extend([0,0,0])
        mat=material(entry['name']+'_wet',spec['face'])
        nodes,links=mat.node_tree.nodes,mat.node_tree.links
        shader=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
        coords=nodes.new('ShaderNodeTexCoord');axes=nodes.new('ShaderNodeSeparateXYZ')
        ramp=nodes.new('ShaderNodeValToRGB');ramp.color_ramp.interpolation='EASE'
        ramp.color_ramp.elements[0].position=.08;ramp.color_ramp.elements[0].color=(*spec['dark'],1)
        ramp.color_ramp.elements[1].position=.52;ramp.color_ramp.elements[1].color=(*spec['face'],1)
        links.new(coords.outputs['Generated'],axes.inputs[0]);links.new(axes.outputs['X'],ramp.inputs[0])
        links.new(ramp.outputs['Color'],shader.inputs['Base Color'])
        links.new(ramp.outputs['Color'],shader.inputs['Emission Color'])
        mesh.materials.append(mat)
    else:
        outline=spec['outline']
        for index,left in enumerate([True,False]):
            face([(x,y,height(x,y)) for x,y in clip(outline,seam,left)],index)
        # Low side walls imply thickness locally; they do not add a border.
        for a,b in zip(outline[-1:]+outline[:-1],outline):
            face([(a[0],a[1],-.006),(b[0],b[1],-.006),
                  (b[0],b[1],height(*b)),(a[0],a[1],height(*a))],0 if (a[0]+b[0])/2<seam else 1)
        face([(x,y,-.006) for x,y in reversed(outline)],0)
        for name in ['dark','face']:
            mesh.materials.append(material(entry['name']+'_'+name,spec[name],metallic=.10))
    # Native PARTICLE_RADIUS multiplies this static template by .10.
    mesh.from_pydata([(x/.10,y/.10,z/.10) for x,y,z in vertices],[],faces);mesh.update()
    for polygon,index in zip(mesh.polygons,indices):
        polygon.material_index=index;polygon.use_smooth=key=='corrosive' and role=='base'
    obj.hide_render=True
