"""Static facet templates and native generator recipes; never animated by render code."""
import math
import bpy


def generator(name,source,template):
    return {'name':name,'type':'NX_GENERATOR','replace_collections':['generator_layers'],
        'settings':{'display_mode':'GEOMETRY','source_emitters':[{'obj':{'object':source}}],
            'generator_layers':[{'obj':{'object':template},'spawn_chance':100.,
                'scale_source':'PARTICLE_RADIUS','rotation_source':'PARTICLE','rotation_variation':0.,
                'shading_mode':'FLAT'}]}}


def spin(name,amount):
    return {'name':name,'type':'NX_SPIN','replace_collections':['spin_layers'],
        'settings':{'spin_layers':[{'item_type':'SPIN','spin_time_mode':'PER_SECOND',
            'spin_relative_mode':'WORLD','spin_amount':amount,'spin_variation':(0,0,0),
            'spin_clamp':(1000,1000,1000),
            'blend_mode':'NORMAL','blend_strength':100.}]}}


def age_spin(name,duration,end):
    # Preserve the installed default Range row: its UID owns the Ease resource.
    return {'name':name,'type':'NX_SPIN','native_range_settings':{
        'item_type':'RANGE','range_time_mode':'PARTICLE','range_relative_mode':'WORLD',
        'range_start':(0,0,0),'range_end':end,'range_start_var':(0,0,0),
        'range_end_var':(0,0,0),'range_time_start':0,'range_time_end':duration,
        'range_time_var':0,'range_spline_clamp':'CLAMP',
        'blend_mode':'NORMAL','blend_strength':100.}}


def configure_templates(objects,key):
    palettes={'cryo':[(.02,.19,.34),(.23,.72,.92),(.82,.97,1)],
        'morphium':[(.15,.015,.26),(.55,.07,.81),(.92,.51,1)],
        'oxyfluoride':[(.55,.08,.006),(1,.36,.025),(1,.89,.40)],
        'hexafluoride':[(.015,.14,.08),(.05,.49,.25),(.43,.95,.64)]}
    for entry in objects:
        if entry['type']!='CUBE':continue
        if entry.get('body_template'):
            import nexus_bodies
            nexus_bodies.configure(entry,key)
            continue
        obj=bpy.data.objects[entry['name']];data=obj.data;data.clear_geometry()
        if key=='neutron':
            # Static smooth lens template. Native particle radius supplies its
            # pulse; the renderer never animates this mesh or its transform.
            vertices=[(0,0,.35),(0,0,-.35)];faces=[];segments=24;rings=11
            for row in range(1,rings+1):
                theta=math.pi*row/(rings+1)
                for col in range(segments):
                    phi=math.tau*col/segments
                    vertices.append((.8*math.sin(theta)*math.cos(phi),
                        math.sin(theta)*math.sin(phi),.35*math.cos(theta)))
            for col in range(segments):
                nxt=(col+1)%segments
                faces.extend([(0,2+col,2+nxt),
                    (1,2+(rings-1)*segments+nxt,2+(rings-1)*segments+col)])
            for row in range(rings-1):
                for col in range(segments):
                    a=2+row*segments+col;b=2+row*segments+(col+1)%segments
                    faces.append((a,a+segments,b+segments,b))
            data.from_pydata(vertices,[],faces);data.update();data.materials.clear()
            for polygon in data.polygons:polygon.use_smooth=True
            obj.hide_render=True
            continue
        # Each native birth group has an actual solid template; shape classes
        # cannot change during a particle's life or depend on increasing IDs.
        length=1.7 if key=='cryo' else 1.25
        vertices=[(-.65,-.6,0),(.65,-.38,0),(.43,.72,0),(-.35,.83,0),
                  (.06,.05,.42),(-.07,-.03,-.32),(0,length,0)]
        shape=entry.get('template_kind')
        if shape=='splinter':
            vertices=[(-.22,-1.1,0),(.25,-.83,0),(.13,.55,0),(-.18,.82,0),
                      (.04,.03,.22),(-.03,-.08,-.13),(0,2.0,0)]
        elif shape=='plate':
            vertices=[(-.82,-.5,0),(.64,-.62,0),(.87,.26,0),(-.54,.71,0),
                      (.08,-.03,.13),(-.12,.05,-.09),(.3,.88,0)]
        elif shape=='chip':
            vertices=[(-.48,-.62,0),(.66,-.27,0),(.41,.42,0),(-.67,.49,0),
                      (.17,-.13,.48),(-.23,.08,-.23),(-.05,.73,0)]
        elif shape=='flake':
            vertices=[(-.7,-.34,0),(.54,-.51,0),(.32,.52,0),(-.5,.64,0),
                      (.03,.01,.08),(-.04,.03,-.06),(.1,1.1,0)]
        faces=[(0,1,4),(1,2,4),(2,6,4),(6,3,4),(3,0,4),
               (1,0,5),(2,1,5),(6,2,5),(3,6,5),(0,3,5)]
        data.from_pydata(vertices,[],faces);data.update();data.materials.clear()
        for i,color in enumerate(palettes[key]):
            mat=bpy.data.materials.new(entry['name']+f'_face{i}');mat.use_nodes=True
            node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            node.inputs['Base Color'].default_value=(*color,1)
            node.inputs['Metallic'].default_value=.25;node.inputs['Roughness'].default_value=.28
            node.inputs['Emission Color'].default_value=(*color,1)
            node.inputs['Emission Strength'].default_value=.25 if i<2 else 1.2
            data.materials.append(mat)
        facets=(1,1,2,1,0,1,1,2,1,0)
        for polygon in data.polygons:
            polygon.material_index=facets[polygon.index] if key in {'cryo','hexafluoride'} else polygon.index%3
        obj.hide_render=True


