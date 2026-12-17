"""Turn world-space spectral choreography into four batched triangle meshes.

The particle long axis is screen right at zero roll.  Each particle has real
depth so facets and wet highlights respond to the preset's two suns.
"""
from functools import lru_cache

import numpy as np


LAYERS = ("ground", "rear", "front", "luminous")

# Linear material colors, metallic, roughness, emission, coat, alpha.
MATERIALS = {
    "soot":   ((.037, .012, .061), .18, .56, .04, .08, 1.0),
    "iron":   ((.135, .105, .145), .68, .33, .0, .14, 1.0),
    "violet": ((.175, .055, .275), .42, .32, .12, .31, 1.0),
    "ember":  ((.88, .16, .095), .24, .29, .5, .15, 1.0),
    "ivory":  ((.98, .81, .51), .20, .25, .67, .22, 1.0),
    "ash":    ((.155, .37, .38), .23, .49, .13, .03, 1.0),
    "teal":   ((.18, .76, .68), .14, .33, .62, .14, 1.0),
    "veil":   ((.50, .67, .78), .12, .46, .18, .06, .72),
    "copper": ((.66, .22, .085), .78, .23, .09, .56, 1.0),
    "wine":   ((.105, .012, .038), .15, .40, .035, .29, 1.0),
    "glass":  ((.026, .012, .030), .22, .145, .015, .95, 1.0),
    "scar":   ((.085, .051, .045), .23, .50, .035, .16, 1.0),
    "pearl":  ((.92, .52, .38), .35, .23, .46, .50, 1.0),
    "patina": ((.40, .22, .14), .18, .54, .08, .14, 1.0),
    "burnt_ember": ((.63, .046, .008), .21, .56, .74, .06, 1.0),
    "hot_iris": ((1., .34, .052), .14, .37, 3.25, .09, 1.0),
    "wound_depth": ((.012,.003,.015),.07,.48,.05,.17,1.),
    "membrane": ((.185,.023,.054),.09,.32,.045,.41,1.),
    "torn_edge": ((.30,.076,.081),.07,.40,.045,.28,1.),
    "blood": ((.135,.0045,.017),.045,.22,.055,.62,1.),
    "blood_fold": ((.27,.012,.028),.055,.27,.065,.54,1.),
    "blood_deep": ((.054,.004,.015),.065,.24,.04,.62,1.),
    "wet_thread": ((.037,.021,.039),.18,.32,.09,.36,1.),
    "wet_glint": ((.45,.20,.19),.22,.21,.26,.58,1.),
    "suture_stain": ((.093,.007,.022),.075,.37,.05,.35,.89),
    "suture_blood": ((.165,.0026,.0043),0.,.225,0.,.18,1.),
    "suture_blood_bead": ((.224,.004,.007),0.,.155,.012,.37,1.),
    "suture_inner": ((.093,.006,.017),0.,.36,.012,.19,1.),
    "suture_flesh": ((.245,.043,.054),.015,.39,.018,.22,1.),
    "suture_vein": ((.115,.012,.028),0.,.32,.01,.23,1.),
    "suture_filament": ((.064,.041,.037),.21,.31,.015,.41,1.),
    "suture_spoor": ((.073,.0026,.005),0.,.33,0.,.07,.71),
    "suture_recess": ((.018,.003,.010),0.,.46,.012,.025,1.),
}
# A short absorption ramp is shared by the comparison and the physical shader.
# Thin edges retain a clearer red while a thick, folded stream approaches garnet.
BLOOD_RAMP = tuple("suture_blood_"+str(i) for i in range(9))
for index, name in enumerate(BLOOD_RAMP):
    t=index/(len(BLOOD_RAMP)-1)
    MATERIALS[name]=((.24*np.exp(-1.55*t),.0043*np.exp(-1.5*t),.0068*np.exp(-1.4*t)),
                     0.,.19+.025*t,0.,.067-.022*t,1.)
FLOOR_RAMP = tuple("suture_film_"+str(i) for i in range(9))
for index,name in enumerate(FLOOR_RAMP):
    t=index/(len(FLOOR_RAMP)-1)
    MATERIALS[name]=((.128-.068*t,.0028,.0046),0.,.20+.065*t,0.,.060,.22+.75*t)
MATERIAL_INDEX = {name: i for i, name in enumerate(MATERIALS)}


@lru_cache(maxsize=None)
def particle_template(shape, detailed=False):
    if shape in ("bead", "seed"):
        rings, sides = (9, 18) if detailed else (4, 8)
        vertices = [(-1., 0., 0.)]
        for lat in range(1, rings):
            ang = lat * np.pi / rings
            xx, radius = -np.cos(ang), np.sin(ang)
            if shape == "seed":
                radius *= .78 + .20 * (1 - xx)
            for phase in np.arange(sides) * (2 * np.pi / sides):
                vertices.append((xx, radius * np.cos(phase), radius * np.sin(phase)))
        vertices.append((1., 0., 0.))
        last = len(vertices) - 1
        faces = []
        for i in range(sides):
            j = (i + 1) % sides
            faces.append((0, 1+j, 1+i))
            for ring in range(rings - 2):
                a, b = 1 + ring*sides+i, 1 + ring*sides+j
                faces.extend(((a,b,b+sides), (a,b+sides,a+sides)))
            a, b = last-sides+i, last-sides+j
            faces.append((a,b,last))
    elif shape in ("flake", "ash", "chip"):
        outlines = {
            "flake": [(-1, -.09), (-.44, -.70), (.35, -.91), (1, .08), (.33, .40), (-.32, .96)],
            "ash": [(-1, .08), (-.48, -.59), (.04, -.43), (.71, -.99), (1, .17), (.29, .69), (-.23, .85)],
            "chip": [(-.94, -.51), (.23, -.97), (.88, -.37), (1, .36), (.41, .85), (-.72, .72)],
        }
        outline = outlines[shape]
        vertices = [(x, .10*np.sin(i*2.1), z) for i,(x,z) in enumerate(outline)]
        n = len(vertices)
        vertices.extend([(-.16, -.87, .08), (.14, .76, -.08)])
        faces = [(i, (i+1)%n, n) for i in range(n)] + [((i+1)%n, i, n+1) for i in range(n)]
    else:
        raise ValueError(f"Unknown particle shape {shape!r}")
    return np.array(vertices, np.float32), np.array(faces, np.int32)


