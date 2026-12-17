"""Task-owned NeXus purge qualification recipe; execute through live Blender MCP.

This is a small combined-solver pilot, not approved production artwork. One scene
per revision, fresh managed caches, and the skill's resource/transfer owners are
mandatory. Arrival-effect scenes and preferences are never edited here.
"""
from pathlib import Path
from contextlib import contextmanager
import copy
import hashlib
import json
import math
import sys

SKILL = Path.home() / ".codex/skills/blender-nexus/scripts"
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))
import bpy
import nexus_runtime as nx

DENSE_SAMPLES = 8

# NeXus time-property setters interpret values in their per-property display mode.
# Keep these purge controls independent of the user's saved Frames/Seconds preference.
TIME_FIELDS = {
    "ID_NX_EMITTER_EMIT_START", "ID_NX_EMITTER_EMIT_END",
    "ID_NX_EMITTER_LIFETIME", "ID_NX_EMITTER_LIFETIME_VAR",
    "ID_NX_SHEETER_ONSET_AGE", "ID_NX_SHEETER_AGE_MAX", "ID_NX_SHEETER_AGE_VARIATION",
    "ID_NX_FOAM_LAYER_FOAM_LIFE", "ID_NX_FOAM_LAYER_SPRAY_LIFE",
    "ID_NX_FOAM_LAYER_FOAM_LIFE_VAR", "ID_NX_FOAM_LAYER_SPRAY_LIFE_VAR",
    "ID_NX_FOAM_CHANGE_TYPE_TIME", "ID_NX_FOAM_BLEND_TIME",
}


def ref(name):
    return {"object": name}


def rolling_aperture_depth(x,z,rx,rz,phase,profile='baseline'):
    """A fixed oval with a rotating, positive-definite normal field.

    Only source depth changes. Its projected opening cannot exceed the measured
    nozzle. Correlated transverse birth velocities replace the flat fan; these
    are source controls, not a post-solve deformation or native timing change.
    """
    horizontal,vertical,swing,cross=(24,22,.08,.06) if profile=='bounded' else (18,16,.18,.16)
    a=math.tan(math.radians(horizontal))*(1+swing*math.cos(phase))
    b=math.tan(math.radians(vertical))*(1-swing*math.cos(phase))
    c=cross*math.sin(phase+.32*math.sin(3*phase))
    return -.5*(a*x*x/rx+b*z*z/rz+2*c*x*z/math.sqrt(rx*rz))


