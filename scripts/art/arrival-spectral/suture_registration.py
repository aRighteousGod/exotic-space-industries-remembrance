"""Register the opening of the 672px hanging tear to a standing Factorio engineer."""


def opening_registration(master_to_game):
    # Half the projected arc length between the first throw's stitch anchors at
    # frame 16. The torso is 23px above the character position at gameplay zoom.
    midpoint = (309.41, 212.44)
    torso = (0, -23)
    shift = [(target - (point - 336) * master_to_game) / 32
             for target, point in zip(torso, midpoint)]
    return dict(frame=16, landmark="first throw arc midpoint", master_midpoint_px=midpoint,
                target="standing engineer torso", target_from_feet_px=torso, shift_tiles=shift)
