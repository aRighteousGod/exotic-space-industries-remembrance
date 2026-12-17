"""Execute the actual generated geothermal encyclopedia scenes in native surfaces."""
from adapters import read, write


def stage_fixture(source, helper):
    from PIL import Image
    write(helper / "data-final-fixes.lua", read(source / "data.lua"))
    write(helper / "data-updates.lua", 'require("purge-source")\nrequire("purge-stream-source")\n')
    write(helper / "purge-source.lua", read(source / "purge-source.lua"))
    write(helper / "purge-stream-source.lua", read(source / "purge-stream-source.lua"))
    write(helper / "ground.lua", read(source / "ground.lua"))
    write(helper / "purge-data.lua", read(source / "purge-data.lua"))
    write(helper / "purge-runtime.lua", read(source / "purge-runtime.lua"))
    (helper / "graphics").mkdir(exist_ok=True)
    Image.new("RGBA", (16, 32)).save(helper / "graphics/purge-clock.png")
    write(helper / "native-suite.lua", read(source / "runtime.lua"))


def stage(repo, main, helper, profile):
    stage_fixture(repo / "scripts/qc/geothermal-presentation", helper)
    return {"evidence": "Final hit/sound/death/scene fields and exact native scene init/update execution; graphical acceptance remains separate"}
