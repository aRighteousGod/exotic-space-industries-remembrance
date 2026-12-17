"""Measure the private native blue-bottom marker against incoming ground bearing."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import zipfile

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[4]
sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    archive=ROOT/'.factorio-qc/managed'/args.run/'evidence.zip'
    with zipfile.ZipFile(archive) as bundle:
        assert bundle.testzip() is None
        receipt=json.loads(bundle.read('reports/geothermal-visual.receipt.json'))
        result=json.loads(bundle.read('reports/visual-result.json'))
    assert receipt['passed'] and result['passed'] and receipt['run_id']==result['run_id']==args.run
    assert receipt['input_hash']==result['input_hash'] and receipt['diagnostic_axis']
    inventory={Path(row['path']).name:row for row in result['retained_captures']}
    for row in inventory.values():assert sha(Path(row['path']))==row['sha256']
    measurements=[]
    for row in receipt['frames']:
        if row['mode']!=2 or row['impact_age']!=15:continue
        item=inventory[Path(row['path']).name];path=Path(item['path'])
        with Image.open(path) as image:pixels=np.asarray(image.convert('RGB'))
        blue=(pixels[:,:,0]<50)&(pixels[:,:,1]>40)&(pixels[:,:,1]<170)&(pixels[:,:,2]>210)
        y,x=np.where(blue);assert len(x)>30
        source,target=row['source_position'],row['target_position']
        delta=np.array([target['x']-source['x'],target['y']-source['y']])
        impact=np.array(row['resolution'])/2+delta*16*row['zoom']
        marker=np.array([float(x.mean()),float(y.mean())])
        observed=marker-impact
        error=math.degrees(math.acos(float(np.clip(np.dot(observed,delta)/(np.linalg.norm(observed)*np.linalg.norm(delta)),-1,1))))
        assert error<1, 'Blue native bottom must face away from source in this diagnostic'
        measurements.append({'heading':row['heading'],'round':row['round'],'impact_pixel':impact.tolist(),
            'blue_bottom_centroid':marker.tolist(),'blue_pixels':len(x),'error_degrees_from_incoming':error,
            'path':str(path.relative_to(ROOT)),'sha256':item['sha256']})
    assert len(measurements)==16
    output={'schema':1,'run':args.run,'archive_sha256':sha(archive),'images_verified':len(inventory),
        'measurements':measurements,'max_error_degrees':max(row['error_degrees_from_incoming'] for row in measurements),
        'finding':'rotate=true/correct_rotation=false: authored bottom faces away from source; reverse artwork basis180degrees for user-requested original bottom toward turret',
        'boundary':'Native diagnostic axis at8bearings/two bursts; not continuous-motion acceptance'}
    with args.output.open('x',encoding='utf8') as stream:json.dump(output,stream,indent=2);stream.write('\n')
    print(json.dumps({'images_verified':len(inventory),'measurements':len(measurements),'max_error_degrees':output['max_error_degrees']}))


if __name__=='__main__':main()
