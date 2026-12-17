"""Camera-independent solar surface field and the four visible photospheres."""
import numpy as np

TAU = 2 * np.pi


def smooth(edge0, edge1, x):
    t = np.clip((x-edge0)/(edge1-edge0), 0, 1)
    return t*t*(3-2*t)


def noise(p):
    """Continuous, fixed-seed 3D value noise; a spinning pole has no UV seam."""
    cell = np.floor(p)
    u = p-cell
    u = u*u*(3-2*u)
    value = np.zeros(len(p))
    for i in (0, 1):
        for j in (0, 1):
            for k in (0, 1):
                h = np.sin((cell[:,0]+i)*127.1+(cell[:,1]+j)*311.7+(cell[:,2]+k)*74.7)*43758.5453
                weight = (u[:,0] if i else 1-u[:,0])*(u[:,1] if j else 1-u[:,1])*(u[:,2] if k else 1-u[:,2])
                value += weight*(h-np.floor(h))
    return value


def spectrum(values, stops, colors):
    return np.column_stack([np.interp(values, stops, np.array(colors)[:,ch])
                            for ch in range(3)]) / 255.0


def sphere_grid():
    nlon, nlat = 192, 100
    lon, lat = np.meshgrid(np.arange(nlon)*TAU/nlon, np.linspace(-np.pi/2,np.pi/2,nlat))
    lon, lat = lon.ravel(), lat.ravel()
    xyz = np.stack([np.cos(lat)*np.cos(lon),np.sin(lat),np.cos(lat)*np.sin(lon)], axis=1)
    rings = np.arange(nlon*(nlat-1))
    following = rings//nlon*nlon+(rings+1)%nlon
    faces = np.stack([rings, following, following+nlon, rings+nlon], axis=1)
    warp = np.stack([noise(xyz*2.8+s)-.5 for s in (14, 32, 47)], axis=1)
    q = xyz+warp*.41
    coarse = noise(q*2.4+12)
    folds = np.abs(noise(q*6.2)-.5)
    fine = noise(q*21+9)
    granules = noise(q*46)
    return xyz, faces, lon, lat, coarse, folds, fine, granules


def body(grid, kind, tick, revision, light_points=()):
    xyz, faces, lon, lat, coarse, folds, fine, granules = grid
    phase = (tick%96)*TAU/96
    rot = 2*phase
    x,y,z = xyz.T
    # Rotating latitude bands buckle around active regions. A single broad
    # feature persists through several ticks even at base game zoom.
    band = np.sin(lat*8.4+1.13*np.sin(lon*2+0.9*np.sin(lat*3)) + 3.2*coarse)
    lane = np.exp(-((band+.08)/.25)**2)
    grain = .12*(fine-.5) + .10*(granules-.5)
    cells = smooth(.016,.13,folds)
    hot = np.exp(-((x-.53)**2+(y-.22)**2+(z-.80)**2)/.077)
    cx = x*np.cos(rot)+z*np.sin(rot)
    cz = -x*np.sin(rot)+z*np.cos(rot)
    cy = y*np.cos(.18)-cz*np.sin(.18)
    cz = y*np.sin(.18)+cz*np.cos(.18)
    cx,cy = cx*np.cos(-.38)-cy*np.sin(-.38), cx*np.sin(-.38)+cy*np.cos(-.38)
    facing = np.clip(cz,0,1)
    radius = np.ones_like(x)
    heat = .31+.34*(coarse-.25)+.18*cells+.12*band-.17*lane+grain+.31*hot
    heat += .10*facing-.08*(1-facing)**2
    stops = [0,.22,.39,.55,.69,.83,1.]
    if kind == "captive-sun":
        if revision>=2:
            # Simplify competing hot islands; one white-gold marking survives
            # a brief view during the three-round volley.
            heat = .84*heat+.046+.19*hot
        colors = [(31,7,37),(82,11,49),(162,29,49),(236,67,35),(255,137,47),(255,211,104),(255,252,218)]
    elif kind == "shear-star":
        heat += .13 - .23*np.exp(-((lat+.28+.18*np.sin(lon+coarse))/.14)**2)
        if revision>=2:
            heat -= .13*np.exp(-((lat+.28+.18*np.sin(lon+coarse))/.19)**2)
        colors = [(38,10,42),(104,24,46),(181,45,34),(240,87,25),(255,165,34),(255,225,102),(255,254,220)]
    elif kind == "eclipse-engine":
        # An offset luminous shell forms a crescent with visible top and bottom tips.
        crescent = smooth(.67,1.02,np.sqrt((cx+.31+.045*np.sin(phase))**2+(cy-.08)**2))
        heat = .06+.23*heat + crescent*(.35+.42*cells+.18*hot+grain)
        if revision>=2 and len(light_points):
            # Local spill follows the original native strand. Its tighter
            # center and broader falloff reveal texture only near its passage.
            dist2 = np.full_like(x,10.)
            for point in light_points:
                dist2=np.minimum(dist2,(cx-point[0])**2+(cy-point[1])**2)
            lit = np.exp(-dist2/.019)
            heat += lit*(.19+.20*cells+.14*fine)*smooth(0,.3,cz)
        colors = [(25,9,38),(55,13,63),(108,21,95),(188,33,140),(249,74,158),(255,158,184),(255,240,208)]
    else:
        wave = np.sin(1.5*(lon+.22*np.sin(lat*3.1)+.13*np.sin(phase+lat*2)))
        gap = np.exp(-(wave/(.13+.063*np.cos(phase*3)))**2)
        if revision>=2:
            # The fork shares a root with the principal molten seam. Its upper
            # leg opens later, so the three soft-edged plates separate in turn.
            dl = (lon-4*np.pi/3+.22*np.sin(lat*3.1)+.13*np.sin(phase+lat*2)+np.pi)%TAU-np.pi
            travel = np.clip(lat-.12,0,1)
            local_phase = .5+.5*np.cos(2*phase-2.6)
            opening = smooth(.10,.86,local_phase)
            upper = smooth(.21,.96,local_phase)
            branch = np.exp(-((dl-1.13*travel**.70)/(.055+.13*upper))**2)
            branch *= smooth(.07,.20,lat)*(1-smooth(.70,1.19,lat))
            junction = np.exp(-((dl/.27)**2+((lat-.12)/.27)**2))
            gap = np.maximum(gap,np.maximum(branch*(.20+.80*upper),junction*opening))
        radius += .035*np.cos(3*lon+lat*1.4)-.11*gap
        heat = .23+.47*heat+.58*gap+.12*np.exp(-((np.abs(wave)-.24)/.13)**2)
        colors = [(30,12,44),(65,16,62),(133,33,79),(211,52,81),(252,102,69),(255,183,96),(255,249,197)]
    rgb = spectrum(heat,stops,colors)
    limb = .36*(1-facing)**3
    rgb = rgb*(1-limb[:,None])+np.array([.86,.17,.80])*limb[:,None]
    return np.column_stack([cx,cy,cz])*radius[:,None], faces, rgb
