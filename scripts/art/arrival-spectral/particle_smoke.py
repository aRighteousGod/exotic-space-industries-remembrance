"""Deposit the live lid-smoke parcels into the same optical field for both renderers."""
import numpy as np

ISO = np.sqrt(.5)
AXES = np.array([[1,0,0],[0,ISO,-ISO],[0,ISO,ISO]])
VOXEL = .033


def field(batches):
    if not batches:
        return None
    xyz = np.concatenate([b["xyz"] for b in batches]) @ AXES.T / VOXEL
    mass = np.concatenate([b["mass"] for b in batches])
    heat = np.concatenate([b["heat"] for b in batches])
    crest = np.concatenate([b["crest"] for b in batches])
    base = np.floor(xyz).astype(np.int32)
    origin = base.min(axis=0)-4
    idx = base-origin
    shape = tuple(idx.max(axis=0)+6)
    frac = xyz-base
    density = np.zeros(shape,np.float32)
    energy = np.zeros_like(density)
    fold = np.zeros_like(density)
    # Trilinear splats advect continuously across the grid. A compact filter
    # joins neighboring parcels but leaves the silhouettes of the overturns.
    for offset in np.ndindex(2,2,2):
        weight = mass*np.prod(np.where(offset,frac,1-frac),axis=1)
        bins = tuple((idx+offset).T)
        np.add.at(density,bins,weight)
        np.add.at(energy,bins,weight*heat)
        np.add.at(fold,bins,weight*crest)
    for arr in (density,energy,fold):
        for axis in range(3):
            arr[:] = (np.roll(arr,2,axis)+4*np.roll(arr,1,axis)+6*arr+
                      4*np.roll(arr,-1,axis)+np.roll(arr,-2,axis))/16
    warmth = energy/np.maximum(density,1e-6)
    relief = fold/np.maximum(density,1e-6)
    # Saturation bounds optical density where the strands meet in the throat.
    density = 15*(1-np.exp(-.49*density))
    density[density<.008] = 0
    return origin,density,density*warmth,density*relief


def comparison_image(data):
    from PIL import Image
    origin,density,energy,fold = data
    # Front-to-back optical integration in the same camera-aligned volume
    # used by Cycles. Lighting here approximates the two studio suns.
    optical = density*VOXEL
    before = np.cumsum(optical,axis=1)-optical
    contribution = np.exp(-before)*(-np.expm1(-optical))
    alpha = contribution.sum(axis=1)
    face = .34+.23*np.tanh((np.roll(density,1,axis=2)-np.roll(density,-1,axis=2))*.52)
    face += .88*fold/np.maximum(density,1e-6)
    warmth = energy/np.maximum(density,1e-6)
    channels = []
    for base,light,fire in ((21,30,115),(17,27,25),(28,41,5)):
        channels.append(np.sum(contribution*(base+light*face+fire*warmth),axis=1)/np.maximum(alpha,1e-6))
    rgba = np.stack([*channels,255*alpha],axis=-1).clip(0,255).astype(np.uint8)
    tile = Image.fromarray(rgba.transpose(1,0,2)[::-1].copy())
    scale = 64*VOXEL
    left,top = round(336+(origin[0]-.5)*scale),round(336-(origin[2]+rgba.shape[1]-.5)*scale)
    right,bottom = round(336+(origin[0]+rgba.shape[0]-.5)*scale),round(336-(origin[2]-.5)*scale)
    image = Image.new("RGBA",(672,672))
    image.paste(tile.resize((max(1,right-left),max(1,bottom-top)),Image.Resampling.BICUBIC),(left,top))
    return image
