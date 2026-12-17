"""Hanging Tear. Native NeXus fluid and a continuous cord on material-coordinate punctures."""
from functools import lru_cache
import hashlib
import json
from pathlib import Path

import numpy as np
from choreography import Frame
from render_geometry import BLOOD_RAMP, FLOOR_RAMP, MATERIAL_INDEX
from suture_layout import aperture, bank, smooth


DEPTH = np.array([0., .70710678, -.70710678])
ACROSS = .5
NATIVE = None
BODY_LIFT=0.
TERRAIN=()
LAST_IDS=np.empty(0,np.int32)
NATIVE_ORIGIN=np.zeros(3)
# Body, sutures and liquid occupy the same depth-tested pass. Reflections are
# lit by the scene. Only the residual stain has a separately fading ground pass.
EMPTY_LAYERS = ("front","luminous")


def bites(side):
    # Staggered entry and exit holes keep each throw oblique across the cut.
    return ((29/96,60/96) if side<0 else (35/96,65/96))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def bind_native(directory):
    global NATIVE,BODY_LIFT,TERRAIN,LAST_IDS,NATIVE_ORIGIN
    receipt = json.loads((directory/"receipt.json").read_bytes())
    path = directory/"liquid.json"
    if receipt["solver"] != "APIC" or digest(path) != receipt["liquid_sha256"]:
        raise ValueError("Fluid solve and captured mesher disagree")
    manifest = json.loads(path.read_bytes())
    layout = Path(__file__).with_name("suture_layout.py")
    if manifest["layout_source"] != digest(layout):
        raise ValueError("Wound registration differs from the solver inlet")
    NATIVE = directory, manifest["frames"]
    BODY_LIFT=float(manifest.get("body_lift",0.))
    spec=json.loads((directory/receipt["run"]/"recipe.json").read_bytes())
    TERRAIN=tuple(o for o in spec["objects"] if o.get("name") in
                  ("Receiving paving","Raised paving joint","Sloped receiving apron","Offside paving curb"))
    NATIVE_ORIGIN=np.array(receipt["emitter_origin_world"])
    last=max(f for f,count in enumerate(receipt["new_ids"],1) if count)
    with np.load(directory/"particles.npz") as cache:
        offsets,ids=cache["offsets"],cache["ids"]
        a,b,c=offsets[last-2:last+1]
        LAST_IDS=np.setdiff1d(ids[b:c],ids[a:b],assume_unique=True)
    load_surface.cache_clear()


def ground_height(vertices):
    xy=vertices[:,:2]
    base=np.full(len(xy),-np.inf,np.float32)
    for item in TERRAIN:
        center=np.asarray(item["location"])
        size=np.asarray(item["scale"])
        rx,ry,rz=item["rotation_euler"]
        cx,cy,cz=np.cos([rx,ry,rz]);sx,sy,sz=np.sin([rx,ry,rz])
        axes=np.array([[cz*cy,cz*sy*sx-sz*cx,cz*sy*cx+sz*sx],
                       [sz*cy,sz*sy*sx+cz*cx,sz*sy*cx-cz*sx],[-sy,cy*sx,cy*cx]])
        delta=xy-center[:2]
        if item["type"]=="CUBE":
            normal=axes[:,2]
            dz=(size[2]-delta[:,0]*normal[0]-delta[:,1]*normal[1])/normal[2]
            local_x=delta[:,0]*axes[0,0]+delta[:,1]*axes[1,0]+dz*axes[2,0]
            local_y=delta[:,0]*axes[0,1]+delta[:,1]*axes[1,1]+dz*axes[2,1]
            hit=(abs(local_x)<=size[0])&(abs(local_y)<=size[1])
        else:
            # This paver rotates about Z; its top is an ellipse in plan.
            local_x=delta[:,0]*cz+delta[:,1]*sz
            local_y=-delta[:,0]*sz+delta[:,1]*cz
            r2=(local_x/size[0])**2+(local_y/size[1])**2
            hit=r2<=1
            dz=size[2]*np.sqrt(np.maximum(0,1-r2))
        base[hit]=np.maximum(base[hit],center[2]+dz[hit])
    return np.where(np.isfinite(base),base,0.)


