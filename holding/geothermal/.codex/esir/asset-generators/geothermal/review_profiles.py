"""Required geothermal acceptance coverage, separate from reviewer verdicts.

Extend explicit profiles when a family reaches review. Unknown profiles cannot
be promoted. Rendering fewer views never silently narrows this contract.
"""
DIRECTIONS=("north","east","south","west")
PLANETS=("nauvis","vulcanus","fulgora","gleba","aquilo","gaia")
STATES=("capped","regular-pipe","pipe-to-ground","removal","reconnection",
        "idle","working","disabled","unpowered","no-recipe","frozen","thawed")


def required_views(profile):
    if profile != "survey-station":
        raise ValueError("No reviewed acceptance profile for "+str(profile))
    return {
        "model-assembly":[f"azimuth-{angle}" for angle in range(0,360,45)]
            +["side","underside","all-production-poses","all-components"],
        "sprite-composition":[f"{direction}/{scale}" for direction in DIRECTIONS
            for scale in ("normal","nearest-detail","pass-alignment")],
        "animation":[f"{direction}/frame-{frame:02d}" for direction in DIRECTIONS for frame in range(1,33)]
            +[f"{direction}/{view}" for direction in DIRECTIONS for view in ("playback","loop-transition")],
        "native-connectivity":[f"{direction}/{state}" for direction in DIRECTIONS for state in STATES]
            +["rotation","mirror","blueprint","robot","save-load","storage-identity"],
        "native-appearance":[f"{planet}/{direction}/{time}/{scale}" for planet in PLANETS
            for direction in DIRECTIONS for time in ("day","night") for scale in ("normal","nearest-detail")]
            +[f"{direction}/{state}" for direction in DIRECTIONS for state in STATES]
            +[f"{direction}/{view}" for direction in DIRECTIONS for view in ("clean","debug-anchors","neighbors","shadows")],
    }
