"""Make a stronger, ground-anchored pulse from the exact retained organ scenes.

Plan mode is host-only. Preparation changes the existing pressure shape key,
keeps rest geometry/materials/UVs and the 32-frame driver, and writes a fresh
derivative. No raw source, shipping asset, or unit animation is overwritten.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
PROFILES={
    'root':{'radial':0.14,'lift':0.16,'falloff':1.35},
    'node':{'radial':0.18,'lift':0.18,'falloff':1.35},
    'siphon':{'radial':0.13,'lift':0.14,'falloff':1.50},
    'brood-loom':{'radial':0.12,'lift':0.10,'falloff':1.50},
    'furnace':{'radial':0.12,'lift':0.12,'falloff':1.50},
}
DRIVER='0.5-0.5*cos(2*pi*((frame-1)%32)/32)'

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def plan():
    declaration=HERE/'bloom-assets.json'
    assets=json.loads(declaration.read_text())['organs']
    assert {row['name'] for row in assets}==set(PROFILES)
    rows=[]
    for asset in assets:
        manifest=ROOT/asset['render']/'factorio-preset-render-manifest.json'
        rendered=json.loads(manifest.read_text())
        source=Path(rendered['source']);metadata=source.with_suffix('.json')
        prepared=json.loads(metadata.read_text())
        assert digest(source)==rendered['geothermal_source_sha256'], 'Retained prepared scene changed'
        assert rendered['animation_frames']==32 and rendered['directions']==1
        assert prepared['asset']==asset['name'] and prepared['animation_frames']==32
        assert prepared['height']>0 and len(set(prepared['footprint']))==1
        rows.append({'name':asset['name'],'source':str(source),'source_sha256':digest(source),
            'metadata':str(metadata),'metadata_sha256':digest(metadata),
            'prior_manifest':str(manifest),'prior_manifest_sha256':digest(manifest),
            'profile':PROFILES[asset['name']],'height':prepared['height'],'footprint':prepared['footprint'],
            'initial_angle':rendered['initial_angle'],'ortho_scale':rendered['ortho_scale'],
            'animation_speed':asset['animation_speed'],'passes':rendered['passes']})
    return {'schema':1,'rows':rows,'generator_sha256':digest(__file__),
        'declaration_sha256':digest(declaration),'motion_frames':32,'directions':1,
        'quality':'final','gpu_backend':'CUDA','cpu_threads':14,'cpu_reserve_percent':12.5,'parallel_jobs':1,
        'scope':'Stronger organ pressure displacement only; retained timing and rest geometry. Final/native motion review required.'}

def displaced(position,height,footprint,profile):
    x,y,z=position
    # A narrow true-contact band stays exactly fixed. Smooth ramp avoids a
    # displacement kink above the contact; the same field seats glow overlays.
    t=min(1.0,max(0.0,(z-0.03)/max(0.12,height*0.35-0.03)))
    ground=t*t*(3-2*t)
    chamber=math.exp(-profile['falloff']*(x*x+y*y)/(footprint*0.5)**2)
    weight=ground*chamber
    return (x*(1+profile['radial']*weight),y*(1+profile['radial']*weight),
            z+height*profile['lift']*weight)

def prepare(spec,name,output):
    import bpy
    from mathutils import Matrix
    assert spec['generator_sha256']==digest(__file__), 'Generator changed since plan'
    row=next(row for row in spec['rows'] if row['name']==name)
    assert row['profile']==PROFILES[name]
    for key in ('source','metadata','prior_manifest'):
        assert digest(row[key])==row[key+'_sha256'], key+' changed since plan'
    output=output.resolve()
    assert output.is_relative_to(ROOT/'output/meshy') and output.suffix=='.blend'
    assert not output.exists() and not output.with_suffix('.json').exists()
    bpy.ops.wm.open_mainfile(filepath=row['source'])
    bpy.context.preferences.filepaths.save_version=0
    objects=[obj for obj in bpy.context.scene.objects if obj.type=='MESH' and obj.name.startswith('geo_')]
    assert objects and any(obj.name.startswith('geo_organic_'+name) for obj in objects)
    records=[]
    for obj in objects:
        assert obj.matrix_world==Matrix.Identity(4), 'Review transformed prepared mesh before deformation'
        keys=obj.data.shape_keys
        assert keys and set(keys.key_blocks.keys())=={'Rest','Pressure chamber'}
        drivers=list(keys.animation_data.drivers)
        assert len(drivers)==1 and drivers[0].driver.expression==DRIVER
        assert not drivers[0].driver.variables and drivers[0].driver.type=='SCRIPTED'
        rest=keys.key_blocks['Rest'];pressure=keys.key_blocks['Pressure chamber']
        assert pressure.relative_key==rest
        base_before=[tuple(vertex.co) for vertex in rest.data]
        old_peak=[0.0,0.0,0.0];new_peak=[0.0,0.0,0.0];contacts=0
        for original,target in zip(rest.data,pressure.data):
            p=tuple(original.co)
            old_peak=[max(old_peak[i],abs(target.co[i]-p[i])) for i in range(3)]
            q=displaced(p,row['height'],row['footprint'][0],row['profile'])
            assert all(math.isfinite(v) for v in q) and q[2]>=p[2]
            if p[2]<=0.03:
                assert q==p;contacts+=1
            target.co=q
            new_peak=[max(new_peak[i],abs(target.co[i]-p[i])) for i in range(3)]
        assert base_before==[tuple(vertex.co) for vertex in rest.data], 'Rest geometry changed'
        assert new_peak[2]<=row['height']*row['profile']['lift']+1e-5
        records.append({'object':obj.name,'vertices':len(rest.data),'ground_contacts_fixed':contacts,
            'old_peak_xyz':old_peak,'new_peak_xyz':new_peak,'rest_geometry_unchanged':True,
            'materials':[material.name if material else None for material in obj.data.materials]})
    assert max(r['new_peak_xyz'][2] for r in records)>max(r['old_peak_xyz'][2] for r in records)*1.5
    scene=bpy.context.scene
    scene.frame_start=1;scene.frame_end=32;scene.frame_set(1)
    output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    report={'schema':1,'asset':name,'input':row,'output':str(output),'output_sha256':digest(output),
        'generator_sha256':digest(__file__),'objects':records,'animation_frames':32,
        'animation_speed':row['animation_speed'],'driver':DRIVER,
        'scope':'Only existing Pressure chamber key coordinates changed. Rest mesh, material assignments, UVs and 32-frame phase preserved. Render/native acceptance pending.'}
    output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'asset':name,'output':str(output),'sha256':report['output_sha256'],'objects':len(records)}))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan',action='store_true')
    parser.add_argument('--spec',type=Path)
    parser.add_argument('--asset',choices=tuple(PROFILES))
    parser.add_argument('--output',type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else None)
    if args.plan:
        result=plan()
        if args.output:
            path=args.output.resolve()
            assert path.is_relative_to(ROOT/'output') and not path.exists()
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps(result,indent=2)+'\n')
        print(json.dumps(result,indent=2));return
    assert args.spec and args.asset and args.output
    prepare(json.loads(args.spec.read_text()),args.asset,args.output)

if __name__=='__main__':main()
