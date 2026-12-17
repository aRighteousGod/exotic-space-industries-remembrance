"""One-shot NeXus strike recipes. All time-dependent motion belongs to the solver."""
import math

import bpy
from mathutils import Matrix
import nexus_shapes
from nexus_bodies import material


STANDARD = dict(neutron=36, corrosive=48, hexafluoride=48, oxyfluoride=36,
                compound=36, cryo=36, morphium=36, piercing=24)
CHEMICAL = {'corrosive', 'hexafluoride', 'oxyfluoride'}
PALETTE = {
    'neutron': ((.018,.10,.60),(.055,.36,.95),(.78,.96,1)),
    'corrosive': ((.038,.072,.004),(.19,.32,.015),(.62,.76,.085)),
    'hexafluoride': ((.016,.16,.085),(.10,.57,.34),(.54,.96,.71)),
    'oxyfluoride': ((.36,.043,.004),(.94,.26,.008),(1,.80,.22)),
    'compound': ((.01,.14,.20),(.06,.53,.65),(.52,.99,1)),
    'cryo': ((.022,.22,.36),(.15,.67,.90),(.75,.95,1)),
    'morphium': ((.16,.012,.27),(.56,.077,.80),(.95,.49,1)),
}


def configure_templates(objects, key):
    """Rigid source geometry. Smooth lobes share a contact footprint."""
    for spec in objects:
        if spec['type'] != 'CUBE':
            continue
        mesh = bpy.data.objects[spec['name']].data
        shape = spec['impact_shape']
        if key in {'cryo','morphium'}:
            # Fracture exposes the same facets seen on the incoming round.
            nexus_shapes.configure_templates([dict(spec,template_kind=shape)],key)
            mesh.transform(Matrix.Rotation(spec['impact_angle'],4,'Z'))
            mesh.update()
            continue
        mesh.clear_geometry()
        mesh.materials.clear()
        width, length, height = {
            'lens': (1.32,.82,.13), 'wet': (1.35,.74,.32), 'bead': (.85,1,.55),
            'plate': (.94,1.12,.21), 'splinter': (.23,1.47,.24),
            'chip': (.65,.81,.52), 'shoulder': (.50,1.12,.42),
            'facet': (.58,1.10,.48), 'flake': (.69,.98,.17),
        }[shape]
        smooth = shape in {'lens','wet','bead'}
        sides = 20 if smooth else (4 if shape in {'shoulder','facet'} else 5)
        shoulder=[(-.78,-1.),(.68,-.91),(.62,.10),(.24,.14),(.18,.73),(-.28,1.05),(-.57,.87)]
        if shape=='shoulder':
            sides=len(shoulder)
        bands = 6 if smooth else 2
        angle = spec['impact_angle']
        vertices = [(0,0,height)]
        faces = []
        for band in range(1,bands+1):
            latitude = math.pi*band/(bands+1)
            for side in range(sides):
                phi = side*math.tau/sides + (.32 if shape=='shoulder' else 0)
                x = math.cos(phi)*width*math.sin(latitude)
                y = math.sin(phi)*length*math.sin(latitude)
                if shape=='shoulder':
                    x=shoulder[side][0]*width*math.sin(latitude)
                    y=shoulder[side][1]*length*math.sin(latitude)
                if shape in {'wet','flake','splinter','shoulder'}:
                    x += .19*y
                if shape=='wet':
                    lobe=1+.16*math.cos(3*phi+.4)+.085*math.sin(5*phi-.7)
                    x*=lobe
                    y*=lobe
                vertices.append((x*math.cos(angle)-y*math.sin(angle),
                                 x*math.sin(angle)+y*math.cos(angle),height*math.cos(latitude)))
        bottom = len(vertices)
        vertices.append((0,0,-height))
        for side in range(sides):
            successor = (side+1)%sides
            faces.append((0,1+side,1+successor))
            for band in range(bands-1):
                first = 1+band*sides
                faces.append((first+side,first+side+sides,first+successor+sides,first+successor))
            last = 1+(bands-1)*sides
            faces.append((bottom,last+successor,last+side))
        mesh.from_pydata(vertices,[],faces)
        mesh.update()
        for index,color in enumerate(PALETTE[key]):
            finish=spec.get('impact_finish',shape)
            mesh.materials.append(material(f'{key}_{finish}_{index}',color))
        for poly in mesh.polygons:
            poly.use_smooth = smooth
            # A narrow light-facing patch leaves a continuous coloured midtone.
            highlight = poly.normal.z>.45 and poly.normal.x+poly.normal.y>.48
            poly.material_index = 2 if highlight else int(poly.normal.z>-.22)
        bpy.data.objects[spec['name']].hide_render = True