def recipe(revision, candidate="qualification", disturbance_strength=2., flow_viscosity=None, split_secondary=False, spray_probe=False, secondary_probe=None, secondary_transition=False, impact_layout=None, rolling_profile='baseline'):
    prefix = "purge_" + revision + "_"
    if rolling_profile not in ('baseline','bounded') or (rolling_profile!='baseline' and candidate!='spine-rolling-dense'):
        raise ValueError('Bounded normal variation belongs to the rolling spine source')
    if spray_probe and not split_secondary:
        raise ValueError('Spray creation probe requires independent native class outputs')
    if secondary_probe not in (None,'foam-to-spray','spray-unbounded','foam-auto') or (secondary_probe and not split_secondary):
        raise ValueError('Use a declared split-output diagnostic')
    if secondary_probe=='spray-unbounded' and not spray_probe:
        raise ValueError('The unbounded Spray control retains the explicit Spray creation terms')
    if secondary_probe=='foam-auto' and spray_probe:
        raise ValueError('The transition control retains the baseline creation terms')
    if secondary_transition and (not split_secondary or spray_probe or secondary_probe
            or candidate not in ('packet-convex-dense','packet-swept-dense')):
        raise ValueError('Full-tail transition detail requires one split-output convex packet')
    if impact_layout not in (None,'fan','split','tongue') or (impact_layout and candidate!='impact-sheet-dense'):
        raise ValueError('Landing layouts require the shallow-sheet candidate')
    if flow_viscosity is not None and (candidate not in ('spine-convex-dense','packet-convex-dense','spine-swept-dense','packet-swept-dense','spine-lobed-dense','spine-folded-dense','spine-rolling-dense')
            or not math.isfinite(flow_viscosity) or not 0<=flow_viscosity<=20):
        raise ValueError('Explicit viscosity comparison requires a convex flight candidate and value in [0,20]')
    def obj(name, kind, settings=None, **kwargs):
        return dict(name=prefix+name, type=kind, settings=settings or {}, **kwargs)
    def link(name):
        return ref(prefix+name)
    spec = {
        "name": "Purge NeXus " + revision,
        "frame_start": 1, "frame_end": 72, "fps": 60, "unit_scale": 1,
        "objects": [
            obj("body", "NX_EMITTER", {
                "ID_NX_EMITTER_SHAPE": "DISC",
                "ID_NX_EMITTER_SHAPE_RADIUS": .18,
                "ID_NX_EMITTER_SHAPE_ROTATION": "Y_POS",
                "ID_NX_EMITTER_BIRTHRATE": 16000,
                "ID_NX_EMITTER_SPEED": 4,
                "ID_NX_EMITTER_RADIUS": .035,
                "ID_NX_EMITTER_FULL_LIFETIME": False,
                "ID_NX_EMITTER_LIFETIME": 65,
                "ID_NX_EMITTER_NOISE_SEED": 11011,
                "create_point_cloud": True, "point_cloud_props": "ALL",
            }, location=[0,0,.65], rotation_euler=[-.24,0,0], scale=[1,1,.6]),
            obj("secondary", "NX_EMITTER", {
                "ID_NX_EMITTER_BIRTHRATE": 0,
                "ID_NX_EMITTER_FULL_LIFETIME": False,
                "ID_NX_EMITTER_LIFETIME": 24,
                "create_point_cloud": True, "point_cloud_props": "ALL",
            }),
            obj("sheet", "NX_EMITTER", {
                "ID_NX_EMITTER_BIRTHRATE": 0,
                "ID_NX_EMITTER_FULL_LIFETIME": False,
                "ID_NX_EMITTER_LIFETIME": 32,
                "ID_NX_EMITTER_LIFETIME_VAR": 8,
                "create_point_cloud": True, "point_cloud_props": "ALL",
            }),
            obj("gravity", "NX_GRAVITY"),
            obj("floor", "PLANE", scale=[5,5,5]),
            obj("collision", "NX_COLLIDER", {"collider_objects": [
                {"obj": link("floor"), "ID_NX_COLLIDER_BOUNCE": 0}]}),
            obj("fluid", "NX_FLUIDS", {
                "ID_XPFLUIDGPU_SOLVER_CHOICE": "APIC",
                "ID_NX_FLIPFLUIDS_VOXELSIZE": .08,
                "ID_NX_FLIPFLUIDS_VISCOSITY": .008,
                "ID_NX_FLIPFLUIDS_SURFACETENSION": .03,
                "ID_NX_FLIPFLUIDS_MAXSUBSTEPS": 6,
                "fluids_flip_domain_size": [8,8,3],
                "ID_NX_FLIPFLUIDS_WALLS_XMINUS": "OPEN",
                "ID_NX_FLIPFLUIDS_WALLS_XPLUS": "OPEN",
                "ID_NX_FLIPFLUIDS_WALLS_YMINUS": "OPEN",
                "ID_NX_FLIPFLUIDS_WALLS_YPLUS": "OPEN",
                "ID_NX_FLIPFLUIDS_WALLS_ZMINUS": "OPEN",
                "ID_NX_FLIPFLUIDS_WALLS_ZPLUS": "OPEN",
            }),
            obj("sheeter", "NX_SHEETER", {
                "ID_NX_SHEETER_OUTPUT_EMITTER": link("sheet"),
                "ID_NX_SHEETER_MAX_PARTICLES": 24000,
                "ID_NX_SHEETER_COVERAGE_TARGET": 2.5,
                "ID_NX_SHEETER_SPAWN_RADIUS": .025,
                "ID_NX_SHEETER_ONSET_AGE": 8,
                "ID_NX_SHEETER_CHECK_AGE": True,
                "ID_NX_SHEETER_AGE_MAX": 50,
                "ID_NX_SHEETER_AGE_VARIATION": 8,
                "ID_NX_SHEETER_REMOVE_SPARSE": True,
            }),
            obj("foam", "NX_FOAM", {
                "ID_NX_FOAM_SOLVER": "APIC",
                "ID_NX_FOAM_OUTPUT_EMITTER": link("secondary"),
                "ID_NX_FOAM_GRAVITY": link("gravity"),
                "ID_NX_FOAM_BUBBLE_ENABLE": False,
                "ID_NX_FOAM_MAX_PARTICLES": 32000,
                "ID_NX_FOAM_LAYER_FOAM_CREATE_EMISSION": .35,
                "ID_NX_FOAM_LAYER_SPRAY_CREATE_EMISSION": .12,
                "ID_NX_FOAM_LAYER_FOAM_RADIUS": .018,
                "ID_NX_FOAM_LAYER_SPRAY_RADIUS": .01,
                "ID_NX_FOAM_LAYER_FOAM_LIFE": 36,
                "ID_NX_FOAM_LAYER_SPRAY_LIFE": 18,
                "ID_NX_FOAM_DIFFUSE_FOAM_DRAG": 1,
            }),
            obj("surface", "NX_MESHER", {
                "ID_NX_MESHER_GRID_SIZE": .035,
                "ID_NX_MESHER_SURFACE_SIZE": .065,
                "ID_NX_MESHER_EXPORT_COLOUR": True,
                "ID_NX_MESHER_EXPORT_VELOCITY": True,
                "mesher_layers": [
                    {"item_type":"ID_NX_MESHER_LAYER_TYPE_EMITTER","obj":link(name)}
                    for name in ("body", "sheet")],
            }),
        ],
    }
    if candidate != "qualification":
        profiles = {
            "heavy": dict(rate=9000, speed=10, viscosity=3.5, tension=6, foam=.10, sheet=2.8, friction=30),
            "aerated": dict(rate=7600, speed=11, viscosity=1.8, tension=2.5, foam=.16, sheet=3.8, friction=18),
            "impact": dict(rate=14000, speed=18, viscosity=1.2, tension=1.5, foam=.08, sheet=3.4, friction=7),
        }
        probe = candidate in ('flow-probe-free','flow-probe-apic')
        folded = candidate=='spine-folded-dense'
        rolling = candidate=='spine-rolling-dense'
        lobed = folded or candidate=='spine-lobed-dense'
        swept = rolling or lobed or candidate in ('spine-swept-dense','packet-swept-dense')
        convex = swept or candidate in ('spine-convex-dense','packet-convex-dense')
        disturbed = folded or rolling or candidate in ('spine-disturbed-dense','packet-disturbed-dense')
        flight = convex or probe or disturbed or candidate in ('spine-dense','packet-dense','spine-aerated-dense','packet-aerated-dense')
        aerated_flight = convex or probe or disturbed or candidate in ('spine-aerated-dense','packet-aerated-dense')
        packet = candidate.startswith('packet-')
        profile = profiles['aerated' if aerated_flight else 'heavy' if flight else 'impact' if candidate in ('impact-dense','impact-sheet-dense') else candidate]
        spec["frame_end"] = 152
        entries = {entry["name"].removeprefix(prefix): entry for entry in spec["objects"]}
        body = entries["body"]
        # Dark aperture measurement in the retained orthographic source view:
        # 46x31 px at ortho 2.55 / 640px, then the approved uniform 1.77 fit.
        # Height is projected; final oblique attachment still needs native review.
        body.update(location=[0,0,2.5198106766], rotation_euler=[-.25,0,0],
                    scale=[1,1,31/46])
        body["settings"].update({
            "ID_NX_EMITTER_SHAPE_RADIUS": .3244078125/2,
            "ID_NX_EMITTER_RADIUS": .025,
            "ID_NX_EMITTER_BIRTHRATE": profile["rate"],
            "ID_NX_EMITTER_SPEED": profile["speed"],
            "ID_NX_EMITTER_SHAPE_ANGLE": math.radians(3),
            "ID_NX_EMITTER_EMIT_ALL": False,
            "ID_NX_EMITTER_EMIT_START": 2,
            "ID_NX_EMITTER_EMIT_END": 60,
        })
        entries["floor"].update(location=[0,4,0],scale=[7,10,1])
        entries["collision"]["settings"]["collider_objects"][0]["ID_NX_COLLIDER_FRICTION"] = profile["friction"]
        entries["fluid"].update(location=[0,4,1.3])
        entries["fluid"]["settings"].update({
            # Keep the combined solve within the six-worker/VRAM guard. This
            # retains open margins around the observed trajectory and landing.
            "fluids_flip_domain_size":[8,12,3.5],
            "ID_NX_FLIPFLUIDS_VOXELSIZE": .06,
            "ID_NX_FLIPFLUIDS_VISCOSITY": profile["viscosity"],
            "ID_NX_FLIPFLUIDS_SURFACETENSION": profile["tension"],
        })
        entries["sheeter"]["settings"].update({
            "ID_NX_SHEETER_MAX_PARTICLES": 80000,
            "ID_NX_SHEETER_COVERAGE_TARGET": profile["sheet"],
            "ID_NX_SHEETER_SPAWN_RADIUS": .02,
        })
        entries["foam"]["settings"].update({
            "ID_NX_FOAM_MAX_PARTICLES": 80000,
            "ID_NX_FOAM_LAYER_FOAM_CREATE_EMISSION": profile["foam"],
            "ID_NX_FOAM_LAYER_SPRAY_CREATE_EMISSION": .035,
            "ID_NX_FOAM_LAYER_FOAM_RADIUS": .009,
            "ID_NX_FOAM_LAYER_SPRAY_RADIUS": .006,
            "ID_NX_FOAM_LAYER_FOAM_LIFE": 18,
            "ID_NX_FOAM_LAYER_SPRAY_LIFE": 12,
        })
        entries["surface"]["settings"].update({
            "ID_NX_MESHER_GRID_SIZE": .04,
            "ID_NX_MESHER_SURFACE_SIZE": .065,
        })
        if candidate.startswith('impact'):
            # A finite landing solve prevents sustained central feeding from
            # building the rejected opaque disc. The continuous spine is a
            # separate family. Entry width is the selected 2.5x nozzle opening.
            spec['frame_end'] = 96
            body.update(location=[0,-.5,.9],rotation_euler=[-.8,.09,0])
            body['settings'].update({
                'ID_NX_EMITTER_SHAPE_RADIUS':.3244078125*2.5/2,
                'ID_NX_EMITTER_EMIT_END':14,
                'ID_NX_EMITTER_LIFETIME':38,
                'ID_NX_EMITTER_LIFETIME_VAR':8,
            })
            entries['fluid'].update(location=[0,0,.8])
            entries['fluid']['settings']['fluids_flip_domain_size'] = [9,9,2.2]
            entries['floor'].update(location=[0,0,0],scale=[6,6,1])
            # Radially separating neighbours need lateral film bridges. Keep
            # the density/tear/lifetime bounds; remove only velocity alignment.
            entries['sheeter']['settings']['ID_NX_SHEETER_UBER_VEL_ALIGN'] = False
            if candidate in ('impact-dense','impact-sheet-dense'):
                # More samples per former sample with cubic radius compensation
                # keeps the authored particle-volume proxy constant. Actual
                # spread/mesh volume remain measured, not assumed conserved.
                radius_factor = DENSE_SAMPLES**(-1/3)
                body['settings']['ID_NX_EMITTER_BIRTHRATE'] *= DENSE_SAMPLES
                body['settings']['ID_NX_EMITTER_RADIUS'] *= radius_factor
                entries['sheeter']['settings']['ID_NX_SHEETER_SPAWN_RADIUS'] *= radius_factor
                for key in ('ID_NX_FOAM_LAYER_FOAM_RADIUS','ID_NX_FOAM_LAYER_SPRAY_RADIUS'):
                    entries['foam']['settings'][key] *= radius_factor
                entries['surface']['settings'].update({
                    'ID_NX_MESHER_GRID_SIZE':.02,
                    'ID_NX_MESHER_SURFACE_SIZE':.065*radius_factor,
                })
                # Shift the compact domain around the measured landing bounds;
                # preserve the headroom guard rather than raising its limit.
                entries['fluid'].update(location=[0,1.7,.6])
                entries['fluid']['settings'].update({
                    'fluids_flip_domain_size':[8,8,1.8],
                    'ID_NX_FLIPFLUIDS_VOXELSIZE':.04,
                })
            if candidate=='impact-sheet-dense':
                # The retained landing piles into a round mound. Start with a
                # lower, shallower finite application before deriving distinct
                # source layouts. Sampling density is unchanged; this is less
                # offline source volume, never a change to native fluid debit.
                body['location'][2]=.55
                body['rotation_euler'][0]=-.45
                body['settings']['ID_NX_EMITTER_EMIT_END']=10
                spec['impact_layout']={'name':impact_layout or 'shallow-control',
                    'comparison':'112000 samples/s retained; height .55, angle -.45, emission ends10',
                    'appearance':'unverified advancing sheet; common impact center and scale',
                    'gameplay_changed':False}
                if impact_layout in ('fan','tongue'):
                    spec['impact_source_motion']={'object':prefix+'body','frames':[2,10],
                        'x':[-.15,.15] if impact_layout=='fan' else [.10,-.05],
                        'policy':'one smooth lateral sweep; constant emission rate, no recurring pulse'}
                if impact_layout=='tongue':
                    body['scale'][0]*=1.25
                    body['scale'][2]*=.8
                if impact_layout=='split':
                    spec['objects'].append(obj('floor_relief','UV_SPHERE',
                        location=[.25,.65,0],scale=[.125,.4,.12]))
                    entries['collision']['settings']['collider_objects'].append(
                        {'obj':link('floor_relief'),'ID_NX_COLLIDER_BOUNCE':0,
                         'ID_NX_COLLIDER_FRICTION':profile['friction']})
                    spec['impact_layout']['offline_relief']='Rounded off-center .25 wide/.8 long/.12 above floor; excluded from sprites'
        elif flight:
            # Short local geometry for native links/packets. Native Factorio
            # transport, not this offline displacement, owns the final flight.
            radius_factor = DENSE_SAMPLES**(-1/3)
            spec['frame_end'] = 72 if packet else 144
            body['settings'].update({
                'ID_NX_EMITTER_BIRTHRATE':profile['rate']*DENSE_SAMPLES,
                'ID_NX_EMITTER_RADIUS':.025*radius_factor,
                'ID_NX_EMITTER_EMIT_END':8 if packet else 80,
                'ID_NX_EMITTER_LIFETIME':20,'ID_NX_EMITTER_LIFETIME_VAR':2,
            })
            # Generated sheet/foam can outlive a primary particle. Include the
            # downstream tail and floor, then verify actual component extrema;
            # open walls must not silently substitute for intended extinction.
            entries['fluid'].update(location=[0,4.5,1.5])
            entries['fluid']['settings'].update({
                'fluids_flip_domain_size':[3,10,3.5],'ID_NX_FLIPFLUIDS_VOXELSIZE':.04})
            entries['sheet']['settings'].update({'ID_NX_EMITTER_LIFETIME':18,'ID_NX_EMITTER_LIFETIME_VAR':2})
            entries['sheeter']['settings'].update({
                'ID_NX_SHEETER_SPAWN_RADIUS':.02*radius_factor,
                'ID_NX_SHEETER_AGE_MAX':24,'ID_NX_SHEETER_AGE_VARIATION':4})
            entries['foam']['settings'].update({
                'ID_NX_FOAM_LAYER_FOAM_RADIUS':.009*radius_factor,
                'ID_NX_FOAM_LAYER_SPRAY_RADIUS':.006*radius_factor,
                'ID_NX_FOAM_LAYER_FOAM_LIFE':10,'ID_NX_FOAM_LAYER_SPRAY_LIFE':6})
            entries['surface']['settings'].update({
                'ID_NX_MESHER_GRID_SIZE':.02,'ID_NX_MESHER_SURFACE_SIZE':.065*radius_factor})
            if aerated_flight:
                # Dense heavy-r1 remains an immutable smooth-capsule baseline.
                # Change the flow family, not merely the particle count: retain
                # eightfold sampling while lowering cohesion, allowing a wider
                # cone and reserving sheet breakup for older travelling fluid.
                body['settings']['ID_NX_EMITTER_BIRTHRATE'] = profiles['heavy']['rate']*DENSE_SAMPLES
                body['settings']['ID_NX_EMITTER_SHAPE_ANGLE'] = math.radians(4)
                entries['sheeter']['settings']['ID_NX_SHEETER_ONSET_AGE'] = 14
                entries['foam']['settings'].update({
                    'ID_NX_FOAM_LAYER_FOAM_CREATE_EMISSION':1.2,
                    'ID_NX_FOAM_LAYER_SPRAY_CREATE_EMISSION':.25})
            if disturbed:
                if not math.isfinite(disturbance_strength) or not 0<disturbance_strength<=20:
                    raise ValueError('Use a bounded explicit disturbance strength in (0,20]')
                # A localized force changes the connected flow, rather than
                # putting additional particles around the rejected smooth rod.
                # Secondary particles have their own group and never receive it.
                spec['objects'] += [
                    obj('flow_group','NX_GROUP',{'ID_NX_GROUP_INHERIT_EMITTER':True}),
                    obj('secondary_group','NX_GROUP',{'ID_NX_GROUP_INHERIT_EMITTER':True}),
                    obj('edge_box','NX_FALLOFF',{
                        'ID_NX_FALLOFF_MODE':'ID_NX_FALLOFF_MODE_BOX',
                        'ID_NX_FALLOFF_BOX_SIZE_OUTER':[1.4,1.6,1.4] if folded or rolling else [1,1.5,1.2],
                        'ID_NX_FALLOFF_BOX_SIZE_OFFSET':-.2,
                        'ID_NX_FALLOFF_WEIGHT':100,'ID_NX_FALLOFF_SCALE':100,
                    },location=[0,1.65,1.9] if folded or rolling else [0,3.35,1.3]),
                    obj('edge_noise','NX_TURBULENCE',{
                        'groups_affected':[{'obj':link('flow_group'),'enabled':True}],
                        'turbulence_layers':[{
                            'item_type':'SIMPLEX','enabled':True,
                            'direction_mode':'ACCELERATION','blend_mode':'NORMAL','blend_strength':100,
                            'seed':11011,'strength':disturbance_strength,
                            'scale':30,'frequency':25,'scale_vec':[.65,0,1] if folded or rolling else [1,0,.35],'octaves':1,
                            'falloffs':[{'obj':link('edge_box'),'enabled':True,
                                'falloff_blend_mode':'NORMAL','falloff_blend_strength':100}],
                        }],
                    },replace_collections=['turbulence_layers']),
                ]
                for emitter,group in (('body','flow_group'),('sheet','flow_group'),('secondary','secondary_group')):
                    entry = entries[emitter]
                    entry.setdefault('replace_collections',[]).append('emitter_groups')
                    entry['settings'].update({'ID_NX_EMITTER_GROUP_MODE':'FIRST_GROUP',
                        'emitter_groups':[{'obj':link(group),'enabled':True}]})
                entries['sheeter']['settings']['ID_NX_SHEETER_OUTPUT_GROUP'] = link('flow_group')
                for role in ('FOAM','SPRAY','BUBBLE'):
                    entries['foam']['settings'][f'ID_NX_FOAM_LAYER_{role}_GROUP'] = link('secondary_group')
            if probe:
                # A short diagnostic isolates birth divergence from APIC. No
                # turbulence, secondary generation or appearance claim. Both
                # candidates retain the same sampling, gravity and mesher.
                spec['frame_end'] = 48
                body['settings']['ID_NX_EMITTER_SHAPE_ANGLE'] = math.radians(14)
                body['settings']['ID_NX_EMITTER_EMIT_END'] = 40
                entries['foam']['settings']['enabled'] = False
                entries['sheeter']['settings']['enabled'] = False
                entries['fluid']['settings']['enabled'] = candidate=='flow-probe-apic'
            if convex:
                # Random cone directions average away in the APIC grid (retained
                # 14-degree free/APIC probe). Correlate outward velocity with
                # aperture position using a shallow convex surface and normals.
                body['settings'].update({'ID_NX_EMITTER_SHAPE':'OBJECT',
                    'ID_NX_EMITTER_SHAPE_ANGLE':0.,
                    'ID_NX_EMITTER_MODE':'RANDOM','ID_NX_EMITTER_EMITTYPE':'RATE',
                    'ID_NX_EMITTER_STICK_TO_SOURCE':False,
                    'emitter_objects':[{'obj':link('nozzle_source'),'enabled':True,
                        'region_mode':'INCLUDE','emitter_object_emit_from':'POLY_AREA',
                        'emitter_object_direction':'NORMAL','emitter_object_one_per_element':False,
                        'emitter_object_stick':False}]})
                body.setdefault('replace_collections',[]).append('emitter_objects')
                spec['objects'].append(obj('nozzle_source','PLANE',
                    location=body['location'],rotation_euler=body['rotation_euler']))
                spec['emitter_geometry']={'object':prefix+'nozzle_source','kind':'convex oval',
                    'radius_x':.3244078125/2,'radius_z':.21862265625/2,
                    'edge_normal_degrees':14.,'rings':8,'sectors':48,
                    'purpose':'correlated outward birth velocity; simulation source only'}
                if flow_viscosity is not None:
                    entries['fluid']['settings']['ID_NX_FLIPFLUIDS_VISCOSITY'] = flow_viscosity
                if swept:
                    # The native isolation pilot identifies a rigid primary tube
                    # and regular packet rims. Correlate birth direction over
                    # time instead of adding another random particle halo. Flow
                    # rate stays constant; this is an authored fluid-source
                    # motion, not a change to the turret or native trajectory.
                    spec['frame_end'] = 72 if packet else 176
                    body['settings']['ID_NX_EMITTER_EMIT_END'] = 8 if packet else 112
                    spec['source_motion'] = {
                        'object':prefix+'nozzle_source','period_frames':32,
                        'base_rotation':list(body['rotation_euler']),
                        'yaw_terms':[[2,.12,.4],[5,.035,1.3],[7,.018,2.1]],
                        'pitch_terms':[[3,.045,.9],[5,.02,2.2]],
                        'policy':'Constant emission volume; coherent transverse birth directions; source only',
                        'production_source_frames':[48,79] if not packet else None,
                        'natural_next_reference':80 if not packet else None,
                    }
                if lobed:
                    # Shape the portion that survives the native spine crop.
                    # The old force/sheeter started at or beyond its faded end.
                    spec['emitter_geometry'].update(kind='unequal lobes with connected web',
                        edge_normal_degrees=20.,vertical_normal_degrees=6.,web_fraction=.32,
                        lobe_asymmetry=.12,opening_amplitude=.25)
                    spec['source_motion'].update(yaw_terms=[[2,.025,.4],[5,.012,1.3]],
                        pitch_terms=[[3,.012,.9]],
                        policy='Constant72000/s; animated connected cross-section; no per-pose recentering')
                    entries['sheeter']['settings']['ID_NX_SHEETER_ONSET_AGE']=9
                    spec['source_measurement']={'visible_axial_interval':[.65,2.85],
                        'opaque_axial_interval':[.93,2.57],'target_connected_width':[.649,.973],
                        'target_width':.811,'excludes':'detached spray',
                        'limitation':'nominal age/distance estimate; actual native witnesses required'}
                if rolling:
                    spec['emitter_geometry'].update(kind='rolling oval normal field',
                        edge_normal_degrees=24. if rolling_profile=='bounded' else 18.,
                        vertical_normal_degrees=22. if rolling_profile=='bounded' else 16.,
                        normal_profile=rolling_profile,
                        curvature_swing=.08 if rolling_profile=='bounded' else .18,
                        cross_curvature=.06 if rolling_profile=='bounded' else .16,
                        normal_period_frames=32,
                        policy='Fixed oval X/Z; varying quadratic source depth; no rotating nozzle or particle-rate pulses')
                    spec['source_motion'].update(yaw_terms=[[2,.025,.4],[5,.012,1.3]],
                        pitch_terms=[[3,.012,.9]],policy='Constant72000/s; three-dimensional correlated birth flow')
                    entries['sheeter']['settings']['ID_NX_SHEETER_ONSET_AGE']=9
    if split_secondary:
        # Native per-class output routing is a diagnostic boundary: unchanged
        # fluid/emission parameters, separately measurable surface foam/spray.
        # A shared emitter's radius alone cannot prove native class membership.
        spec['objects'].append(obj('spray','NX_EMITTER',{
            'ID_NX_EMITTER_BIRTHRATE':0,'ID_NX_EMITTER_FULL_LIFETIME':False,
            'ID_NX_EMITTER_LIFETIME':24,'create_point_cloud':True,'point_cloud_props':'ALL'}))
        foam=next(entry for entry in spec['objects'] if entry['type']=='NX_FOAM')
        foam['settings'].update({'ID_NX_FOAM_LAYER_FOAM_EMITTER':link('secondary'),
                                 'ID_NX_FOAM_LAYER_SPRAY_EMITTER':link('spray')})
        spec['split_secondary_outputs']=True
        if spray_probe:
            # The baseline's separate Spray output is empty at production
            # samples. Test its documented creation terms before rendering
            # another coherent surface-foam sleeve as airborne breakup.
            foam['settings'].update({'ID_NX_FOAM_FOAM_ENABLE':False,
                'ID_NX_FOAM_SPRAY_ENABLE':True,
                'ID_NX_FOAM_LAYER_SPRAY_CREATE_EMISSION':1.5,
                'ID_NX_FOAM_LAYER_SPRAY_CREATE_TRAPPED_AIR':0.,
                'ID_NX_FOAM_LAYER_SPRAY_CREATE_CREST_RATE':1.,
                'ID_NX_FOAM_LAYER_SPRAY_CREATE_CREST_MAX':.5,
                'ID_NX_FOAM_LAYER_SPRAY_CREATE_VORT_WEIGHT':1.,
                'ID_NX_FOAM_LAYER_SPRAY_CREATE_VORT_MIN':.1})
            spec['spray_creation_probe']='Foam disabled; spray air/crest/vorticity terms; fluid source unchanged'
        if secondary_probe or secondary_transition:
            if secondary_probe:
                spec['frame_end']=25
            spec['secondary_diagnostic']=secondary_probe
            foam['settings']['ID_NX_FOAM_CHANGE_TYPE']='NONE'
            if secondary_probe=='foam-to-spray':
                foam['settings'].update({'ID_NX_FOAM_FOAM_ENABLE':True,'ID_NX_FOAM_SPRAY_ENABLE':False,
                    'ID_NX_FOAM_LAYER_FOAM_EMITTER':link('spray')})
            elif secondary_probe=='spray-unbounded':
                foam['settings'].update({'ID_NX_FOAM_LAYER_SPRAY_EMITTER':link('secondary'),
                    'ID_NX_FOAM_DIFFUSE_BOUNDS_TO_DOMAIN':False})
            else:
                # The routing control admits working Foam to either emitter,
                # but unbounded Spray creation remains empty. Test conversion
                # of actual surface-born Foam, not another emission multiplier.
                foam['settings'].update({'ID_NX_FOAM_FOAM_ENABLE':True,'ID_NX_FOAM_SPRAY_ENABLE':True,
                    'ID_NX_FOAM_CHANGE_TYPE':'AUTO','ID_NX_FOAM_CHANGE_TYPE_TIME':1,
                    'ID_NX_FOAM_DIFFUSE_BOUNDS_TO_DOMAIN':False,
                    'ID_NX_FOAM_BLEND_TIME':0,
                    'ID_NX_FOAM_LAYER_FOAM_COLOR':[1.,0.,0.],
                    'ID_NX_FOAM_LAYER_SPRAY_COLOR':[0.,1.,0.]})
            if secondary_transition:
                spec['secondary_transition']={'hold_frames':1,'blend_frames':0,
                    'foam_rgb':[1,0,0],'spray_rgb':[0,1,0],
                    'role':'Native class metadata; authored material never reads these colors',
                    'appearance':'unverified separated travelling detail; full tail'}
    return spec


