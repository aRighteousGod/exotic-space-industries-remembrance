"""Install and test the candidate in its own range profile."""
import json
import shutil
from build import OUT,NAME,VERSION,PACK
from library_pack import PACK as RELEASE_PACK
import night_range as n
from particle_benchmark import digest

archive=OUT/(NAME+".zip")
proof=dict(archive=archive.name,bytes=archive.stat().st_size,sha256=digest(archive),trail_pngs=24)
(OUT/"pack.json").write_text(json.dumps(proof,indent=2))
n.PACK_FILE,n.TRAIL_OUTPUT,n.PACK_VERSION,n.PACK=archive.name,OUT,VERSION,PACK
root=n.RANGE_HOME/"helios-event-022"
n.setup(root)
# Replay this historical profile with the module paths embedded in its 0.2.2 ZIP.
for path in (root/"ground-mods"/(n.NAME+"_0.1.0")).glob("*.lua"):
    content=path.read_text(encoding="utf8")
    if RELEASE_PACK in content:
        path.write_text(content.replace(RELEASE_PACK,PACK),encoding="utf8")
receipt=n.test_range(root)
assert digest(root/"ground-mods"/archive.name)==proof["sha256"]
shutil.copyfile(receipt,OUT/"night-range.json")
print(receipt.read_text())
