"""Authored vivid presentation geometry; no solver or gameplay state.

The seven recipes share a centered travel axis, deterministic phase and retained
native IDs. Paired emission keeps coverage balanced without identical silhouettes.
Base and glow are the existing atlas roles, not additional engine draw layers.
"""
import math
import random

TAU = math.tau
FAMILIES = ('arc', 'oxyfluoride', 'hexafluoride', 'corrosive', 'neutron', 'morphium', 'cryo')
REVISION = 'vivid-r1'


def ribbon(api, name, points, width, color, alpha=1, core=None):
    """Continuous joined electrical/fluid ribbon, never a stack of little bars."""
    if alpha <= .002:
        return []
    vertices = []
    for i, (x, y) in enumerate(points):
        a, b = points[max(0, i-1)], points[min(len(points)-1, i+1)]
        dx, dy = b[0]-a[0], b[1]-a[1]
        length = math.hypot(dx, dy) or 1
        taper = .45 if i in (0, len(points)-1) else 1
        vertices.append((x-dy/length*width*.5*taper, y+dx/length*width*.5*taper))
    for i in range(len(points)-1, -1, -1):
        x, y = points[i]
        a, b = points[max(0, i-1)], points[min(len(points)-1, i+1)]
        dx, dy = b[0]-a[0], b[1]-a[1]
        length = math.hypot(dx, dy) or 1
        taper = .45 if i in (0, len(points)-1) else 1
        vertices.append((x+dy/length*width*.5*taper, y-dx/length*width*.5*taper))
    mat = api.shared.material(name+'_energy', color, emission=.65, alpha=alpha)
    objects = [api.polygon_object(name, [vertices], [mat], (0, 0, .035), 0, lambda x,y: 0)]
    if core:
        # The white hot interior belongs to the existing glow pass. The blue
        # channel is colored energy, not a dark expanded contour silhouette.
        inner = ribbon(api, name+'_core', points, width*.36, core, alpha*.95)
        for obj in inner:
            obj['bullet_role'] = 'glow'
            obj.location.z += .003
            node = next(n for n in obj.data.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
            node.inputs['Emission Strength'].default_value = 1.8
        objects += inner
    return objects


def cloud(api, name, center, radius, color, shade, alpha, seed):
    """Colored billow with internal shading; no perimeter shell or gray haze."""
    rng = random.Random(seed)
    shape = [(math.cos(i*TAU/24)*radius*(.88+rng.random()*.18),
              math.sin(i*TAU/24)*radius*(.75+rng.random()*.16)) for i in range(24)]
    objects = []
    for i, (scale, tint, opacity, offset) in enumerate([
        (1, shade, alpha*.87, (0,0)), (.83, color, alpha*.88, (-radius*.08,radius*.06)),
        (.43, tuple(min(1,c*1.3+.04) for c in color), alpha*.45, (-radius*.15,radius*.17))]):
        polygon = [(x*scale+offset[0], y*scale+offset[1]) for x,y in shape]
        mat = api.shared.material(name+f'_tone{i}', tint, emission=1.2 if i==2 else .22, alpha=opacity)
        objects.append(api.polygon_object(name+f'_{i}', [polygon], [mat],
            (center[0],center[1],.012+i*.004), 0, lambda x,y: 0,role='glow' if i==2 else 'base'))
    return objects


def electricity(api, name, phase, opacity=1, impact=False, variant=0, lean=False):
    """Three different strikes per cycle, with held topology and fast extinction."""
    event = min(2, int(phase*3))
    local = (phase*3) % 1
    strength = (1-.80*local) if local < .80 else .14
    if impact:
        strength *= min(1, max(0,(1-phase)/.24))
    batch = []
    count = 2 if lean else 4
    for arm in range(count):
        rng = random.Random(4103+event*137+arm*29+variant*911)
        start = arm*TAU/count + variant*.47 + event*.23
        if impact:
            radius = .12+.22*math.sin(min(1,phase/.65)*math.pi/2)
            points = []
            for step in range(6):
                r = radius*(.16+step*.16)
                a = start+rng.uniform(-.29,.29)
                points.append((math.cos(a)*r, math.sin(a)*r))
        else:
            points = []
            for step in range(7):
                a = start + step*.22
                points.append((math.cos(a)*(.19+rng.uniform(-.025,.025)),
                               math.sin(a)*(.34+rng.uniform(-.035,.035))))
        alpha = opacity*strength*(.87+.13*(arm%2))
        batch += ribbon(api, f'{name}_arc{arm}', points, .040 if impact else .035,
                        (.055,.19,.95), alpha, (.70,.89,1))
        if not lean and (arm+event)%2 == 0:
            a = points[3]
            dx,dy = math.cos(start),math.sin(start)
            branch = [a,(a[0]+dx*.065-dy*.035,a[1]+dy*.065+dx*.035),
                      (a[0]+dx*.12,a[1]+dy*.12)]
            batch += ribbon(api,f'{name}_jump{arm}',branch,.025,(.08,.30,1),alpha,(.8,.93,1))
    return batch


def present(api, name, family, rows, index, kind, opacity):
    key = family['key']
    count = family.get('flight_frames',24) if kind == 'flight' else (6 if kind == 'tracer' else 12)
    phase = index/count
    residue = kind == 'residue'
    tracer = kind == 'tracer'
    # Existing native IDs select the same reproducible decoration family. Motion
    # below is explicitly authored, not a new NeXus simulation qualification.
    seed = sum(row['slot'] for row in rows)
    batch = []
    if key == 'arc':
        batch = electricity(api,name,phase,opacity)
    elif key == 'morphium':
        for pair in range(2):
            angle = phase*TAU + pair*math.pi/2
            for side in (-1,1):
                x = side*.17*math.cos(angle)
                y = side*.34*math.sin(angle)
                if residue:
                    x *= 1+phase*.6
                    y = y*.45-.25*phase
                batch += api.faceted_piece(f'{name}_{pair}_{side}',family,.105,.062,'diamond',
                    opacity*(.85+.15*abs(math.cos(angle))), (x,y,.025),
                    angle+side*.3,hot=1.35)
        if not residue:
            for side in (-1,1):
                t=(phase+.35)%1
                batch += api.faceted_piece(f'{name}_shed{side}',family,.065,.038,'asymmetric-shard',
                    opacity*(1-t)*.9,(side*(.10+.04*t),-.29-.40*t,.025),side*.5,hot=1.3)
    elif key == 'cryo':
        for slot in range(5):
            t=(phase+slot/5)%1
            if residue: t=min(.99,(index+slot*.8)/15)
            for side in (-1,1):
                x=side*(.055+.17*t)
                y=(-.20-.82*t) if not residue else (-.10-.30*t)
                angle=side*(slot*.57+t*1.8)
                large=slot in (1,4)
                batch += api.faceted_piece(f'{name}_{slot}_{side}',family,
                    (.12 if large else .075)*(1-.18*t),.048 if large else .026,
                    'asymmetric-shard' if large else 'prism',opacity*min(1,(1-t)/.2),
                    (x,y,.02),angle,hot=.8)
    elif key == 'corrosive':
        for slot in range(3):
            t=(phase+slot/3)%1
            if residue:t=min(.99,(index+slot*2)/17)
            for side in (-1,1):
                x=side*(.065+.11*t+.025*math.sin(t*TAU+slot))
                y=-.22-.57*t if not residue else -.08-.24*t
                alpha=opacity*min(1,(1-t)/.24)
                radius=.065+.040*math.sin(t*math.pi)
                batch += cloud(api,f'{name}_{slot}_{side}',(x,y),radius,
                    (.49,.82,.035),(.10,.22,.012),alpha,seed+slot*13+(side==1)*3)
    elif key == 'hexafluoride':
        for slot in range(3):
            t=(phase+slot/3)%1
            if residue:t=min(.99,(index+slot*2)/17)
            alpha=opacity*min(1,(1-t)/.22)
            y=-.21-.69*t if not residue else -.08-.27*t
            for side in (-1,1):
                x=side*(.07+.10*t)
                curl=[(x+side*math.sin(j*.45+t*2)*.06,y-j*.025) for j in range(8)]
                batch += ribbon(api,f'{name}_{slot}_{side}',curl,.048,(.035,.57,.34),alpha,
                                (.29,.95,.65) if not residue else None)
                batch += cloud(api,f'{name}_vapor{slot}_{side}',(x,y-.08),.062,
                    (.14,.69,.46),(.015,.20,.13),alpha*.48,seed+slot+side)
                if slot == 1:
                    batch += api.faceted_piece(f'{name}_plate{side}',family,.065,.048,'hex-prism',
                        alpha,(x+side*.04,y-.10,.03),side*(.5+t),hot=.8)
    elif key == 'oxyfluoride':
        for slot in range(3):
            t=(phase+slot/3)%1
            if residue:t=min(.99,(index+slot*2)/17)
            alpha=opacity*min(1,(1-t)/.21)
            y=-.21-.64*t if not residue else -.08-.26*t
            for side in (-1,1):
                x=side*(.055+.045*t)
                points=[(x,y+.055),(x+side*.018,y-.015),
                        (x-side*.018,y-.085),(x+side*.025,y-.145)]
                batch += ribbon(api,f'{name}_flame{slot}_{side}',points,.071*(1-.32*t),
                    (1,.24,.015),alpha,(1,.91,.51))
                batch += api.faceted_piece(f'{name}_cinder{slot}_{side}',family,.068,.024,'prism',
                    alpha*.85,(side*(.12+.04*t),y-.10,.03),side*.25,hot=1.6)
        if not residue:
            batch += ribbon(api,name+'_white',[(0,-.20),(0,-.37),(0,-.44)],.034,
                            (1,.69,.15),opacity,(1,.98,.80))
    elif key == 'neutron':
        for slot in range(3):
            t=(phase+slot/3)%1
            if residue:t=min(.99,(index+slot*2)/17)
            y=-.22-.77*t if not residue else -.08-.28*t
            alpha=opacity*min(1,(1-t)/.23)*(.55+.45*(math.sin(t*TAU)**2))
            batch += ribbon(api,f'{name}_pulse{slot}',[(0,y+.045),(0,y-.060)],.04,
                            (.11,.40,.80),alpha,(.78,.96,1))
            for side in (-1,1):
                x=side*(.068+.026*t)
                batch += ribbon(api,f'{name}_ion{slot}_{side}',[(x,y+.055),(x,y-.075)],.022,
                    (.09,.35,.83),alpha,(.68,.91,1))
    else:
        raise ValueError(key)
    if tracer:
        # Beam textures stretch along their axis. Collapse orbital/corona width,
        # retain the family signature, and never introduce a stretched body.
        for obj in batch:
            for vertex in obj.data.vertices:
                vertex.co.x *= .60
                if key in ('arc','morphium'):
                    vertex.co.y -= .27
    if residue:
        # Keep the existing single residue atlas/layer for every family.
        for obj in batch:obj['bullet_role']=family['residue_role']
    return batch