def recipe(key, tier, variant, root, mode):
    from nexus_simulate import emitter, trail, vapor_recipe
    assert key in PALETTE and tier in {'lean','standard'} and variant in {'a','b'}
    lean = tier=='lean'
    count = 12 if lean else STANDARD[key]
    phase = .35 if variant=='a' else 2.08
    mirror = 1 if variant=='a' else -1
    objects, rules = [], []

    def stream(label, start, life, radius, position, motion, scale='1.0', color=None, intensity='1.0'):
        source = emitter(label,position,rate=0,life=life,radius=radius)
        source['script_role'] = label.upper()
        source['settings'].update(ID_NX_EMITTER_EMITTYPE='SHOT',ID_NX_EMITTER_SHOT_START=start+2,
            ID_NX_EMITTER_SHOT_DURATION=1,ID_NX_EMITTER_SHOT_COUNT=1)
        objects.append(source)
        color = color or PALETTE[key][1]
        rules.append(f"""if(particle.emitter==__{label.upper()}__){{
float age=particle.time*60.0;
float u=clamp(age/{float(life)},0.0,1.0);
particle.velocity={motion};
particle.radius={float(radius)}*({scale});
particle.color=vec3({color[0]:.7f},{color[1]:.7f},{color[2]:.7f})*({intensity});
}}""")
        return source

    def piece(label,shape,start,life,size,angle,speed,origin=(0,0,.02),shear=0.,
              scale='1.0-smoothstep(0.28,1.0,u)'):
        vx,vy = speed*math.cos(angle),speed*math.sin(angle)
        motion=f'vec3({vx:.7f},{vy:.7f},0.0)*(1.0-u)*(1.0-u)'
        if shear:
            motion=(f'vec3({vx:.7f},{vy:.7f},0.0)*(0.35+1.35*u)'
                    f'+vec3({-vy:.7f},{vx:.7f},0.0)*{shear:.6f}*sin(6.2831853*u)')
        source=stream(label,start,life,size,origin,motion,scale)
        template=label+'_shape'
        objects.append({'name':template,'type':'CUBE','impact_shape':shape,'impact_angle':angle-.95})
        gen=nexus_shapes.generator(label+'_mesh',label,template)
        gen['settings']['generator_layers'][0]['rotation_source']='CUSTOM'
        if shape in {'wet','bead','lens'}:
            gen['settings']['generator_layers'][0]['shading_mode']='DEFAULT'
        elif shape!='shoulder':
            gen['settings']['generator_layers'][0]['rotation_source']='PARTICLE'
            source['settings']['emitter_particle_rotation_mode']='UP_VECTOR'
        objects.append(gen)

    if key in CHEMICAL and mode=='primary':
        prototype,_=vapor_recipe(key,48,root,kind='residue')
        volume=next(item for item in prototype if item['type']=='NX_EXPLOSIAFX')
        volume['location']=(0,0,0)
        settings=volume['settings']
        row=settings['explosiafx_source_objects'][0]
        settings['explosiafx_source_objects']=[]
        decay={'corrosive':10.8,'hexafluoride':9.8,'oxyfluoride':18.5}[key]
        settings.update(ID_NX_EXPLOSIAFX_DISSIPATION_SMOKE=100. if lean else decay,
            ID_NX_EXPLOSIAFX_DISSIPATION_TEMP=75.,ID_NX_EXPLOSIAFX_DISSIPATION_FUEL=80.,
            explosiafx_domain_size=(1.5,1.5,.65))
        total=(3 if key=='hexafluoride' else 2) if lean else 4
        for i in range(total):
            birth=(i if lean else [0,2,4,7][i]) + (2 if key=='corrosive' else 0)
            life=(3 if lean else 7+i%2)
            # The wider central deposit leaves a connected footprint for the
            # smaller moving sources. Their paths and channel feeds distinguish
            # an olive roll, a folded mint veil and a burning centre.
            angles={'corrosive':[0,-.68,.47,2.47],'hexafluoride':[0,.0,.18,2.8],
                    'oxyfluoride':[.28,-.52,.79,2.45]}[key]
            heading=phase+mirror*angles[i]
            turn={'hexafluoride':3.7,'oxyfluoride':1.38,'corrosive':1.64}[key]*mirror
            speed={'hexafluoride':[.42,3.55,2.07,1.18],'oxyfluoride':[.32,1.75,1.38,1.62],
                   'corrosive':[.22,1.38,1.08,.84]}[key][i]
            if i==0 and not lean:
                life={'corrosive':12,'hexafluoride':10,'oxyfluoride':13}[key]
            theta=f'({heading:.6f}+{turn:.6f}*u)'
            motion=f'vec3(cos({theta}),sin({theta}),0.08)*{speed:.6f}*(1.0-0.48*u)'
            radius={'corrosive':[.113,.087,.073,.065],'hexafluoride':[.104,.056,.073,.047],
                    'oxyfluoride':[.066,.048,.060,.042]}[key][i]
            position=(0,0,.026)
            color=None
            intensity='1.0'
            feed_ticks=1
            if key=='corrosive':
                # Offset the shared, overlapping bank onto the wet shoulder.
                # Its quicker outer section crosses a slowly moving heel.
                dx,dy=[(-.036,.026),(.013,.044),(.060,.038),(.036,.010)][i]
                position=(dx*math.cos(phase)-dy*math.sin(phase),
                          dx*math.sin(phase)+dy*math.cos(phase),.021)
                heading=phase+mirror*[1.45,1.10,1.32,1.78][i]
                theta=f'({heading:.6f}+{mirror*[.27,1.72,2.27,.87][i]:.6f}*u)'
                motion=f'vec3(cos({theta}),sin({theta}),0.035)*{[.29,1.54,1.91,1.12][i]:.6f}*(1.0-0.44*u)'
                radius=[.091,.095,.077,.071][i]
            if key=='hexafluoride':
                # Two overlapping, inward-moving deposits compress a shallow
                # bank. A later turning source folds one shoulder across it.
                birth=([0,0,2] if lean else [0,0,3,8])[i]
                life=([4,4,5] if lean else [7,8,12,7])[i]
                dx,dy=[(-.052,-.010),(.042,.024),(-.043,-.021),(.045,.035)][i]
                position=(dx*math.cos(phase)-dy*math.sin(phase),
                          dx*math.sin(phase)+dy*math.cos(phase),.026)
                heading=phase+mirror*[.12,3.40,-.16,2.70][i]
                sweep=mirror*[.64,-.85,3.45,-1.12][i]
                theta=f'({heading:.6f}+{sweep:.6f}*u)'
                speed=[.79,.71,2.56,.92][i]
                motion=f'vec3(cos({theta}),sin({theta}),0.045)*{speed:.6f}*(1.0-0.35*u)'
                radius=[.073,.064,.054,.060][i]
                if i==2:
                    color=(.08,.52,.40)
                    intensity='smoothstep(0.06,0.33,u)*(1.0-smoothstep(0.60,0.94,u))'
            if key=='oxyfluoride':
                # Short trains of moving sources knit the envelope together,
                # as in the accepted flight flame. Only the inner source
                # carries enough heat for a white interior.
                birth=([0,0] if lean else [0,0,2,5])[i]
                life=([4,4] if lean else [8,8,8,7])[i]
                feed_ticks=([2,2] if lean else [5,6,4,3])[i]
                dx,dy=[(-.019,-.007),(.002,.008),(.019,.004),(-.014,.011)][i]
                position=(dx*math.cos(phase)-dy*math.sin(phase),
                          dx*math.sin(phase)+dy*math.cos(phase),.023)
                heading=phase+mirror*[.62,.79,-.14,1.94][i]
                turn=mirror*[.78,1.08,1.67,-1.19][i]
                theta=(f'({heading:.6f}+{turn:.6f}*u+'
                       f'0.46*sin(floor((doc.time-particle.time)*60.0+0.5)*1.81+{float(i)}))')
                speed=[1.10,.78,2.36,1.52][i]
                motion=f'vec3(cos({theta}),sin({theta}),0.14)*{speed:.6f}*(1.0-0.33*u)'
                radius=[.047,.033,.041,.036][i]
            src=stream(f'gas{i}',birth,life,radius,position,motion,
                       '1.0-0.62*smoothstep(0.25,1.0,u)',color,intensity)
            src['settings']['ID_NX_EMITTER_SHOT_DURATION']=feed_ticks
            channel=dict(row,obj={'object':src['name']})
            if key=='corrosive':
                channel['explosiafx_sourcexp_smoke']=[.84,1.45,1.12,.82][i]
            elif key=='hexafluoride':
                channel['explosiafx_sourcexp_smoke']=[.36,.48,.80,.32][i]
                channel['explosiafx_sourcexp_velocity_objpercent']=[50.,54.,100.,65.][i]
            elif key=='oxyfluoride':
                channel['explosiafx_sourcexp_smoke']=[.74,.34,.54,.49][i]
                channel['explosiafx_sourcexp_temperature']=[1560.,2330.,1730.,1460.][i]
                channel['explosiafx_sourcexp_fuel']=[.33,.47,.30,.22][i]
            for field in ('smoke','fuel','temperature'):
                prefix=f'explosiafx_sourcexp_{field}_framelimit_'
                channel.update({prefix+'enabled':True,prefix+'min':birth+2,
                                prefix+'max':min(birth+life+feed_ticks,7 if lean else count-16)})
            settings['explosiafx_source_objects'].append(channel)
        objects.append(volume)
        if key=='hexafluoride':
            history=trail('fold_accent',['gas2'],4 if lean else 7,.012)
            history['settings']['trail_emitters'][0].update(trail_vertex_color_mode='PER_VERTEX',
                                                           trail_no_thickness_color_data=False)
            objects.append(dict(history,render_role='base'))
    elif key=='neutron':
        # As with the accepted incoming core, separate areas give the contact
        # a pale interior and a blue shoulder at gameplay size.
        for role,size in [('base',.119),('glow',.084)]:
            if lean or role=='glow':
                profile='1.0-smoothstep(1.0,4.0,age)'
            else:
                # A faint residue stays at contact. Its last, smaller flicker
                # shares the root with the initial snap and never travels.
                profile=('(0.18+0.82*(1.0-smoothstep(1.0,5.0,age)))'
                         '*(1.0-smoothstep(32.0,35.0,age))')
            piece('core_'+role,'lens',0,4 if lean or role=='glow' else 35,size,phase,0,scale=profile)
            objects[-1]['render_role']=role
        if not lean:
            piece('residual_light','lens',28,6,.014,phase,0,scale='sin(3.14159265*u)')
            objects[-2]['impact_finish']='residual'
            objects[-1]['render_role']='glow'
        tracks=[]
        for i in range(3 if lean else 6):
            start=([0,1,4] if lean else [0,1,3,9,16,23])[i]
            angle=phase+mirror*[0,2.72,4.18,.23,2.60,.12][i]
            speed=[4.8,3.6,3.2,3.1,2.85,2.65][i]
            span=([8,6,7] if lean else [12,10,8,9,10,8])[i]
            intensity=[1.,.82,.62,.53,.42,.32][i]
            stream(f'ion{i}',start,span,[.031,.026,.021,.019,.016,.013][i],(0,0,.016),
                f'vec3({speed*math.cos(angle):.7f},{speed*math.sin(angle):.7f},0.0)*(1.0-0.36*u)',
                '0.04+0.96*sin(3.14159265*u)',(.035,.24,1.0),
                f'{intensity:.5f}*(0.16+0.84*sin(3.14159265*u))')
            tracks.append(f'ion{i}')
        for role in ('base','glow'):
            history=trail('impact_'+role,tracks,5 if lean else 7,.02)
            for row in history['settings']['trail_emitters']:
                row.update(trail_vertex_color_mode='PER_VERTEX',trail_no_thickness_color_data=False,
                           trail_thickness_mode='RADIUS_VARIABLE')
            objects.append(dict(history,render_role=role))
    elif key=='corrosive':
        footprint=('(0.76+0.24*smoothstep(0.0,2.0,age))*(1.0-smoothstep(5.0,10.0,age))' if lean else
            '(0.76+0.24*smoothstep(0.0,4.0,age))*(1.0-0.86*smoothstep(9.0,20.0,age))'
            '*(1.0-smoothstep(28.0,44.0,age))')
        piece('contact','wet',0,10 if lean else 47,.126,phase,0,scale=footprint)
        for i in ([0,2] if lean else range(4)):
            angle=phase+mirror*[.3,2.57,4.54,1.1][i]
            piece(f'wet{i}','wet' if i<2 else 'bead',1+i,7 if lean else 18-i,
                  [.074,.062,.032,.026][i],angle,[1.48,1.28,3.4,2.7][i])
    elif key in CHEMICAL:
        icy=key=='hexafluoride'
        if not icy:
            piece('ember','flake',0,5 if lean else 10,.068,phase,0)
        for i in range(2 if lean else 5):
            start=([0,2,5,12,16] if icy else [1,3,8,13,18])[i]
            life=(5 if lean else 13-i%3) if icy else (6 if lean else [12,14,14,17,16][i])
            piece(f'debris{i}','flake' if icy else 'chip',start,life,
                  (.053 if icy else .038)*(1-.11*i),phase+mirror*(i*2.22+.11*i*i),3.1-.3*i)
    elif key=='morphium':
        for i in range(2 if lean else 5):
            angle=phase+[0,math.pi,.93,3.72,1.86][i]
            life=10 if lean else [25,27,20,23,17][i]
            distance=(.16 if lean else .24)*(1-.10*i)
            origin=(distance*math.cos(angle),distance*math.sin(angle),.02)
            piece(f'fold{i}','facet',0 if lean else [0,0,3,3,17][i],life,
                  .068-.008*i,angle+math.pi+.09*mirror,distance*53/life,origin,
                  [.77,.77,-.95,-.95,.28][i]*mirror)
    else:
        ice=key=='cryo'
        shapes=['plate','splinter','chip','splinter','plate','chip'] if ice else [
            'shoulder','shoulder','chip','splinter','chip']
        for i,shape in enumerate(shapes[:3] if lean else shapes):
            angle=phase+mirror*[.12,2.30,3.44,.68,4.22,1.73][i]
            piece(f'break{i}',shape,0 if lean else [0,1,4,6,7,10][i],
                  11-i if lean else [33,26,18,17,23,24][i],
                  [.095,.077,.049,.042,.046,.034][i],angle,[2.8,2.5,3.4,4.2,2.4,3.3][i])
    if any(o['type']=='NX_GENERATOR' and o['settings']['generator_layers'][0]['rotation_source']=='PARTICLE' for o in objects):
        turn=(.16,.23,.52*mirror) if key=='morphium' else (1.06,.54,1.65*mirror)
        objects.append(nexus_shapes.age_spin('fragment_tumble',8 if lean else 19,turn))
    return objects,'\n'.join(rules),count