def particle_mesh(batch, camera_axes):
    xyz = np.asarray(batch["xyz"], np.float32).reshape(-1, 3)
    sizes = np.asarray(batch["size"], np.float32).reshape(-1, 3)
    angles = np.broadcast_to(np.asarray(batch["angle"], np.float32), (len(xyz),))
    if sizes.shape != xyz.shape:
        raise ValueError("Particle half-extents and position counts differ")
    shape = batch["shape"]
    if not len(xyz):
        return
    # Extra facets buy a proper curved reflection on the hero bead. Fine dust
    # never needs the same close-up geometry as a trackable foreground object.
    detailed = (sizes.max(axis=1) >= .09) if shape in ("bead", "seed") else np.zeros(len(xyz), bool)
    for quality in (False, True):
        keep = detailed == quality
        if not np.any(keep):
            continue
        points, triangles = particle_template(shape, quality)
        roll = angles[keep, None]
        scaled = points[None, :, :] * sizes[keep, None, :]
        rx, depth, rz = (scaled[:, :, i] for i in range(3))
        cs, sn = np.cos(roll), np.sin(roll)
        local = np.stack((rx*cs-rz*sn, depth, rx*sn+rz*cs), axis=-1)
        verts = local @ camera_axes + xyz[keep, None, :]
        offsets = np.arange(len(verts), dtype=np.int32)[:, None, None] * len(points)
        yield verts.reshape(-1, 3), (triangles[None, :, :]+offsets).reshape(-1, 3)


def tube(points, radii, sides):
    points = np.asarray(points, np.float32).reshape(-1, 3)
    if len(points) < 2:
        return None
    radii = np.broadcast_to(np.asarray(radii, np.float32), (len(points),))
    keep = np.r_[True, np.linalg.norm(np.diff(points, axis=0), axis=1) > 1e-7]
    points, radii = points[keep], radii[keep]
    if len(points) < 2 or not np.any(radii > 0):
        return None
    tangent = np.gradient(points, axis=0)
    lengths = np.linalg.norm(tangent, axis=1)
    tangent /= np.maximum(lengths[:,None], 1e-7)
    # Ground branches and standing seams both use a reproducible tube frame.
    ref = np.tile(np.array([0.,1.,0.], np.float32), (len(points),1))
    ref[np.abs(tangent[:,1]) > .93] = [0.,0.,1.]
    norm = np.cross(tangent, ref)
    norm /= np.maximum(np.linalg.norm(norm,axis=1)[:,None], 1e-7)
    bino = np.cross(tangent, norm)
    angles = np.arange(sides, dtype=np.float32) * (2*np.pi/sides)
    offset = norm[:,None,:]*np.cos(angles)[None,:,None] + bino[:,None,:]*np.sin(angles)[None,:,None]
    verts = points[:,None,:] + offset * radii[:,None,None]
    a = np.arange((len(points)-1)*sides, dtype=np.int32)
    b = (a//sides)*sides + (a+1)%sides
    tris = np.concatenate((np.stack((a,b,b+sides),axis=1), np.stack((a,b+sides,a+sides),axis=1)))
    return verts.reshape(-1,3), tris


def build_layers(frame, camera_axes):
    parts = {layer: [] for layer in LAYERS}
    def add(record, verts, triangles, smooth):
        if len(verts) and len(triangles):
            material=record.get("face_materials",MATERIAL_INDEX[record["material"]])
            parts[record["layer"]].append((verts, triangles, material, smooth))
    for batch in frame["particles"]:
        for verts, tris in particle_mesh(batch, camera_axes):
            add(batch, verts, tris, batch["shape"] in ("bead","seed"))
    for curve in frame["curves"]:
        part = tube(curve["points"], curve["radii"], 8)
        if part:
            add(curve, *part, True)
    for surface in frame["surfaces"]:
        vertices = np.asarray(surface["vertices"], np.float32).reshape(-1,3)
        faces = surface["faces"]
        if isinstance(faces,np.ndarray) and faces.ndim==2 and faces.shape[1]==3:
            triangles = faces
        else:
            triangles = [(f[0],f[i],f[i+1]) for f in faces for i in range(1,len(f)-1)]
        add(surface, vertices, np.asarray(triangles, np.int32), surface["material"] not in ("iron", "ash", "soot"))
    result = {}
    for layer, groups in parts.items():
        if not groups:
            result[layer] = None
            continue
        offsets = np.cumsum([0] + [len(g[0]) for g in groups[:-1]], dtype=np.int32)
        vertices = np.ascontiguousarray(np.concatenate([g[0] for g in groups]), np.float32)
        if not np.all(np.isfinite(vertices)):
            raise ValueError(f"Nonfinite {layer} vertices")
        triangles = np.ascontiguousarray(np.concatenate([g[1]+offset for g,offset in zip(groups,offsets)]), np.int32)
        materials = np.concatenate([np.broadcast_to(g[2],(len(g[1]),)) for g in groups]).astype(np.int32)
        smooth = np.repeat([g[3] for g in groups], [len(g[1]) for g in groups])
        result[layer] = vertices, triangles, materials, smooth
    return result