def neutron_core_recipe(period,emitter):
    assert period==8
    objects=[]
    for role,radius in [('base',.085),('glow',.045)]:
        source=emitter('Core_'+role,(0,0,0),rate=0,life=period*6,radius=radius)
        source['settings'].update(ID_NX_EMITTER_EMITTYPE='SHOT',ID_NX_EMITTER_SHOT_START=2,
            ID_NX_EMITTER_SHOT_DURATION=1,ID_NX_EMITTER_SHOT_COUNT=1)
        objects.append(source)
    sources=[o['name'] for o in objects]
    objects.append({'name':'neutron_CoreLens','type':'CUBE'})
    for source,role in zip(sources,['base','glow']):
        instance=generator('Core_'+role+'_Geometry',source,'neutron_CoreLens')
        instance['settings']['generator_layers'][0]['rotation_source']='CUSTOM'
        instance['render_role']=role;objects.append(instance)
    return objects,'''float phase=6.28318530718*mod(doc.time*60.0-1.0,8.0)/8.0;
float radius=particle.radius<0.06 ? 0.045 : 0.085;
particle.radius=radius*(0.88+0.12*(0.5+0.5*sin(phase)));
particle.velocity*=max(0.0,1.0-doc.delta*60.0);
particle.color=vec3(0.06,0.35,1.0);
'''


