"""Art direction per release. Distances use the NeXus field's local units."""
from itertools import accumulate
from typing import NamedTuple

PERIOD = 240


class Volley(NamedTuple):
    start: int
    life: int
    count: int
    side: int
    heading: float
    spread: float
    speed: float
    reach: float
    curl: float
    gold: float
    tone: str
    crest_gain: float


# Radians describe the fan relative to the diagonal contact plate.
VOLLEYS = (
    Volley(  7, 23,  48,  1,  .40, 1.75, 1.14, 1.00,  .18, .36, "lemon", .65),
    Volley( 23, 27,  64, -1, 2.44, 2.22,  .91, 1.04, -.22, .48, "gold",  .65),
    Volley( 49, 23,  84,  1,  .18, 2.80, 1.07, 1.03,  .23, .47, "lemon", .80),
    Volley( 75, 18,  26, -1, 3.35,  .63, 1.37, 1.15, -.10, .19, "ice",   .45),
    Volley( 90, 29,  58,  1, 1.46, 1.21,  .77,  .82,  .29, .59, "amber", .60),
    Volley(112, 28,  92, -1, 2.63, 2.51, 1.15, 1.16, -.30, .53, "gold",  .85),
    Volley(140, 19,  34,  1, -.67,  .78, 1.29,  .92,  .12, .21, "ice",   .50),
    Volley(157, 27,  72, -1, 2.32, 1.61,  .83,  .88, -.26, .39, "amber", .70),
    Volley(180, 31, 108,  1, 1.02, 2.96, 1.12, 1.22,  .34, .55, "lemon",1.00),
    Volley(199, 20,  42, -1, 3.61, 1.02, 1.24, 1.02, -.14, .32, "gold",  .60),
    Volley(216, 24,  78,  1, -.21, 2.36,  .94, 1.08,  .26, .26, "lemon", .45),
)
PATH_ENDS = tuple(accumulate(v.count for v in VOLLEYS))
PARTICLES = 1024 + 32*PATH_ENDS[-1]


def shader_parameters():
    fields = {"start":"launch", "life":"lifetime", "side":"contactSide", "heading":"heading",
              "spread":"spread", "speed":"speedFactor", "reach":"reach", "curl":"curlStrength"}
    count = len(VOLLEYS)
    lines = [f"const int banks={count};", f"const float fieldSlots={PARTICLES}.0;",
             f"const float period={PERIOD}.0;",
             f"int pathEnd[{count}]=int[{count}]("+",".join(map(str,PATH_ENDS))+");"]
    for field, name in fields.items():
        values = ",".join(str(float(getattr(v,field))) for v in VOLLEYS)
        lines.append(f"float {name}[{count}]=float[{count}]({values});")
    return "\n".join(lines)
