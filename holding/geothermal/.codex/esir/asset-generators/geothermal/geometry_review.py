"""Non-mutating seam-aware geometry inventory for geothermal preparation.

Coincident coordinates join diagnostic components across UV seams. This never
welds source data and never treats separation alone as a defect or permission
to delete geometry. Prepared derivatives declare their own reviewed exceptions.
"""
import hashlib
import json


def components(obj, tolerance=1e-5):
    mesh = obj.data
    parents = list(range(len(mesh.vertices)))

    def find(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    def join(a, b):
        a, b = find(a), find(b)
        if a != b:
            parents[b] = a

    positions = {}
    for vertex in mesh.vertices:
        key = tuple(round(c / tolerance) for c in vertex.co)
        if key in positions:
            join(vertex.index, positions[key])
        else:
            positions[key] = vertex.index
    for edge in mesh.edges:
        join(*edge.vertices)
    groups = {}
    for vertex in mesh.vertices:
        groups.setdefault(find(vertex.index), []).append(vertex.index)
    records = []
    for indices in groups.values():
        points = [obj.matrix_world @ mesh.vertices[i].co for i in indices]
        low = [min(p[a] for p in points) for a in range(3)]
        high = [max(p[a] for p in points) for a in range(3)]
        remap={original:local for local,original in enumerate(indices)}
        topology={"positions":[[round(v,7) for v in p] for p in points],
            "edges":[[remap[i] for i in edge.vertices] for edge in mesh.edges if edge.vertices[0] in remap],
            "faces":[{"vertices":[remap[i] for i in face.vertices],"material":face.material_index}
                     for face in mesh.polygons if face.vertices[0] in remap]}
        identity = hashlib.sha256(json.dumps(topology, separators=(",", ":")).encode()).hexdigest()
        records.append({"vertices": len(indices), "indices": indices,
                        "min": low, "max": high, "sha256": identity})
    return sorted(records, key=lambda row: (-row["vertices"], row["indices"][0]))


def inventory(objects, depsgraph=None):
    result = []
    for obj in sorted(objects, key=lambda obj: obj.name):
        if obj.type != "MESH":
            continue
        row={"name": obj.name, "role": obj.get("geo_review_role", "unclassified"),
            "support": obj.get("geo_review_support", "unverified"),
            "materials": [material.name if material else None for material in obj.data.materials],
            "components": [{key: value for key, value in row.items() if key != "indices"}
                           for row in components(obj)]}
        if depsgraph is not None:
            evaluated=obj.evaluated_get(depsgraph)
            row["evaluated_components"]=[{key:value for key,value in part.items() if key!="indices"}
                for part in components(evaluated)]
            row["modifiers"]=[{"name":mod.name,"type":mod.type,"render":mod.show_render} for mod in obj.modifiers]
        result.append(row)
    return result