@lru_cache(maxsize=3)
def load_surface(frame):
    root, records = NATIVE
    record = records[str(frame)]
    path = root/"liquid"/record["file"]
    if digest(path) != record["sha256"]:
        raise ValueError(f"Changed fluid surface at frame {frame}")
    with np.load(path) as data:
        return data["vertices"], data["faces"]


def grid(frame, material, vertices):
    rows, cols, _ = vertices.shape
    i, j = np.indices((rows-1, cols-1))
    a = (i*cols+j).ravel()
    faces = np.vstack((np.c_[a,a+cols,a+1], np.c_[a+1,a+cols,a+cols+1]))
    frame["surfaces"].append(dict(layer="rear", material=material,
                                  vertices=vertices.reshape(-1,3), faces=faces))


def punctured_bank(u, side, tick, outer):
    point = bank(u,side,tick,outer)
    for k,anchor in enumerate(bites(side)):
        load = smooth(138 if k==0 else 337, 260 if k==0 else 392, tick)
        du = (u-anchor)/.044
        dv = (outer-ACROSS)/.31
        radius = np.sqrt(du*du+dv*dv)
        # A depression and raised rim belong to the material and travel with the bite.
        point = point + DEPTH*((.042+.033*load)*np.exp(-2.9*radius**2)
                    -.020*np.exp(-((radius-.82)/.26)**2))[...,None]
    return point


def membrane(frame,tick):
    u = np.linspace(0,1,97)[:,None]
    # Joined lips have a solid rolled cross section and a common interior.
    v = np.linspace(0,1,13)[None,:]
    low = bank(u,-1,tick)
    high = bank(u,1,tick)
    depth = np.sin(np.pi*v)*aperture(u,tick)*.76
    grid(frame,"suture_recess", low.reshape(97,1,3)*(1-v[...,None])
         + high.reshape(97,1,3)*v[...,None] + depth[...,None]*DEPTH)
    # A second, offset membrane recedes into the orifice between its outer lips.
    for side in (-1,1):
        u2 = .12+.78*u
        blend = .54+side*(.28*np.sin(np.pi*u)) + (v-.5)*(.082*np.sin(np.pi*u))
        lower,upper=bank(u2,-1,tick),bank(u2,1,tick)
        inner=lower*(1-blend[...,None])+upper*blend[...,None]
        inner+=DEPTH*((.31+.12*np.sin(np.pi*v)+.029*np.sin(23*u))*aperture(u2,tick))[...,None]
        if np.max(aperture(u2,tick))>.01:
            grid(frame,"suture_inner",inner)
        surface = punctured_bank(u,side,tick,v)
        grid(frame,"suture_flesh",surface)
        frame["surfaces"][-1]["near_bank"]=side<0
        depth=(.09+.07*np.sin(np.pi*u))[...,None]*DEPTH
        for edge in (0,-1):
            rim=surface[:,edge:edge+1] if edge==0 else surface[:,-1:]
            grid(frame,"suture_inner",np.concatenate((rim, rim+depth),axis=1))
            frame["surfaces"][-1]["near_bank"]=side<0
        grid(frame,"suture_recess",(surface+depth)[:,::-1])
        for anchor in bites(side):
            phase=np.linspace(-.18*np.pi,1.78*np.pi,38)
            ring=punctured_bank(anchor+.012*np.cos(phase),side,tick,ACROSS+.17*np.sin(phase))-.003*DEPTH
            radii=.006+.005*np.sin(np.linspace(0,np.pi,len(phase)))
            frame.curve("rear","suture_vein",ring,radii)
        # Interrupted capillaries terminate in the bank and follow it as it cinches.
        for n,(a,b) in enumerate(((.06,.27),(.18,.43),(.41,.63),(.58,.83),(.72,.94))):
            us=np.linspace(a,b,37)
            vs=.72+.16*np.sin(us*22+n*2.2)
            path=punctured_bank(us,side,tick,vs)-.003*DEPTH
            rad=(.004+.006*np.sin(np.linspace(0,np.pi,len(us)))**2)
            frame.curve("rear","suture_vein",path,rad)


