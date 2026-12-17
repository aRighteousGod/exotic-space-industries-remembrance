"""Inspect a finite impact's exported density and heat using Blender's bundled Python."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np


def measure(source):
    install=Path(sys.executable).resolve().parents[3]
    dlls=[os.add_dll_directory(str(path)) for path in (install,install/'blender.shared')
          if os.name=='nt' and path.is_dir()]
    import openvdb
    manifest=json.loads((source/'volumes.json').read_text())
    rows=[]
    for index,pose in enumerate(manifest['poses']):
        entry,=pose['objects']
        path,=(source/'components-all-volumes').glob(f'{pose["pose"]:04d}-*.vdb')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==entry['volume_sha256']
        grids={g.name:g for g in openvdb.readAll(str(path))[0]}
        density=grids['density']
        row={'index':index,'source_frame':pose['source_frame'],'density_peak':density.evalMinMax()[1],
             'temperature_peak':grids['temperature'].evalMinMax()[1] if 'temperature' in grids else None}
        if density.activeVoxelCount():
            low,high=density.evalActiveVoxelBoundingBox()
            shape=tuple(b-a+1 for a,b in zip(low,high))
            assert all(0<n<512 for n in shape)
            values=np.zeros(shape,dtype=np.float32)
            density.copyToArray(values,ijk=tuple(low))
            visible=np.maximum(values-.006,0)
            if np.any(visible):
                xy=visible.sum(axis=2)
                axes=np.indices(xy.shape)
                center=np.array([(a*xy).sum()/xy.sum() for a in axes])
                peak=np.array(np.unravel_index(xy.argmax(),xy.shape))
                row.update(column_mass=float(xy.sum()),projected_peak_offset=(peak-center).tolist(),
                           active_columns=int((xy>0).sum()))
        rows.append(row)
    for library in dlls:
        library.close()
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    rows=measure(args.source)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(rows,indent=2)+'\n')
    print(json.dumps({k:rows[-2][k] for k in ('index','density_peak','temperature_peak')}))
