"""Read immutable native VDB fields and the preset compositor without rendering."""
from pathlib import Path
import argparse
import hashlib
import json
import sys

import bpy
import numpy as np
import openvdb


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect(source,output,preset):
    bundle=json.loads((source/'components.json').read_text())
    component=source/bundle['components']['volumes']['file']
    manifest=json.loads((source/bundle['components']['volumes']['manifest']).read_text())
    initial=sha(component)
    assert initial==bundle['components']['volumes']['sha256']
    expected={pose['source_frame']:pose['objects'][0]['volume_sha256'] for pose in manifest['poses']}
    bpy.ops.wm.open_mainfile(filepath=str(component))
    records=[]
    for obj in sorted((o for o in bpy.data.objects if o.type=='VOLUME'),key=lambda o:o['nexus_source_frame']):
        frame=obj['nexus_source_frame'];path=Path(bpy.path.abspath(obj.data.filepath)).resolve()
        assert sha(path)==expected[frame]
        grids={grid.name:grid for grid in openvdb.readAll(str(path))[0]}
        low,high=grids['density'].evalActiveVoxelBoundingBox()
        shape=tuple(int(b-a+1) for a,b in zip(low,high))
        assert all(0<n<1024 for n in shape)
        arrays={}
        for name in ['density','temperature','fuel']:
            if name not in grids:continue
            array=np.zeros(shape,dtype=np.float32);grids[name].copyToArray(array,ijk=low)
            arrays[name]=array
        density=arrays['density'];mask=density>max(float(density.max())*.001,1e-8)
        temperature=arrays['temperature'][mask];weight=density[mask]
        total=float(weight.sum())
        records.append({'frame':frame,'vdb_sha256':expected[frame],'lightgroup':getattr(obj,'lightgroup',None),'bounds':[list(low),list(high)],
            'active_ranges':{name:list(grid.evalMinMax()) for name,grid in grids.items()},
            'density_mass':total,'occupied_temperature_percentiles':np.percentile(temperature,[0,25,50,75,90,95,99,100]).tolist(),
            'hot_density_percentiles':{str(t):np.percentile(density[arrays['temperature']>=t],[0,25,50,75,100]).tolist()
                if np.any(arrays['temperature']>=t) else [] for t in [1800,2000,2200]},
            'density_mass_above_temperature':{str(t):float(weight[temperature>=t].sum())/total for t in [700,1200,1600,1700,1800,2000,2200,2400]}})
    assert len(records)==len(manifest['poses']) and sha(component)==initial
    bpy.ops.wm.open_mainfile(filepath=str(preset))
    trees={}
    for scene in bpy.data.scenes:
        tree=getattr(scene,'compositing_node_group',None) or getattr(scene,'node_tree',None)
        if tree:trees[tree.name]=tree
    for tree in bpy.data.node_groups:
        if tree.bl_idname=='CompositorNodeTree':trees[tree.name]=tree
    graph={name:{'nodes':[{'name':node.name,'type':node.bl_idname,'group':node.node_tree.name if node.type=='GROUP' else None,
        'layer':getattr(node,'layer',None)} for node in tree.nodes],
        'links':[{'from':[link.from_node.name,link.from_socket.name],'to':[link.to_node.name,link.to_socket.name]} for link in tree.links]}
        for name,tree in trees.items()}
    lightgroups={'worlds':{world.name:getattr(world,'lightgroup',None) for world in bpy.data.worlds},
        'layers':{scene.name:{layer.name:[group.name for group in layer.lightgroups] for layer in scene.view_layers} for scene in bpy.data.scenes},
        'object_property':bpy.types.Object.bl_rna.properties['lightgroup'].description}
    result={'source':str(source),'source_sha256':initial,'source_unchanged':True,'source_saved':False,
        'native_fields_modified':False,'rendered':False,'frames':records,'preset':str(preset),
        'preset_sha256':sha(preset),'compositor':graph,'lightgroups':lightgroups}
    output.parent.mkdir(parents=True,exist_ok=True);output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'output':str(output),'frames':len(records),
        'temperature_extrema':[min(r['active_ranges']['temperature'][0] for r in records),max(r['active_ranges']['temperature'][1] for r in records)],
        'first_frame':records[0],'compositor_groups':list(graph),'lightgroups':lightgroups}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['source','output','preset']:parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    inspect(args.source.resolve(),args.output.resolve(),args.preset.resolve())
