"""Remove proved-empty padding from the centered landing without moving pixels.

The resulting cells return to the original dimensions/shift. Re-embedding every
cell into the padded source reconstructs its complete encoded RGBA bytes exactly.
This changes packing only; native orientation remains the registrar's concern.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
from png_frames import read_frame,write_frame

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
bound=lambda p:{'path':str(Path(p).resolve().relative_to(ROOT)),'sha256':sha(p)}


def checked(item):
    path=(ROOT/item['path']).resolve()
    if not path.is_relative_to(ROOT) or sha(path)!=item['sha256']:
        raise ValueError('Changed centered evidence: '+str(path))
    return path


def compact(pixels,original,derived):
    width,height=original['width'],original['height']
    current_width,current_height=derived['width'],derived['height']
    if original['columns']!=8 or derived['columns']!=8 or original['scale']!=derived['scale']:
        raise ValueError('Expected identical scale and complete 8 by 4 cells')
    if pixels.shape[:2]!=(current_height*4,current_width*8):
        raise ValueError('Unexpected centered atlas dimensions')
    pixel_offset=[(new-old)/2-(b-a)*32/original['scale'] for new,old,a,b in zip(
        (current_width,current_height),(width,height),original['shift'],derived['shift'])]
    if any(abs(v-round(v))>1e-7 for v in pixel_offset):
        raise ValueError('Equivalent crop would require pixel resampling')
    left,top=map(round,pixel_offset)
    if not (0<=left<=current_width-width and 0<=top<=current_height-height):
        raise ValueError('Equivalent original-size cell is outside centered padding')
    result=np.zeros((height*4,width*8,pixels.shape[2]),dtype=np.uint8)
    for index in range(32):
        x,y=index%8,index//8
        source=pixels[y*current_height:(y+1)*current_height,x*current_width:(x+1)*current_width]
        cell=source[top:top+height,left:left+width]
        reconstructed=np.zeros_like(source)
        reconstructed[top:top+height,left:left+width]=cell
        if not np.array_equal(source,reconstructed):
            raise ValueError('Crop would discard encoded RGBA data')
        result[y*height:(y+1)*height,x*width:(x+1)*width]=cell
    return result,[left,top,left+width,top+height]


def stage(source_receipt,output):
    record=json.loads(source_receipt.read_text())
    if record['kind']!='purge-centered-landing-derivative':
        raise ValueError('Expected measured centered derivative')
    checked(record['generator']);checked(record['source_catalogue']);checked(record['registration'])
    variants=[]
    for row in record['variants']:
        source=checked(row['output'])
        pixels,depth,metadata=read_frame(source)
        cells,crop=compact(pixels,row['original'],row['derived'])
        destination=output/(row['variant']+'.png')
        write_frame(destination,cells,depth,metadata)
        actual,actual_depth,actual_metadata=read_frame(destination)
        if not np.array_equal(cells,actual) or depth!=actual_depth or metadata!=actual_metadata:
            raise ValueError('Compact PNG roundtrip changed channel bytes or metadata')
        variants.append({'variant':row['variant'],'source':bound(source),'output':bound(destination),
                         'original':row['original'],'padded':row['derived'],'cell_crop':crop,
                         'depth':depth,'frames':32,'native_world_displacement':[0,0],
                         'exact_rgba_reconstruction':True,'color_metadata_preserved':True})
    result={'schema':1,'kind':'purge-centered-landing-compaction','source_derivative':bound(source_receipt),
            'generator':bound(__file__),'variants':variants,'rendered':False,
            'operation':'Remove only encoded-zero padding; full source reconstruction and unchanged native world placement'}
    (output/'compaction.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def validate(path):
    record=json.loads(path.read_text())
    checked(record['generator'])
    source=json.loads(checked(record['source_derivative']).read_text())
    if len(record['variants'])!=len(source['variants']):
        raise ValueError('Incomplete compact variant inventory')
    for row,prior in zip(record['variants'],source['variants']):
        if row['variant']!=prior['variant'] or row['source']!=prior['output']:
            raise ValueError('Compaction input differs from centered derivative')
        if row['original']!=prior['original'] or row['padded']!=prior['derived']:
            raise ValueError('Compaction geometry changed')
        pixels,depth,metadata=read_frame(checked(row['source']))
        expected,crop=compact(pixels,row['original'],row['padded'])
        actual,actual_depth,actual_metadata=read_frame(checked(row['output']))
        if (crop!=row['cell_crop'] or not np.array_equal(expected,actual)
                or depth!=actual_depth or metadata!=actual_metadata):
            raise ValueError('Compaction differs from its exact pixel crop')
    return {'variants':len(record['variants']),'frames':32*len(record['variants']),
            'exact_rgba_reconstruction':True,'native_world_displacement':[0,0]}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--validate',type=Path)
    args=parser.parse_args()
    if args.validate:
        print(json.dumps(validate(args.validate)));return
    if not args.source or not args.output:parser.error('Provide --source and --output')
    output=args.output.resolve()
    if not output.is_relative_to(ROOT/'output') or output.exists():
        raise ValueError('Use a fresh task-owned compaction folder')
    output.mkdir(parents=True)
    record=stage(args.source.resolve(),output)
    print(json.dumps({'output':str(output),'variants':len(record['variants']),'frames':32*len(record['variants'])}))


if __name__=='__main__':main()