def prepare(output, revision="qualification-r1", candidate="qualification", disturbance_strength=2., flow_viscosity=None, split_secondary=False, spray_probe=False, secondary_probe=None, secondary_transition=False, impact_layout=None, rolling_profile='baseline'):
    """Build only. Caller explicitly starts the managed job after inspection."""
    output = Path(output).resolve()
    repo = Path(__file__).resolve().parents[4]
    output.relative_to(repo / "output")
    if output.exists():
        raise FileExistsError("Use a fresh revision directory: " + str(output))
    nx.require_backend()
    if nx._ACTIVE:
        raise RuntimeError("Finish the active managed simulation first")
    output.mkdir(parents=True)
    (output/"generator.py").write_bytes(Path(__file__).read_bytes())
    spec = recipe(revision, candidate, disturbance_strength, flow_viscosity, split_secondary, spray_probe, secondary_probe, secondary_transition, impact_layout, rolling_profile)
    prior = bpy.context.scene.name
    build_spec = copy.deepcopy(spec)
    time_values = {}
    for entry in build_spec["objects"]:
        settings = entry["settings"]
        time_values[entry["name"]] = {key:settings.pop(key) for key in list(settings) if key in TIME_FIELDS}
    nx.build(build_spec)
    if spec.get('emitter_geometry'):
        shape = spec['emitter_geometry']
        source = bpy.data.objects[shape['object']]
        rx,rz = shape['radius_x'],shape['radius_z']
        rings,sectors = shape['rings'],shape['sectors']
        slope = math.tan(math.radians(shape['edge_normal_degrees']))
        vertices,faces = [(0.,0.,0.)],[]
        for ring in range(1,rings+1):
            radius = ring/rings
            for segment in range(sectors):
                angle = 2*math.pi*segment/sectors
                x,z = rx*radius*math.cos(angle),rz*radius*math.sin(angle)
                if shape['kind']=='unequal lobes with connected web':
                    u=x/rx
                    lobe=shape['web_fraction']+(1-shape['web_fraction'])*math.sin(math.pi*abs(u))**.8
                    z=z*lobe*(1+shape['lobe_asymmetry']*u)
                    slope_z=math.tan(math.radians(shape['vertical_normal_degrees']))
                    y=-.5*(slope*x*x/rx+slope_z*z*z/rz)
                    z+=.018*math.sin(math.pi*u)*radius
                    vertices.append((x,y,z))
                else:
                    vertices.append((x,-.5*slope*(x*x/rx+z*z/rz),z))
        for segment in range(sectors):
            following = (segment+1)%sectors
            faces.append((0,1+following,1+segment))
            for ring in range(1,rings):
                inner,outer = 1+(ring-1)*sectors,1+ring*sectors
                faces.append((inner+segment,inner+following,outer+following,outer+segment))
        if shape['kind']=='unequal lobes with connected web':
            # Fit the greatest permitted opening, not just its Basis pose.
            # Preserve width/rate; recompute depth so the fitted surface normals
            # still express the declared vertical divergence.
            fit_z=rz/(max(abs(v[2]) for v in vertices)*(1+shape['opening_amplitude']))
            vertices=[(x,-.5*(slope*x*x/rx+slope_z*(z*fit_z)**2/rz),z*fit_z) for x,y,z in vertices]
            shape['maximum_opening_fit_z']=fit_z
            shape['maximum_opening_height']=(max(v[2] for v in vertices)-min(v[2] for v in vertices))*(1+shape['opening_amplitude'])
        mesh = bpy.data.meshes.new(source.name+' convex aperture')
        if shape['kind']=='rolling oval normal field':
            vertices=[(x,rolling_aperture_depth(x,z,rx,rz,0.,shape['normal_profile']),z) for x,y,z in vertices]
        mesh.from_pydata(vertices,[],faces)
        mesh.update()
        if any(face.normal.y<=0 for face in mesh.polygons):
            raise RuntimeError('Aperture emission normals must face local +Y')
        source.data = mesh
        if shape['kind']=='rolling oval normal field':
            # Absolute source keys preserve the fixed oval boundary at every
            # emitted frame. NeXus samples the evaluated OBJECT/RATE surface.
            source.shape_key_add(name='Basis')
            keys=source.data.shape_keys;keys.use_relative=False
            for frame in range(spec['frame_start'],spec['frame_end']+1):
                phase=2*math.pi*(frame-1)/shape['normal_period_frames']
                key=source.shape_key_add(name='Normal field '+str(frame))
                key.interpolation='KEY_LINEAR'
                for vertex in key.data:
                    vertex.co.y=rolling_aperture_depth(vertex.co.x,vertex.co.z,rx,rz,phase,shape['normal_profile'])
                # Absolute keys use their native increasing key-frame values.
                keys.eval_time=key.frame
                keys.keyframe_insert('eval_time',frame=frame)
            from mathutils import Vector
            normals=[]
            basis=[tuple(v.co) for v in keys.key_blocks['Basis'].data]
            for key in list(keys.key_blocks)[1:34]:
                values=[tuple(v.co) for v in key.data]
                if any((v[0],v[2])!=(b[0],b[2]) for v,b in zip(values,basis)):
                    raise RuntimeError('Rolling source exceeds its fixed aperture')
                for face in faces:
                    a,b,c=(Vector(values[i]) for i in face[:3])
                    normal=(b-a).cross(c-a).normalized()
                    if normal.y<=0:
                        raise RuntimeError('Rolling source has a backward normal')
                    normals.append(normal.y)
            first,last=keys.key_blocks[1],keys.key_blocks[33]
            closure=max((a.co-b.co).length for a,b in zip(first.data,last.data))
            angle=math.degrees(math.acos(min(normals)))
            if closure>1e-6 or angle>35:
                raise RuntimeError('Rolling source violates closure or forward-angle bound')
            shape['normal_field_check']={'poses':33,'forward_facing':True,
                'projected_aperture_unchanged':True,'maximum_normal_angle_degrees':angle,
                'period_closure_max_distance':closure,'method':'Authored source-key polygon normals; not a solved-flow witness'}
        if shape['kind']=='unequal lobes with connected web':
            source.shape_key_add(name='Basis')
            opening=source.shape_key_add(name='Connected opening')
            for vertex in opening.data:
                vertex.co.z*=1+shape['opening_amplitude']
            for frame in range(spec['frame_start'],spec['frame_end']+1):
                phase=2*math.pi*(frame-1)/32
                opening.value=.5+.35*math.sin(phase)+.15*math.sin(3*phase+.4)
                opening.keyframe_insert('value',frame=frame)
        source.hide_render = True
        source['purge_source_only'] = True
    if spec.get('source_motion'):
        motion = spec['source_motion']
        source = bpy.data.objects[motion['object']]
        for frame in range(spec['frame_start'],spec['frame_end']+1):
            phase = 2*math.pi*(frame-1)/motion['period_frames']
            angles = list(motion['base_rotation'])
            angles[0] += sum(amplitude*math.sin(frequency*phase+offset)
                             for frequency,amplitude,offset in motion['pitch_terms'])
            angles[2] += sum(amplitude*math.sin(frequency*phase+offset)
                             for frequency,amplitude,offset in motion['yaw_terms'])
            source.rotation_euler = angles
            source.keyframe_insert(data_path='rotation_euler',frame=frame)
        bpy.context.scene.frame_set(spec['frame_start'])
    if spec.get('impact_source_motion'):
        motion=spec['impact_source_motion'];obj=bpy.data.objects[motion['object']]
        start,end=motion['frames']
        for frame in range(spec['frame_start'],spec['frame_end']+1):
            phase=max(0.,min(1.,(frame-start)/(end-start)))
            phase=phase*phase*(3-2*phase)
            obj.location.x=motion['x'][0]+phase*(motion['x'][1]-motion['x'][0])
            obj.keyframe_insert('location',index=0,frame=frame)
        bpy.context.scene.frame_set(spec['frame_start'])
    time_api = nx.module("libs.nexus_time")
    resolved_time_modes = {}
    for name, values in time_values.items():
        if not values:
            continue
        props = bpy.data.objects[name].nexus_modifier
        for key in values:
            time_api.set_prop_time_mode(props,key,"FRAMES")
        nx.assign(props,values)
        resolved_time_modes[name] = {key:{"mode":time_api.get_prop_time_mode(props,key),
                                         "value":getattr(props,key)} for key in values}
    nx.module("handlers.pipeline").sync_all_objects(bpy.context.scene)
    scene = bpy.context.scene
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 6
    material = bpy.data.materials.new("Purge wet ceramic " + revision)
    material.use_nodes = True
    bsdf = next(n for n in material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    dense_material = candidate.startswith(('impact','spine-','packet-'))
    bsdf.inputs["Base Color"].default_value = (.32,.43,.49,1) if dense_material else (.79,.87,.89,1)
    bsdf.inputs["Roughness"].default_value = .45 if dense_material else .29
    bsdf.inputs["IOR"].default_value = 1.38
    bsdf.inputs["Transmission Weight"].default_value = .06
    if candidate in ('spine-swept-dense','packet-swept-dense','spine-lobed-dense','spine-folded-dense','spine-rolling-dense'):
        # Explicit new presentation profile; retained grey-source comparisons
        # remain reproducible. This is not an opacity-only retry of the rod.
        bsdf.inputs["Base Color"].default_value = (.62,.68,.70,1)
        bsdf.inputs["Roughness"].default_value = .35
        bsdf.inputs["Transmission Weight"].default_value = .03
    mesher = bpy.data.objects["purge_"+revision+"_surface"]
    surfaces = []
    for mesh in mesher.children:
        if mesh.type == "MESH":
            mesh.data.materials.clear()
            mesh.data.materials.append(material)
            surfaces.append(mesh.name)
    secondary_material = material.copy()
    secondary_material.name = "Purge fine froth " + revision
    secondary_bsdf = next(n for n in secondary_material.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    secondary_bsdf.inputs["Roughness"].default_value = .42
    secondary_bsdf.inputs["Alpha"].default_value = .55
    secondary_roles=('secondary','spray') if split_secondary else ('secondary',)
    secondary_objects=[bpy.data.objects['purge_'+revision+'_'+role+'_PointCloud'] for role in secondary_roles]
    assigned = 0
    for secondary in secondary_objects:
        secondary.data.materials.clear()
        secondary.data.materials.append(secondary_material)
        local_assignments=0
        for modifier in secondary.modifiers:
            if modifier.type == 'NODES' and modifier.node_group:
                for node in modifier.node_group.nodes:
                    if node.bl_idname == 'GeometryNodeSetMaterial':
                        node.inputs['Material'].default_value = secondary_material
                        local_assignments += 1
        if local_assignments != 1:
            raise RuntimeError('Expected one material assignment per secondary output: '+secondary.name)
        assigned += local_assignments
    # This pilot's scale is explicitly provisional. Production must use the
    # supplied turret's measured opening; cached native anchors are not diameter.
    record = {"status":"unreviewed pilot", "candidate":candidate, "prior_scene":prior,
              "backend":nx.BACKEND, "source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "fps":60, "workers":6, "display_noise_seed":11011,
              "explicit_flow_viscosity":flow_viscosity,
              "determinism":{"source":"version-pinned recipe and immutable native cache",
                  "simulation_seed":"backend default; no primary birth RNG control qualified",
                  "fresh_bake_repeatability":"unverified; cache replay is a separate gate"},
              "flow_disturbance":{"turbulence_seed":11011,'strength':disturbance_strength,
                  'strength_unit':'native coefficient; no physical unit qualified',
                  'scale_and_frequency_unit':'percent; not metres or Hz',
                  'scope':'boxed transverse force on body and sheet; secondary group excluded',
                  'retained_segment_folding':candidate in ('spine-folded-dense','spine-rolling-dense')}
                  if candidate in ('spine-disturbed-dense','packet-disturbed-dense','spine-folded-dense','spine-rolling-dense') else None,
              "component_intent":("finite centered landing pulse" if candidate.startswith('impact') else
                  "short steady jet; native link loop still requires authored preparation" if candidate.startswith('spine-') else
                  "finite local packet; native three-frame loop/exit still requires authored preparation" if candidate.startswith('packet-') else
                  "combined jet candidate"),
              "sampling_comparison":{"baseline":"impact-r2","primary_rate_factor":DENSE_SAMPLES,
                  "primary_radius_factor":DENSE_SAMPLES**(-1/3),"volume_proxy_factor":1,
                  "limitation":"particle-radius volume proxy only; observed spread remains an acceptance gate"}
                  if candidate in ('impact-dense','impact-sheet-dense') else None,
              "cache_settings":{"ID_NX_CACHE_RECORD_DATA":"ID_NX_CACHE_RECORD_DATA_ALL"},
              "parameter_units":{"surface_tension":"percent, passed as 0..100",
                                 "friction":"percent, passed as 0..100",
                                 "viscosity":"native NeXus coefficient, not normalized",
                                 "foam_and_spray_emission":"relative multiplier; native default is1, not a percentage",
                                 "emission_angle":"radians"},
              "time_modes":resolved_time_modes,
              "materials":{"body":material.name,"secondary":secondary_material.name,
                           "secondary_set_material_nodes":assigned},
              "export_objects":surfaces+[obj.name for obj in secondary_objects],
              "diagnostic_objects":["purge_"+revision+"_"+role+"_PointCloud"
                                    for role in ('body','sheet',*secondary_roles)],
              "tail_contract":"Body, sheet and secondary must each empty; lifetime inheritance remains a measured gate",
              "nozzle_measurement": {
                  "source":"output/meshy/geothermal/purge-replacement/source-r1/front-x.png",
                  "aperture_pixels":[297,180,343,211], "orthographic_scale":2.55,
                  "resolution":640, "fit":1.77, "width":.3244078125,
                  "projected_height":.21862265625,
                  "limits":"thresholded dark opening; lip depth and oblique native contact remain unverified"},
              "roles":{"body":"primary connected APIC liquid", "sheet":"limited film support",
                       "secondary":"foam and spray only", "floor":"collision only"},
              "declared_empty_frames":[1], "recipe":spec}
    if split_secondary:
        record['roles'].update(secondary='explicit native Foam output',spray='explicit native Spray output')
        record['secondary_routing']={'split':True,'appearance':'unverified diagnostic',
            'reference':'https://docs.insydium.ltd/blender/nxFoam/#output-2'}
    if secondary_probe:
        record.update(status='diagnostic only; not an art source',
            component_intent='Native secondary admission, creation or class conversion isolation: '+secondary_probe,
            tail_contract='Truncated25-frame control; no disappearance or appearance claim')
        record['roles'].update(secondary='Overall secondary output; Spray target in unbounded control',
            spray='Per-class destination; receives Foam in routing control')
        if secondary_probe=='foam-auto':
            record['roles'].update(secondary='Foam creation destination; red birth-class diagnostic',
                spray='Spray creation destination; green class diagnostic')
            record['secondary_routing']['conversion_witness']='RGB/radius and ID continuity; destination alone does not prove class after conversion'
    if secondary_transition:
        record['secondary_transition']=spec['secondary_transition']
        record['roles'].update(secondary='Foam-born particles; red/green tracks later native class',
            spray='Direct Spray creation destination; may remain empty')
    if candidate.startswith('flow-probe-'):
        record.update(status='diagnostic only; not an art source',
            component_intent='14-degree birth-divergence isolation; no turbulence or secondary generation',
            tail_contract='Truncated 48-frame diagnostic; no complete-disappearance claim')
        record['roles'].update(body='primary ballistic particles' if candidate.endswith('-free') else 'primary APIC particles',
                               sheet='disabled',secondary='disabled')
    if candidate=='spine-rolling-dense':
        # Export only the ordinary animated source mesh. A clean Blender process
        # can verify evaluated keys/normals before any native solve is admitted.
        original=bpy.data.objects[spec['emitter_geometry']['object']]
        review_scene=bpy.data.scenes.new('Purge aperture preflight '+revision)
        review_scene.frame_start,review_scene.frame_end=1,33
        review_scene.render.fps=60
        review_scene.render.threads_mode,review_scene.render.threads='FIXED',6
        review_obj=original.copy();review_obj.data=original.data.copy()
        review_obj.name='Purge aperture witness '+revision
        review_scene.collection.objects.link(review_obj)
        aperture_path=output/'aperture-source.blend'
        bpy.data.libraries.write(str(aperture_path),{review_scene},path_remap='RELATIVE_ALL',compress=True)
        record['aperture_preflight']={'path':str(aperture_path),
            'sha256':hashlib.sha256(aperture_path.read_bytes()).hexdigest(),
            'object':review_obj.name,'source_frames':list(range(1,34)) if rolling_profile=='bounded' else [1,9,17,25,33],
            'status':'unverified clean evaluation; bake requires aperture-verification.json'}
        bpy.data.scenes.remove(review_scene)
        bpy.data.objects.remove(review_obj,do_unlink=True)
    (output/"recipe.json").write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
    nx.save_scene(str(output/"source.blend"))
    return {"output":str(output),"scene":scene.name,"next_job":str(output/"cache")}


def bake(output, memory_policy='reserved'):
    """Record all declared channels and original-bake component witnesses."""
    output = Path(output).resolve()
    record = json.loads((output/'recipe.json').read_text())
    if record.get('aperture_preflight'):
        checked=json.loads((output/'aperture-verification.json').read_text())
        if (checked.get('passed') is not True or checked.get('neXus_loaded') is not False
                or checked.get('recipe_sha256')!=hashlib.sha256((output/'recipe.json').read_bytes()).hexdigest()
                or checked.get('source_sha256')!=record['aperture_preflight']['sha256']):
            raise ValueError('Rolling source needs exact clean evaluated-aperture verification before baking')
    bpy.context.window.scene = bpy.data.scenes[record['recipe']['name']]
    end = record['recipe']['frame_end']
    witness = {'objects':[entry['name'] for entry in record['recipe']['objects']
                          if entry['type'] in {'NX_EMITTER','NX_MESHER'}],
               'frames':list(range(2,end+1)) if (record['recipe'].get('secondary_diagnostic')
                                                or record['recipe'].get('secondary_transition')) else
                        sorted({f for f in (2,16,32,60,92,108,124,140,end) if f<=end})}
    return nx.start(str(output/'cache'),cache=True,cache_settings=record['cache_settings'],
                    witness=witness,timeout=900,memory_policy=memory_policy)


@contextmanager
def cached_playback(output):
    """Isolate this qualified APIC/foam/sheeter recipe from live regeneration.

    Heavy-r3's complete native totals agree with the bake only when these three
    generators are disabled. Enabled cached emitters/mesher remain authoritative.
    A declared turbulence experiment also disables its owned force and requires
    a fresh original-bake witness comparison. This is not a general NeXus-family
    policy or original-bake geometry proof by itself.
    """
    output = Path(output).resolve()
    record = json.loads((output/'recipe.json').read_text())
    job = json.loads((output/'cache/job.json').read_text())
    if nx._ACTIVE or job['state'] != 'complete' or job['backend'] != nx.BACKEND:
        raise RuntimeError('Use an idle, complete cache for the qualified backend')
    scene = bpy.data.scenes[record['recipe']['name']]
    prior = bpy.context.window.scene
    expected_range = (record['recipe']['frame_start'],record['recipe']['frame_end'])
    if (scene.frame_start,scene.frame_end) != expected_range:
        raise RuntimeError('Candidate scene range changed after recording')
    if (scene.render.fps,scene.render.fps_base) != (record['fps'],1):
        raise RuntimeError('Candidate source timing changed after recording')
    if any(o.get('nexus_modifier_type') == 'NX_CACHE' and o.nexus_modifier.enabled
           and o.nexus_modifier.ID_NX_CACHE_MODE == 'ID_NX_CACHE_MODE_RECORD' for o in scene.objects):
        raise RuntimeError('Playback must not run beside an active Record cache')
    expected = {entry['name'] for entry in record['recipe']['objects']
                if entry['type'] in {'NX_EMITTER','NX_MESHER'}}
    caches = [o for o in scene.objects if o.get('nexus_modifier_type') == 'NX_CACHE'
              and o.nexus_modifier.enabled
              and o.nexus_modifier.ID_NX_CACHE_MODE == 'ID_NX_CACHE_MODE_PLAYBACK'
              and Path(bpy.path.abspath(o.nexus_modifier.ID_NX_CACHE_DIRECTORY)).resolve()
                  == (output/'cache/cache').resolve()]
    if len(caches) != 1:
        raise RuntimeError('Expected the exact complete candidate playback cache')
    props = caches[0].nexus_modifier
    if (props.ID_NX_CACHE_RETIMING != 'ID_NX_CACHE_RETIMING_DISABLED'
            or props.ID_NX_CACHE_OFFSET != 0 or props.ID_NX_CACHE_TIME_SCALE != 100
            or not props.ID_NX_CACHE_AUTO):
        raise RuntimeError('Candidate playback requires its unretimed automatic frame mapping')
    sources = {s.obj.name for s in caches[0].nexus_modifier.cache_sources
               if s.obj and s.enabled and s.obj.nexus_modifier.is_cached_full}
    if not expected <= sources:
        raise RuntimeError('Every declared emitter and surface needs enabled complete playback')
    from nexus_common import verify_inventory
    errors = verify_inventory(output/'cache/cache',job['cache_inventory'])
    if errors:
        raise RuntimeError('Cache custody changed: '+str(errors))
    live_types = {'NX_FLUIDS','NX_FOAM','NX_SHEETER','NX_TURBULENCE'}
    expected_live = {entry['name']:entry['type'] for entry in record['recipe']['objects']
                     if entry['type'] in live_types}
    actual_live = {o.name:o.get('nexus_modifier_type') for o in scene.objects
                   if o.get('nexus_modifier_type') in live_types}
    if actual_live != expected_live or not {'NX_FLUIDS','NX_FOAM','NX_SHEETER'} <= set(actual_live.values()):
        raise RuntimeError('Playback requires exactly the owned purge generators and declared optional turbulence')
    # A cached force must not disturb already-recorded particles on replay.
    # A force-bearing candidate needs its own original-bake witness comparison;
    # the older three-generator qualification does not approve that combination.
    flags = {name:scene.objects[name].nexus_modifier.enabled for name in actual_live}
    handler = nx.module('handlers.pipeline')
    try:
        bpy.context.window.scene = scene
        for name in flags:
            bpy.data.objects[name].nexus_modifier.enabled = False
        handler.sync_all_objects(scene)
        yield scene
    finally:
        for name,value in flags.items():
            bpy.data.objects[name].nexus_modifier.enabled = value
        handler.sync_all_objects(scene)
        bpy.context.window.scene = prior


def inspect_cache(output, frames, receipt_name='cache-inspection-qualified.json', flow_statistics=False,
                  memory_policy='reserved'):
    """Inspect through the qualified, restoring cache-playback context."""
    with cached_playback(output) as scene:
        lease = nx.ResourceLease(scene, memory_policy=memory_policy)
        try:
            return _inspect_cache(output, frames, receipt_name, flow_statistics)
        finally:
            lease.close()


def _inspect_cache(output, frames, receipt_name, flow_statistics=False):
    """Record source-population/tail and landed bounds; not visual radius approval."""
    import numpy as np
    output = Path(output).resolve()
    receipt = output/receipt_name
    if receipt.parent != output or receipt.exists():
        raise ValueError('Use a fresh inspection receipt within the candidate directory')
    record = json.loads((output/"recipe.json").read_text())
    job = json.loads((output/"cache/job.json").read_text())
    if nx._ACTIVE or job["state"] != "complete":
        raise RuntimeError("Inspect only a completed, idle cache")
    scene = bpy.data.scenes[record["recipe"]["name"]]
    bpy.context.window.scene = scene
    handler = nx.module("handlers.pipeline")
    handler.reset_pipeline(scene)
    evaluated = nx.module("libs.nexus_time").scene_reset_frame(scene)-1
    rows = []
    for frame in frames:
        if frame <= evaluated:
            raise ValueError("Inspection frames must be strictly increasing")
        # Secondary generators also need intervening playback steps; jumping to a
        # later pose can leave stale secondary state in this beta backend.
        for step in range(evaluated+1,frame+1):
            scene.frame_set(step)
            if not handler.ensure_pipeline_ready_for_cpu_read(scene,bpy.context):
                raise RuntimeError("Native cache was not ready for inspection")
        evaluated = frame
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        native = nx.module('libs.theron')
        row = {"frame":frame,"native_particles":native.get_particle_count(handler.get_pipeline(scene)),"components":{}}
        for name in record["diagnostic_objects"]:
            obj = bpy.data.objects[name].evaluated_get(graph)
            geometry = obj.evaluated_geometry()
            points = geometry.pointcloud
            count = len(points.points) if points else 0
            from nexus_transfer import attributes
            entry = {"points":count,"attributes":attributes(points) if points else {}}
            if count:
                positions = np.empty(count*3,dtype=np.float32)
                points.attributes['position'].data.foreach_get('vector',positions)
                matrix = np.array(obj.matrix_world)
                positions = positions.reshape((-1,3)) @ matrix[:3,:3].T + matrix[:3,3]
                entry['finite'] = bool(np.isfinite(positions).all())
                entry['bounds'] = [positions.min(axis=0).tolist(),positions.max(axis=0).tolist()]
                if flow_statistics:
                    required = ('nx_id','nx_group','nx_mass','nx_velocity','nx_time','radius')
                    if any(key not in points.attributes for key in required):
                        raise RuntimeError('Flow diagnostics require IDs, groups, mass, velocity and radii')
                    def scalar(key, dtype=float):
                        values = np.empty(count,dtype=dtype)
                        points.attributes[key].data.foreach_get('value',values)
                        return values
                    ids = scalar('nx_id',np.int32)
                    groups = scalar('nx_group',np.int32)
                    mass = scalar('nx_mass')
                    radius = scalar('radius')
                    age = scalar('nx_time')
                    velocity = np.empty(count*3,dtype=np.float32)
                    points.attributes['nx_velocity'].data.foreach_get('vector',velocity)
                    velocity = velocity.reshape((-1,3))@matrix[:3,:3].T
                    values,numbers = np.unique(groups,return_counts=True)
                    entry['group_populations'] = {str(int(k)):int(v) for k,v in zip(values,numbers)}
                    entry['mass_range'] = [float(mass.min()),float(mass.max())]
                    entry['radius_range'] = [float(radius.min()),float(radius.max())]
                    entry['native_age_range'] = [float(age.min()),float(age.max())]
                    emitter = scene.objects[record['recipe']['objects'][0]['name']]
                    forward = np.asarray(emitter.matrix_world.to_3x3().col[1],dtype=float)
                    forward /= np.linalg.norm(forward)
                    origin = np.asarray(emitter.matrix_world.translation,dtype=float)
                    distances = (positions-origin)@forward
                    speeds = np.linalg.norm(velocity,axis=1)
                    angles = np.degrees(np.arccos(np.clip((velocity@forward)/np.maximum(speeds,1e-12),-1,1)))
                    entry['emission_distance_bands'] = []
                    for low,high in ((0.,.05),(.05,.3),(.3,1.),(1.,2.),(2.,4.)):
                        selected = (distances>=low)&(distances<high)&(speeds>1e-6)
                        band = {'distance':[low,high],'count':int(selected.sum())}
                        if selected.any():
                            band.update(angle_p05_p50_p95_degrees=np.quantile(angles[selected],[.05,.5,.95]).tolist(),
                                x_p05_p95=np.quantile(positions[selected,0],[.05,.95]).tolist(),
                                native_age_range=[float(age[selected].min()),float(age[selected].max())])
                        entry['emission_distance_bands'].append(band)
                    # Same world-Y bands for the unforced and boxed candidates.
                    # This describes cached baked states, not live force execution.
                    entry['flow_bands'] = []
                    for label,low,high in (('upstream',0.,2.6),('disturbance',2.6,4.1),('downstream',4.1,8.)):
                        indices = np.flatnonzero((positions[:,1]>=low)&(positions[:,1]<high))
                        indices = indices[np.argsort(ids[indices],kind='stable')]
                        band = {'name':label,'world_y':[low,high],'count':len(indices)}
                        if len(indices):
                            x = positions[indices,0]
                            band.update(x_median=float(np.median(x)),x_p05_p95=np.quantile(x,[.05,.95]).tolist(),
                                transverse_velocity_mean=float(velocity[indices,0].mean()),
                                transverse_velocity_std=float(velocity[indices,0].std()),
                                position_sha256=hashlib.sha256(positions[indices].tobytes()).hexdigest(),
                                velocity_sha256=hashlib.sha256(velocity[indices].tobytes()).hexdigest(),
                                ids_sha256=hashlib.sha256(ids[indices].tobytes()).hexdigest())
                        entry['flow_bands'].append(band)
                landed = positions[positions[:,2] <= .5,:2]
                entry['landed_points'] = len(landed)
                if len(landed):
                    center = np.median(landed,axis=0)
                    entry['landed_median'] = center.tolist()
                    entry['landed_radius_p90'] = float(np.quantile(np.linalg.norm(landed-center,axis=1),.9))
            row['components'][name] = entry
        if sum(c['points'] for c in row['components'].values()) != row['native_particles']:
            raise RuntimeError('Published point populations do not match the native emitters')
        rows.append(row)
    result = {"candidate":record['candidate'],"rows":rows,
              'flow_statistics':flow_statistics,
              'flow_boundary':'Cached-state spatial/group diagnostics; native original-bake witness parity remains separate',
              "boundary":"Particle diagnostics only; final gameplay radius requires rendered native footprint review"}
    receipt.write_text(json.dumps(result,indent=2)+'\n')
    return result