def kinetic_recipe(key,period,emitter,trail):
    objects=[]
    if key=='neutron':
        for i,x in enumerate([-.025,0,.025]):
            # Original buffers begin after one integration step. Launch the
            # axial source one step forward so its first trail point is at the
            # core origin, including independent startup scale extremes.
            source=emitter(f'Ion_{i}',(x,.080 if i==1 else .035,0),rate=60,
                life=5,speed=4.8 if i==1 else 4.2,
                radius=.019 if i==1 else .010,pulse=6)
            if i==2:source['settings']['ID_NX_EMITTER_PULSE_START']=5
            objects.append(source)
        sources=[o['name'] for o in objects]
        for name,role,center,flank in [('Ion_Trails','base',.016,.008),('Ion_Core','glow',.006,.003)]:
            output=trail(name,sources,2,flank)
            center_source=output['settings']['trail_emitters'][1]
            center_source.update(trail_thickness_value=center,trail_length=4)
            for source in output['settings']['trail_emitters']:
                source.update(trail_vertex_color_mode='PER_VERTEX',trail_no_thickness_color_data=False)
            objects.append(dict(output,render_role=role))
        return objects,'''float phase=6.28318530718*mod(doc.time*60.0-1.0,8.0)/8.0;
float side=particle.position.x<0.0 ? -1.0 : 1.0;
bool center=particle.radius>0.015;
vec3 target=center ? vec3(0.025*sin(phase),-4.8,0.0) : vec3(side*0.70,-4.2,0.0);
particle.velocity+=(target-particle.velocity)*min(1.0,doc.delta*60.0);
float pulse=0.30+0.70*pow(0.5+0.5*sin(phase),2.0);
particle.color=vec3(0.06,0.32,1.0)*pulse;
'''
    if key=='morphium':
        for i in range(4):
            a=i*math.tau/4
            entry=emitter(f'Orbit_{i}',(.17*math.cos(a),.29*math.sin(a),.025),rate=0,
                life=period*6,radius=.055)
            entry['settings'].update(ID_NX_EMITTER_EMITTYPE='SHOT',ID_NX_EMITTER_SHOT_START=2,
                ID_NX_EMITTER_SHOT_DURATION=1,ID_NX_EMITTER_SHOT_COUNT=1,
                emitter_particle_rotation_mode='UP_VECTOR')
            objects.append(entry)
        for side in (-1,1):
            entry=emitter(f'Orbit_Chip_{side}',(side*.07,-.24,.025),rate=60,
                life=12,speed=1.8,radius=.022,pulse=12)
            entry['settings']['emitter_particle_rotation_mode']='UP_VECTOR';objects.append(entry)
        code=f'''float phase=6.28318530718*mod(doc.time*60.0-1.0,{float(period)})/{float(period)};
float nextPhase=phase+6.28318530718*60.0/{float(period)}*doc.delta;
vec2 axes=vec2(0.17*(1.0+0.25*sin(2.0*phase)),0.29*(1.0-0.25*sin(2.0*phase)));
vec2 nextAxes=vec2(0.17*(1.0+0.25*sin(2.0*nextPhase)),0.29*(1.0-0.25*sin(2.0*nextPhase)));
vec2 q=particle.position.xy/axes;
float distance=max(length(q),0.001);
float omega=6.28318530718*60.0/{float(period)};
float angle=omega*doc.delta*(1.0+0.35*cos(2.0*phase));
vec2 turn=vec2(q.x*cos(angle)-q.y*sin(angle),q.x*sin(angle)+q.y*cos(angle));
vec2 tangent=(turn*nextAxes-particle.position.xy)/max(doc.delta,0.0001);
vec2 radial=q*axes*(1.0-distance)*8.0;
vec3 target=particle.radius<0.04 ? vec3(particle.position.x<0.0 ? -0.18 : 0.18,-1.8,0.0) : vec3(tangent+radial,0.0);
particle.velocity+=(target-particle.velocity)*min(1.0,doc.delta*60.0);
particle.color=vec3(0.65,0.12,0.95);
'''
    else:
        assert key=='cryo'
        for shape,radius,pulse,offset in [('splinter',.050,12,0),('plate',.038,12,3),('chip',.025,6,6)]:
            for side in (-1,1):
                entry=emitter(f'Ice_{shape}_{side}',(side*.055,-.22,.025),rate=60,life=16,speed=2.9,
                    radius=radius,pulse=pulse)
                entry['template_kind']=shape
                entry['settings']['ID_NX_EMITTER_PULSE_START']=(2 if side<0 else 3)+offset
                entry['settings']['ID_NX_EMITTER_SUBFRAME_EMIT']=False
                entry['settings']['emitter_particle_rotation_mode']='UP_VECTOR';objects.append(entry)
        code=f'''float phase=6.28318530718*mod(doc.time*60.0-1.0,{float(period)})/{float(period)};
float side=particle.position.x<0.0 ? -1.0 : 1.0;
float birthTick=floor((doc.time-particle.time)*60.0+0.5)-1.0;
float lane=mod(floor((birthTick-(side>0.0 ? 1.0 : 0.0))/3.0)+(side>0.0 ? 3.0 : 0.0),8.0);
float branch=mod(float(particle.id),2.0)*2.0-1.0;
float drift=0.16+0.32*(0.5+0.5*sin(lane*2.399))+branch*0.06;
float speed=2.1+0.8*(0.5+0.5*cos(lane*2.1));
particle.velocity+=(vec3(side*(drift+0.03*sin(phase)),-speed,0.0)-particle.velocity)*min(1.0,doc.delta*15.0);
particle.color=vec3(0.60,0.90,1.0);
'''
    sources=list(objects)
    shapes=['splinter','plate','chip'] if key=='cryo' else ['shard']
    objects += [{'name':key+'_'+shape,'type':'CUBE','template_kind':shape} for shape in shapes]
    objects += [generator(key+'_Generator_'+str(i),source['name'],key+'_'+source.get('template_kind','shard'))
        for i,source in enumerate(sources)]
    # Native Range was qualified with original birth/age/rotation witnesses.
    # Rotation evolves inside NeXus; the renderer receives immutable poses.
    objects.append(age_spin(key+'_Spin',16,(2.1,.85,1.4)) if key=='cryo'
        else spin(key+'_Spin',(0,0,math.tau*60/period)))
    return objects,code
