"""Reverse complete centered cells into Factorio's native source-facing basis.

Every encoded RGBA byte is retained. Rotating each cell180degrees and negating its
shift makes a native northbound impact reproduce the accepted centered placement.
Other bearings then rotate the original bottom toward the firing cannon.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
from png_frames import read_frame,write_frame

sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
bound=lambda path:{'path':str(path.resolve().relative_to(ROOT)),'sha256':sha(path)}


def reverse(pixels,part):
    width,height=part['width'],part['height']
    assert part['columns']==8 and pixels.shape[:2]==(height*4,width*8)
    result=np.empty_like(pixels)
    for index in range(32):
        x,y=index%8,index//8
        result[y*height:(y+1)*height,x*width:(x+1)*width]=pixels[
            y*height:(y+1)*height,x*width:(x+1)*width][::-1,::-1]
    assert np.array_equal(pixels,reverse_unchecked(result,part))
    return result


def reverse_unchecked(pixels,part):
    width,height=part['width'],part['height']
    return pixels.reshape(4,height,8,width,pixels.shape[2])[:,::-1,:,::-1,:].reshape(pixels.shape)


def checked(row):
    path=(ROOT/row['path']).resolve()
    assert path.is_relative_to(ROOT) and sha(path)==row['sha256']
    return path


def validate(path):
    receipt=json.loads(path.read_text())
    checked(receipt['generator']);checked(receipt['compaction'])
    for row in receipt['variants']:
        source,depth,metadata=read_frame(checked(row['source']))
        actual,actual_depth,actual_metadata=read_frame(checked(row['output']))
        assert np.array_equal(reverse(source,row['source_part']),actual)
        assert depth==actual_depth and metadata==actual_metadata
        assert row['derived_part']=={**row['source_part'],'shift':[-v for v in row['source_part']['shift']]}
    assert len(receipt['variants'])==3
    return {'variants':3,'frames':96,'exact_rgba_180_reversal':True,'shift_negation':True,'rendered':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalogue',type=Path)
    parser.add_argument('--compaction',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--validate',type=Path)
    args=parser.parse_args()
    if args.validate:print(json.dumps(validate(args.validate.resolve())));return
    if not all((args.catalogue,args.compaction,args.output)):parser.error('Need catalogue, compaction and fresh output')
    output=args.output.resolve()
    assert output.is_relative_to(ROOT/'output') and not output.exists()
    generator=Path(__file__).resolve()
    source=args.catalogue.resolve(strict=True);compaction=args.compaction.resolve(strict=True)
    compact_generator=generator.with_name('compact-purge-landing.py')
    spec=importlib.util.spec_from_file_location('compact_landing',compact_generator)
    compact=importlib.util.module_from_spec(spec);spec.loader.exec_module(compact)
    compact.validate(compaction)
    catalogue=json.loads(source.read_text());record=json.loads(compaction.read_text())
    for row in catalogue['files']:assert sha(ROOT/row['source'])==row['sha256']
    for row in catalogue['sources']:checked(row)
    changes=[]
    allowed={'exotic-space-industries-remembrance/prototypes/geothermal-purge.lua','scripts/qc/geothermal-presentation/render.py'}
    for row in catalogue['implementation']:
        digest=sha(ROOT/row['path'])
        if digest!=row['sha256']:
            assert row['path'].replace('\\','/') in allowed
            changes.append({'path':row['path'],'before':row['sha256'],'after':digest});row['sha256']=digest
    fixture=ROOT/'scripts/qc/geothermal-presentation/visual-purge-directions.lua'
    catalogue['implementation'].append(bound(fixture))
    output.mkdir(parents=True)
    foam=catalogue['purge']['foam'];parts=[foam['splash']]+foam['additional_splashes']
    variants=[]
    for part,row in zip(parts,record['variants']):
        assert all(part[key]==value for key,value in row['padded'].items())
        pixels,depth,metadata=read_frame(checked(row['output']))
        transformed=reverse(pixels,row['original'])
        destination=output/(row['variant']+'.png');write_frame(destination,transformed,depth,metadata)
        actual,actual_depth,actual_metadata=read_frame(destination)
        assert np.array_equal(transformed,actual) and depth==actual_depth and metadata==actual_metadata
        part.clear();part.update(row['original']);part['shift']=[-v for v in part['shift']]
        entry=next(item for item in catalogue['files'] if item['target']==part['body'])
        entry['source']=str(destination.relative_to(ROOT));entry['sha256']=sha(destination)
        variants.append({'variant':row['variant'],'source':row['output'],'output':bound(destination),
            'source_part':row['original'],'derived_part':dict(part),'frames':32,'depth':depth})
    foam['oriented_splashes']=True
    receipt={'schema':1,'kind':'purge-native-incoming-landing-basis','generator':bound(generator),
        'source_catalogue':bound(source),'compaction':bound(compaction),'variants':variants,
        'native_axis_run':'e880c1a28479470ca0fe6c25c954cc95',
        'operation':'Exact per-cell180degree RGBA reversal with shift negation; no resampling or render',
        'implementation_changes':changes,'rendered':False,'motion_acceptance':'pending'}
    receipt_path=output/'orientation.json';receipt_path.write_text(json.dumps(receipt,indent=2)+'\n')
    catalogue['landing_orientation']=bound(receipt_path)
    for path in (source,compaction,generator,receipt_path):catalogue['sources'].append(bound(path))
    (output/'native-catalogue.json').write_text(json.dumps(catalogue,indent=2)+'\n')
    print(json.dumps({'output':str(output),'variants':3,'frames':96,'rendered':False}))


if __name__=='__main__':main()