def spline(knots, samples=7):
    knots = np.asarray(knots)
    delta=np.diff(knots,axis=0)
    lengths=np.linalg.norm(delta,axis=1)
    unit=delta/np.maximum(lengths[:,None],1e-8)
    tangent=np.vstack((unit[0],(unit[:-1]+unit[1:])*.5,unit[-1]))
    s = np.linspace(0,1,samples,endpoint=False)[:,None]
    pieces = []
    for a,b,ta,tb,length in zip(knots,knots[1:],tangent,tangent[1:],lengths):
        da,db=ta*length,tb*length
        pieces.append((2*s**3-3*s*s+1)*a+(s**3-2*s*s+s)*da+
                      (-2*s**3+3*s*s)*b+(s**3-s*s)*db)
    return np.vstack([*pieces,knots[-1:]])


def sewn_cord(frame,tick):
    def anchor(station,side):
        return punctured_bank(station,side,tick,ACROSS)
    a,b=bites(-1)
    far_a,far_b=bites(1)
    al,ar,br,bl=anchor(a,-1),anchor(far_a,1),anchor(far_b,1),anchor(b,-1)
    d=DEPTH
    slack=1-smooth(330,390,tick)
    bow=1-smooth(138,273,tick)
    A=lambda offset: anchor(a+offset,-1)
    B=lambda offset: anchor(b+offset,-1)
    # A single spline threads both banks. The intervening run follows the far lip
    # at a measured depth in the closed shell, retaining every puncture as a knot.
    knots=[A(-.055)+.067*d,al+.045*d,al,al-.064*d,
           al*.70+ar*.30-(.065+.14*bow)*d+np.array([-.12*bow,0,0]),
           al*.34+ar*.66-(.064+.13*bow)*d+np.array([-.14*bow,0,0]),
           ar-.054*d,ar,ar+.036*d]
    knots.extend(anchor(s,1)+.076*d for s in np.linspace(far_a+.017,far_b-.017,13))
    knots.extend([br+.036*d,br,br-.066*d,
                  br*.66+bl*.34-(.09+.17*slack)*d+np.array([.16*slack,0,0]),
                  br*.27+bl*.73-(.085+.12*slack)*d+np.array([.12*slack,0,0]),
                  bl-.060*d,bl,bl+.051*d,B(.028)+.061*d,B(.053)+.040*d,
                  B(.061),B(.066)-.050*d])
    out=B(.066)-.050*d
    # One visible working end curls around the final bite; the buried stop has no tail.
    reach=.08+.06*slack
    end=[out+[-.025,-.025,.024],out+[-.065,-.040,.028],out+[-.083,-.055,-.012],
         out+[-.046,-.060,-.052],out+[.012,-.051,-.060],out+[reach,-.025,-.030]]
    points=spline([*knots,*end])
    radius=np.full(len(points),.025)
    radius[-10:]*=np.linspace(1,.30,10)
    frame.curve("rear","suture_filament",points,radius)
    frame["curves"][-1]["sewn_cord"]=True
    frame["first_throw"]=points[14:50].copy()
    frame["second_throw"]=points[23*7:28*7+1].copy()
    frame["punctures"]=[p.tolist() for p in (al,ar,br,bl)]


