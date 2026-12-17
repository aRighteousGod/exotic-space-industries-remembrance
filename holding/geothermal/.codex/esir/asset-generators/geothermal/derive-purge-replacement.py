"""Cut the supplied textured mesh at its bearing, retaining the authored model.

The source inspection is immutable. Every measurement is explicit in the fit
specification; no legacy height compression, recoloring or synthetic head is used.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import model_parts as parts

digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()


def partition(original, name, plane, upper):
    bm = bmesh.new(); bm.from_mesh(original.data)
    cut = bmesh.ops.bisect_plane(bm, geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
        dist=1e-7, plane_co=(0,0,plane), plane_no=(0,0,1),
        clear_inner=upper, clear_outer=not upper)
    cut_edges = [edge for edge in cut['geom_cut'] if isinstance(edge, bmesh.types.BMEdge) and edge.is_boundary]
    # The seam can have multiple UV islands. Close each newly exposed boundary,
    # without changing UV coordinates/materials on any retained source face.
    filled = bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)['faces'] if cut_edges else []
    for face in filled:
        face.material_index = len(original.data.materials)
        face.smooth = False
    bm.normal_update()
    mesh = bpy.data.meshes.new(name); bm.to_mesh(mesh); bm.free()
    for mat in original.data.materials: mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh); bpy.context.scene.collection.objects.link(obj)
    return obj, {'vertices': len(mesh.vertices), 'faces': len(mesh.polygons), 'cut_edges': len(cut_edges), 'cap_faces': len(filled)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inspection',type=Path,required=True)
    parser.add_argument('--spec',type=Path,default=HERE/'purge-replacement-fit.json')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source=args.inspection.resolve(); output=args.output.resolve(); spec_path=args.spec.resolve()
    assert output.is_relative_to(ROOT/'output/meshy/geothermal/purge-replacement')
    output.mkdir(parents=True,exist_ok=False)
    spec=json.loads(spec_path.read_text()); inspection=json.loads((source/'inspection.json').read_text())
    assert digest(source/'source.glb')==spec['source_sha256']==inspection['source_sha256']
    # Consume the verified GLB directly. The inspection BLEND is evidence only;
    # an edited intermediate must never masquerade as preserved source geometry.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.import_scene.gltf(filepath=str(source/'source.glb'))
    originals=[obj for obj in bpy.data.objects if obj.type=='MESH']
    assert len(originals)==1, 'A new source structure needs a reviewed partition specification'
    original=originals[0]
    original.data.transform(original.matrix_world);original.matrix_world=Matrix.Identity(4);original.parent=None
    assert len(original.data.vertices)==inspection['meshes'][0]['vertices']
    assert len(original.data.polygons)==inspection['meshes'][0]['faces']
    base,base_record=partition(original,'geo_fixed_authored_chassis',spec['bearing_cut_z'],False)
    head,head_record=partition(original,'geo_motion_authored_head',spec['bearing_cut_z'],True)
    cap=parts.material('Replacement hidden bearing cut',(.065,.07,.065),.65,.6)
    for obj in (base,head):obj.data.materials.append(cap)
    bpy.data.objects.remove(original,do_unlink=True)
    scale=spec['uniform_scale']; yaw=Matrix.Rotation(math.pi/2,4,'Z')
    ground=spec['ground_z']; center=Vector((*spec['foundation_center_xy'],ground))
    bearing=Vector((*spec['bearing_center_xy'],ground))
    foundation_offset=Vector(spec['foundation_offset_local'])
    for obj,origin in ((base,center),(head,bearing)):
        for vertex in obj.data.vertices:
            vertex.co=(yaw@(vertex.co-origin))*scale+(foundation_offset if obj==base else Vector((0,0,0)))
        obj['geo_review_role']='structural' if obj==base else 'rotating assembly'
        obj['geo_review_support']='Original bearing contact; partition caps at identical plane'
    pivot=(yaw@(bearing-center))*scale+foundation_offset
    nozzle=(yaw@(Vector(spec['nozzle_center'])-bearing))*scale
    seam=(spec['bearing_cut_z']-ground)*scale
    # UV seams make the diagnostic cut edges non-manifold as a BMesh loop.
    # Explicit overlapping bearing plates close the cut without welding source
    # UVs, and support rotation of the slightly oval authored turntable.
    for name,xy,z in [('fixed_bearing_closure',pivot,seam-.003),
                       ('motion_bearing_closure',Vector((0,0,0)),seam+.003)]:
        closure=parts.cylinder(name,(xy.x,xy.y,z-.004),(xy.x,xy.y,z+.004),.492*scale,cap)
        closure['geo_review_role']='hidden cut closure'
        closure['geo_review_support']='Overlapping bearing plate; no UV weld or exposed cut face'
    facings=list(spec['native_connections'])
    connections={}; shifts={}; muzzle_centers={}
    for index,name in enumerate(facings):
        rotation=Matrix.Rotation(-index*math.pi/4,4,'Z')
        shifted=rotation@pivot
        shifts[name]=[shifted.x,-shifted.y/math.sqrt(2)]
        muzzle_centers[name]=[shifted.x,-(shifted.y+nozzle.z)/math.sqrt(2)]
        connections[name]=[]
        for port,(position,direction) in enumerate(spec['native_connections'][name]):
            boundary=[position[i]+.5*direction[i] for i in range(2)]
            # Metadata only: the user selected vanilla covers, with no added
            # pipe, collar or manifold geometry in the model or body atlas.
            connections[name].append({'fluidbox':1,'connection':port+1,'position':position,'direction':direction,
                'boundary':boundary,'art_owner':'native conditional vanilla pipe covers'})
    # Optional overlay sits on existing yellow paint. It is excluded from body
    # and shadow passes by the renderer, so omitting its catalogue layer exposes
    # exactly the authored surface. Review may omit this layer entirely.
    trim=parts.material('Replacement optional neutral trim',(.70,.70,.70),.35,.65)
    ring=parts.ring('motion_force_trim',(0,0,(.162-ground)*scale),.415*scale,.012*scale,trim)
    ring['geo_ownership_mask']=True;ring['geo_optional_overlay']=True
    ring['geo_review_role']='optional ownership surface overlay'
    ring['geo_review_support']='Narrow seated band on authored turntable paint; native appearance pending'
    for obj in bpy.data.objects:
        if obj.type=='MESH':obj.data.update()
    bpy.ops.file.pack_all()
    target=output/'prepared.blend';bpy.ops.wm.save_as_mainfile(filepath=str(target))
    record={'schema':1,'source_sha256':spec['source_sha256'],'source_inspection_sha256':digest(source/'inspection.json'),
        'spec_sha256':digest(spec_path),'generator_sha256':digest(Path(__file__)),
        'spec':spec,
        'prepared_sha256':digest(target),'uniform_scale':scale,'partition':{'base':base_record,'head':head_record},
        'consumed_input':'Verified immutable source.glb; imported.blend is inspection evidence only',
        'source_materials_preserved':True,'source_uvs_preserved':True,'bearing_pivot':list(pivot),
        'cut_closure':'Two overlapping circular bearing plates preserve source UV seams',
        'connector_policy':'Vanilla pipe covers only; no generated connector geometry',
        'inlet_layout':spec['inlet_layout'],
        'foundation_offset_local':list(foundation_offset),
        'nozzle_center_relative_bearing':list(nozzle),'nozzle_lip_extent_source':spec['nozzle_lip_extent'],
        'direction_count':64,'head_shifts':shifts,'muzzle':{'center':muzzle_centers,'length':nozzle.y},
        'connections':connections,'motion':None,'mask':'optional; never replaces original paint',
        'geometry_verdict':'unverified','native_alignment':'unverified'}
    (output/'prepared.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps({'output':str(output),'base':base_record,'head':head_record,'muzzle':record['muzzle']}))


if __name__=='__main__': main()
