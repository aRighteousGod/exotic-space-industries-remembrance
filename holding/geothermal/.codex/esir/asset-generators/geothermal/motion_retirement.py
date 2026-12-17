"""Validate the exact archived consumer-absence set; never delete or approve art."""
import json
import re

CHECK_PREFIX="geothermal-retired-body-unreferenced:"
PACK="exotic-space-industries-remembrance-graphics-7"
SUFFIXES=("","_shadow","_light_additive")


def validate_launch_identity(marker,command):
    assert command.count("--test-arg")==1,"Retirement requires one recorded native test launch"
    identity=json.loads(command[command.index("--test-arg")+1])
    assert isinstance(marker.get("input_hash"),str) and re.fullmatch(r"[0-9a-f]{64}",marker["input_hash"]), \
        "Missing native retirement input hash"
    for key in ("run_id","suite","profile","phase","input_hash","engine_version"):
        assert marker[key]==identity[key],"Native retirement launch identity differs: "+key


def expected_filenames(inventory,selected_families=None):
    files=inventory["files"]
    assert len(files)==51,"Retirement needs the complete 51-file inventory"
    paths=set();families=set()
    for row in files:
        family=row["family"]
        assert re.fullmatch(r"[a-z][a-z0-9-]*",family),"Invalid retirement family"
        base=f"{PACK}/graphics/entities/geothermal/{family}/geothermal-{family}"
        assert row["target"] in {base+suffix+".png" for suffix in SUFFIXES},"Unexpected retirement path"
        assert row["target"] not in paths,"Duplicate retirement path"
        paths.add(row["target"]);families.add(family)
    assert len(families)==17,"Retirement needs all seventeen replaced families"
    if selected_families is not None:
        # Deferred rendering permits an explicit installed-family gate. Still
        # validate the full original inventory; never infer scope from checks.
        assert isinstance(selected_families,(list,tuple)) and selected_families \
            and all(isinstance(name,str) for name in selected_families),"Invalid selected families"
        selected=set(selected_families)
        assert len(selected)==len(selected_families) and selected<=families,"Unknown or duplicate selected families"
        paths={row["target"] for row in files if row["family"] in selected}
    return {"__"+PACK+"__/"+path[len(PACK)+1:] for path in paths}


def validate_native_absence(checks,inventory,selected_families=None):
    filenames=expected_filenames(inventory,selected_families)
    expected={CHECK_PREFIX+name for name in filenames}
    rows=[row for row in checks if isinstance(row.get("name"),str) and row["name"].startswith(CHECK_PREFIX)]
    assert len(rows)==len(expected) and {row["name"] for row in rows}==expected, \
        "Native retirement coverage differs from the exact selected inventory"
    for row in rows:
        assert row.get("passed") is True,"Native retirement check did not pass"
        detail=row.get("detail")
        assert isinstance(detail,dict) and detail.get("filename")==row["name"][len(CHECK_PREFIX):], \
            "Retirement check detail has a different filename"
        consumers=detail.get("consumers")
        assert isinstance(consumers,(dict,list)) and not consumers,"Retired body still has consumers or lacks a consumer witness"
    return {"checks":len(rows),"filenames":sorted(filenames),"consumers_empty":True,
            "families":sorted(selected_families if selected_families is not None else {row["family"] for row in inventory["files"]}),
            "scope":"Archived native consumer absence only; fresh source/replacement/original hashes and visual approval remain separate. No files deleted."}
