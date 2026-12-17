"""Shade Compound's contact plate and its full-duration wave sequence."""
import numpy as np
from variant_art import CORNERS, linear
import compound_volleys as score

PERIOD = {"compound": score.PERIOD}
ALLOCATION = {"compound": score.PARTICLES}
RELEASES = {"compound": [(v.start,v.life,score.PERIOD) for v in score.VOLLEYS]}
SPARK_COUNTS = tuple(v.count for v in score.VOLLEYS)
BANK_EDGES = 1024 + 32*np.cumsum((0, *SPARK_COUNTS))
COLORS = np.stack([linear(c) for c in
    ("101c24", "16323b", "20505a", "147183", "00cbea", "89f3ff", "efffff")])
CREST_COLORS = np.stack([linear(c) for c in
    ("231c12", "463416", "73521b", "a8740b", "ffc322", "ffe248", "fff290")])
CRESTS = {"lemon": CREST_COLORS}
for name, shades in {
    "gold": ("271c12","4e3114","795018","b97708","ffae15","ffd333","fff084"),
    "amber": ("251810","4d2915","793f17","ab5c11","ff951d","ffbf38","ffe479"),
    "ice": ("152130","253d49","426875","79b8b5","d5eb97","fff69a","fffbd1"),
}.items():
    CRESTS[name] = np.stack([linear(c) for c in shades])
AMBER_ROOT = linear("9d6418")
PLATE_SCALE = .75


def marks(key, variant, role, tick, poses, offset):
    free = role.startswith("free")
    if free:
        bank = int(role[4:] or 1)-1
        volley = score.VOLLEYS[bank]
        frame = tick + RELEASES[key][bank][0]
        ids = np.arange(BANK_EDGES[bank], BANK_EDGES[bank+1])
    else:
        frame = tick
        ids = np.arange(1024)
    points = poses[frame, ids]
    visible = points[:, 2] > .006
    if not visible.any():
        return None
    ids = ids[visible]
    points = points[visible]
    x, y, alpha = points.T.copy()
    n = ids + .5
    u, v, w = n*.61803399 % 1, n*.75487767 % 1, n*.56984029 % 1
    across = -.34*x + .94*y
    angle = np.full(len(ids), .347)
    depth = ids*.000012
    if free:
        spark, part = np.divmod(ids-1024,32)
        seed = spark + .5
        heat = seed*.75487767 % 1
        age = tick - spark%4
        # Follow the bending native streak. Dark shoulders on the brightest
        # sparks preserve their edges on sand, while pale heads carry on grass.
        other = np.where(part < 31, ids+1, ids-1)
        forward = (poses[frame, other, :2] - points[:, :2])*np.where(part<31,1.,-1.)[:,None]
        angle = np.arctan2(forward[:,1],forward[:,0])
        under = (part%4 == 0) & (heat > .33)
        head = part >= 23
        tone = np.where(head, np.where(age < 9+3*heat,6,5), np.where(part>10,5,4))
        tone[(heat<.21)&~head] = 3
        tone[under] = 2
        origin = poses[RELEASES[key][bank][0], ids, :2]
        dx, dy = x-origin[:,0], y-origin[:,1]
        distance = np.hypot(dx, dy)
        if volley.count >= 78:
            # Keep the plate edge visible inside the densest volley. Heads
            # regain full heat as they travel away from the firing contact.
            fade = np.clip((distance-.10)/.26,0.,1.)
            alpha *= .44+.56*fade
            close = (distance<.23) & ~under
            tone[close] = np.minimum(tone[close],4)
        # Match the azimuth and travelling bend in the solver. Nearby streaks
        # warm and cool together as the crest crosses their part of the fan.
        azimuth = np.arctan2(dy,dx)-.347
        phase = 2*azimuth+4.8*distance-.31*tick+bank
        crest = np.clip((np.sin(phase)-np.cos(np.pi*volley.gold))/.54+.5,0.,1.)
        crest *= crest*(3.-2.*crest)
        warmth = (crest*np.clip((distance-.04)/.19,0.,1.))[:,None]
        if bank == len(score.VOLLEYS)-1:
            # Gold extinguishes ahead of cyan, leaving a quiet plate at the wrap.
            warmth *= np.clip((16-tick)/5.,0.,1.)
            alpha *= np.clip((19-tick)/5.,0.,1.)
        y[under] -= .020
        depth[under] -= .025
        radius = (.025+.022*heat)*np.where(head,1.12,.90)
        aspect = np.where(head,.62,.44)
    else:
        # The dark seam separates the contacts even at maximum charge.
        across /= PLATE_SCALE
        tone = np.where(across > .03, 3, np.where(across < -.06, 2, 1))
        tone[np.abs(across) < .025] = 0
        tone[(across > .12) & (w > .80)] = 3
        radius = .043 + .025*w
        aspect = .45 + .16*v
        rail = (ids >= 640) & (ids < 944)
        bridge = ids >= 944
        # The first visible flash belongs to the opening beat. Later volleys
        # can telegraph their charge against the preceding discharge.
        if frame < score.VOLLEYS[0].start:
            alpha[rail] = .17
        lit = rail & (alpha > .38)
        tone[rail] = np.where(alpha[rail] > .38, 4, 2)
        tone[lit & (alpha > .82)] = 5
        tone[bridge] = 6
        radius[rail] = .047 + .021*w[rail]
        radius[bridge] = .046
        radius *= PLATE_SCALE
        angle[bridge] += np.pi / 2
        depth[rail | bridge] += .02
        if any(0 < frame-snap <= 3 for snap,_,_ in RELEASES[key]):
            alpha[rail] *= .35
    axis = np.column_stack((np.cos(angle), np.sin(angle)))*radius[:, None]
    cross = np.column_stack((-axis[:, 1], axis[:, 0]))*aspect[:, None]
    xyz = np.empty((len(ids), 4, 3), np.float32)
    xyz[:, :, :2] = np.column_stack((x, y))[:, None] + offset + (
        axis[:, None]*CORNERS[None, :, 0, None] + cross[:, None]*CORNERS[None, :, 1, None])
    xyz[:, :, 2] = depth[:, None]
    rim = np.maximum(0, tone-1)
    core_color, rim_color = COLORS[tone], COLORS[rim]
    if free:
        # An amber heel gives the gold head a readable direction on light sand.
        heel = (.76*np.clip((20.-part)/14.,0.,1.))[:,None]
        palette = CRESTS[volley.tone]
        warm_core = palette[tone]*(1.-heel)*volley.crest_gain+AMBER_ROOT*heel
        warm_rim = palette[rim]*(1.-heel)+palette[2]*heel
        core_color = core_color*(1.-warmth)+warm_core*warmth
        rim_color = rim_color*(1.-warmth)+warm_rim*warmth
    return (xyz, np.column_stack((core_color, np.minimum(1., alpha*1.18))),
            np.column_stack((rim_color, alpha*.79)))
