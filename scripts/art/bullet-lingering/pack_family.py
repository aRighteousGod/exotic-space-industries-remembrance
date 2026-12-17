"""Pack one selected-motion family directly from its render pages."""
import argparse
import json
from pathlib import Path

from build_variant_review import pack_role
from pack import sha
from pack_selected import opening_glint
from render_quality import PROFILES


def pack_family(study, pages, output, family, accent_frames):
    render = json.loads((pages / (family + ".json")).read_bytes())
    native = study / render["native_cache"] / (family + ".npy")
    assert sha(native) == render["native_sha256"], native
    if "underlying_eddy_sha256" in render:
        assert sha(study.parent / "native-selected/hexafluoride.npy") == render["underlying_eddy_sha256"]
    tier = render["quality"]
    settings = PROFILES[tier]
    assert render["samples"] == settings["samples"] and render["min_samples"] == settings["min_samples"]
    assert abs(render["threshold"] - settings["noise_threshold"]) < 1e-7
    assert render["tile"] == 128 * settings["supersampling"]
    output.mkdir(parents=True, exist_ok=True)
    sheets = {}
    roles = {}
    for role, frames in render["roles"].items():
        size = 128 if role == "attached" else render.get("release_size", 128)
        evidence = pack_role(pages, output, family, tier, role, frames,
                             tile=size * settings["supersampling"], cell_size=size)
        if role == "attached":
            suffix = "primary"
        else:
            assert role.startswith("free")
            suffix = "release-" + (role[4:] or "1")
        name = f"{family}-{suffix}.png"
        (output / evidence["sheet"]).replace(output / name)
        evidence["sheet"] = name
        sheets[name] = evidence["sha256"]
        roles[role] = evidence
    accent = output / (family + "-accent.png")
    opening_glint(output / (family + "-primary.png"), accent, accent_frames)
    sheets[accent.name] = sha(accent)
    return {"render": render, "roles": roles, "accent_frames": accent_frames, "sheets": sheets}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("study", "pages", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("family")
    parser.add_argument("--accent-frames", required=True, type=int)
    args = parser.parse_args()
    receipt = pack_family(args.study, args.pages, args.output, args.family, args.accent_frames)
    (args.output / (args.family + ".json")).write_text(json.dumps(receipt, indent=2))
