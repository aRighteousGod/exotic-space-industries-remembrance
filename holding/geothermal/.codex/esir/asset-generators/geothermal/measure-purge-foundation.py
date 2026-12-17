"""Read the retained purge chassis contact geometry without rendering or saving it."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    source = args.input.resolve()
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(source))
    body = bpy.data.objects["geo_fixed_authored_chassis"]
    coordinates = np.empty(len(body.data.vertices) * 3, dtype=np.float64)
    body.data.vertices.foreach_get("co", coordinates)
    coordinates = coordinates.reshape((-1, 3))
    bands = []
    for low, high in ((0, .05), (.05, .10), (.10, .15), (.15, .20), (.20, .25), (.25, .30), (.30, .35), (.35, .40)):
        points = coordinates[(coordinates[:, 2] >= low) & (coordinates[:, 2] < high)]
        if not len(points):
            continue
        bands.append({"z": [low, high], "vertices": len(points),
                      "minimum": points.min(axis=0).tolist(), "maximum": points.max(axis=0).tolist(),
                      "abs_xy_sum_percentiles": np.percentile(np.abs(points[:, :2]).sum(axis=1), [50, 90, 95, 99, 100]).tolist()})
    record = {"source": str(source), "sha256": source_hash, "object": body.name,
              "matrix_world": [list(row) for row in body.matrix_world],
              "vertices": len(coordinates), "bands": bands,
              "boundary": "Geometry measurement only; no mesh changes, scene save or render; contact correction remains unverified."}
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    with args.output.open("x", encoding="utf8") as stream:
        json.dump(record, stream, indent=2)
        stream.write("\n")
    print(json.dumps(record))


if __name__ == "__main__":
    main()