def absorption(vertices,faces):
    # Estimate viewing-ray thickness from the true front and back of the surface.
    # The mesh, its normals and its geometric silhouette remain exactly native.
    screen=np.c_[vertices[:,0],(vertices[:,1]+vertices[:,2])*.70710678]
    cells=np.floor((screen-screen.min(axis=0))/.105).astype(np.int32)
    width=cells[:,0].max()+1
    index=cells[:,0]+width*cells[:,1]
    depth=vertices @ DEPTH
    low=np.full(index.max()+1,np.inf); high=np.full_like(low,-np.inf)
    np.minimum.at(low,index,depth);np.maximum.at(high,index,depth)
    thickness=(high[index]-low[index])[faces].mean(axis=1)
    shade=np.rint(np.clip(thickness/.49,0,1)*(len(BLOOD_RAMP)-1)).astype(int)
    materials=np.asarray([MATERIAL_INDEX[name] for name in BLOOD_RAMP],np.int32)[shade]
    # Paving contact is a thin wet film. Preserve the native top and bottom mesh
    # and allow the actual terrain to show through the shallowest fringes.
    above_floor=vertices[:,2]-ground_height(vertices)
    ground=above_floor[faces].max(axis=1)<.20
    level=above_floor[faces[ground]].mean(axis=1)
    shade=np.rint(np.clip((level+.018)/.135,0,1)*(len(FLOOR_RAMP)-1)).astype(int)
    materials[ground]=np.asarray([MATERIAL_INDEX[name] for name in FLOOR_RAMP],np.int32)[shade]
    return materials


def arrival_frame(name,frame,density,ids,positions,age):
    if name!="black-suture" or NATIVE is None:
        raise ValueError("Physical Black Suture requires its bound native solve")
    result=Frame()
    tick=frame-1
    result["surface_ids"]={"liquid":ids}
    verts,faces=load_surface(frame)
    row=NATIVE[1][str(frame)]
    result["liquid_mesh"]={"sha256":row["sha256"],"triangles":len(faces)}
    if len(faces):
        materials=absorption(verts,faces)
        if 406<=frame<=450 and len(ids) and len(LAST_IDS):
            hit=np.isin(ids,LAST_IDS,assume_unique=True)
            if hit.any():
                # The late highlight follows the actual final cohort. It changes
                # wet reflectance only, without adding geometry or moving the drop.
                center=np.median(positions[hit],axis=0)+NATIVE_ORIGIN
                distance=np.linalg.norm(verts-center,axis=1)
                materials[distance[faces].max(axis=1)<.16]=MATERIAL_INDEX["suture_blood_bead"]
        result["surfaces"].append(dict(layer="rear",material="suture_blood",vertices=verts,
                                      faces=faces,face_materials=materials,native_liquid=True))
    if 0<tick<479:
        membrane(result,tick)
        sewn_cord(result,tick)
        if BODY_LIFT:
            for strip in result["surfaces"]:
                if not strip.get("native_liquid"):
                    strip["vertices"][:,2]+=BODY_LIFT
            for curve in result["curves"]:
                curve["points"][:,2]+=BODY_LIFT
            result["punctures"]=[[x,y,z+BODY_LIFT] for x,y,z in result["punctures"]]
            result["first_throw"][:,2]+=BODY_LIFT
            result["second_throw"][:,2]+=BODY_LIFT
    # The end stain is the actual contact footprint left by the solved fluid.
    # Keep upper-facing ground-contact triangles only, and collapse their height.
    if 393<=tick<479:
        source,tri=load_surface(394)
        cell=source[tri]
        normal=np.cross(cell[:,1]-cell[:,0],cell[:,2]-cell[:,0])
        height=ground_height(source)
        footprint=tri[((source[:,2]-height)[tri].max(axis=1)<.16)&(normal[:,2]>0)]
        if len(footprint):
            flattened=source.copy()
            flattened[:,2]=height+.003+(flattened[:,2]-height)*.008
            result["surfaces"].append(dict(layer="ground",material="suture_spoor",
                                          vertices=flattened,faces=footprint))
    result["layer_opacity"]={"rear":float(smooth(0,18,tick)*(1-smooth(425,478,tick))),
                             "ground":float(smooth(393,414,tick)*(1-smooth(431,479,tick)))}
    return result
