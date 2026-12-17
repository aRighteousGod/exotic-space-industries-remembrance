"""Validate geothermal review receipts against immutable inputs and evidence.

This checks the acceptance record, not pixels. Human/agent inspection supplies
the verdicts; an inventory, a render or an engine pass cannot imply appearance.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from review_profiles import required_views

CATEGORIES = ("model-assembly", "sprite-composition", "animation",
              "native-connectivity", "native-appearance")
ROLES = {"structural", "moving", "surface-overlay", "emissive", "shadow-only",
         "ownership-mask", "intentionally-omitted"}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def component_errors(component):
    """Separate meshes are legal; unexplained independent solids are not."""
    errors = []
    name = component.get("id", "unnamed")
    role = component.get("role")
    if role not in ROLES:
        errors.append(f"{name}: unclassified component")
    if not component.get("evidence") or component.get("verdict") != "pass":
        errors.append(f"{name}: assembly inspection missing or not passing")
    if role in {"structural", "moving", "emissive"}:
        if component.get("support") in (None,"","unverified","unknown"):
            errors.append(f"{name}: no supporting part, bearing or foundation")
        if not component.get("joints"):
            errors.append(f"{name}: no inspected joint or documented clearance")
        for joint in component.get("joints", []):
            if joint.get("visible_gap"):
                errors.append(f"{name}: visible attachment gap")
            gap = joint.get("gap_tiles")
            intentional = (joint.get("type") == "clearance" and joint.get("purpose")
                           and joint.get("evidence") and joint.get("verdict") == "pass")
            if gap is None or (gap > 0.01 and not intentional):
                errors.append(f"{name}: unverified or excessive joint gap")
    elif role in ROLES and not component.get("purpose"):
        errors.append(f"{name}: special role lacks its purpose")
    return errors


def validate(record, root):
    errors = []
    try:
        required=required_views(record.get("profile"))
    except ValueError as error:
        required={}
        errors.append(str(error))
    if not record.get("asset") or not record.get("revision") or not record.get("reviewer"):
        errors.append("Missing asset, immutable revision or independent reviewer")
    evidence = record.get("evidence", {})
    inputs = record.get("inputs", {})
    if not evidence or not inputs:
        errors.append("Inputs and evidence must both be bound by hashes")
    for kind, entries in (("input", inputs), ("evidence", evidence)):
        for name, item in entries.items():
            path = root / item["path"]
            if not path.is_file() or digest(path).lower() != item.get("sha256", "").lower():
                errors.append(f"{kind} {name}: missing or changed bytes")
    mandatory={"source","prepared","preparation-manifest","renderer","render-manifest","inventory","dependencies"}
    if not mandatory.issubset(inputs):
        errors.append("Missing mandatory source/preparation/render/inventory dependency identities")
    else:
        try:
            preparation=json.loads((root/inputs["preparation-manifest"]["path"]).read_text())
            render=json.loads((root/inputs["render-manifest"]["path"]).read_text())
            inventory=json.loads((root/inputs["inventory"]["path"]).read_text())
            dependencies=json.loads((root/inputs["dependencies"]["path"]).read_text())
            dependency_roles={item["role"] for item in dependencies["files"]}
            if not {"preparation","shared-preparation","renderer","shared-renderer","render-template"}.issubset(dependency_roles):
                errors.append("Incomplete preparation/render dependency graph")
            for dependency in dependencies["files"]:
                if digest(root/dependency["path"])!=dependency["sha256"]:
                    errors.append("Changed dependency: "+dependency["path"])
            if preparation.get("source_sha256")!=inputs["source"]["sha256"]:
                errors.append("Prepared source provenance mismatch")
            if preparation.get("prepared_sha256")!=inputs["prepared"]["sha256"]:
                errors.append("Preparation output provenance mismatch")
            if preparation.get("dependency_sha256")!=inputs["dependencies"]["sha256"] or render.get("dependency_sha256")!=inputs["dependencies"]["sha256"]:
                errors.append("Preparation/render dependency identity mismatch")
            if render.get("geothermal_source_sha256")!=inputs["prepared"]["sha256"]:
                errors.append("Render was not made from this prepared revision")
            if render.get("geothermal_render_generator_sha256")!=inputs["renderer"]["sha256"]:
                errors.append("Render generator provenance mismatch")
            if inventory.get("sha256")!=inputs["prepared"]["sha256"]:
                errors.append("Inventory was not made from this prepared revision")
            actual={mesh["name"]+":"+part["sha256"] for mesh in inventory["meshes"] for part in mesh["components"]}
            if actual!={part.get("inventory_id") for part in record.get("components",[])}:
                errors.append("Every inventory-bound geometric island must be classified")
            evaluated={mesh["name"]+":"+part["sha256"] for mesh in inventory["meshes"] for part in mesh.get("evaluated_components",[])}
            if inventory.get("pose") is None or not evaluated:
                errors.append("Pose-bound evaluated inventory is required")
            if evaluated!={identity for part in record.get("components",[]) for identity in part.get("evaluated_ids",[])}:
                errors.append("Every evaluated component must map to an inspected component")
        except (OSError,ValueError,KeyError,TypeError) as error:
            errors.append("Invalid dependency manifest: "+str(error))
    identity=hashlib.sha256(json.dumps(inputs,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    if record.get("revision")!=identity:
        errors.append("Revision must equal the complete input identity")
    coverage={}
    for name,item in evidence.items():
        try:
            provenance=json.loads((root/item["provenance"]).read_text())
            if provenance.get("input_identity")!=identity or provenance.get("outputs",{}).get(item["path"])!=item["sha256"]:
                errors.append(f"{name}: evidence belongs to different inputs or output bytes")
            coverage[name]=provenance.get("coverage",{}).get(item["path"],{})
            if item.get("kind")=="image":
                from PIL import Image
                with Image.open(root/item["path"]) as image:
                    image.verify()
            elif item.get("kind")=="native-report":
                native=json.loads((root/item["path"]).read_text())
                assertions=native.get("checks",native.get("assertions",[]))
                if not native.get("passed") or native.get("engine",native.get("engine_version"))!="2.1.24" or not assertions or not all(check.get("passed") for check in assertions):
                    errors.append(f"{name}: incomplete or failing native behavioral report")
            else:
                errors.append(f"{name}: unsupported acceptance evidence kind")
        except (OSError,ValueError,KeyError,TypeError) as error:
            errors.append(f"{name}: invalid evidence provenance: {error}")
    def references(ids, label):
        if not ids or any(value not in evidence for value in ids):
            errors.append(f"{label}: missing evidence references")
    expected = record.get("mesh_inventory", [])
    components = record.get("components", [])
    covered = [part.get("mesh") for part in components]
    if not expected or set(expected) != set(covered):
        errors.append("Every imported and generated mesh must be accounted for")
    if len({part.get("id") for part in components}) != len(components):
        errors.append("Duplicate component identities")
    for component in components:
        errors.extend(component_errors(component))
        if component.get("role") in {"structural","moving","emissive"} and component.get("support") not in ({part.get("id") for part in components}-{component.get("id")})|{"ground"}:
            errors.append(f"{component.get('id')}: support is not an inventoried component or ground")
        references(component.get("evidence"), component.get("id", "component"))
        for joint in component.get("joints", []):
            references(joint.get("evidence"), "joint")
    for name in CATEGORIES:
        category = record.get("categories", {}).get(name, {})
        if category.get("verdict") != "pass":
            errors.append(f"{name}: not accepted")
        expected = required.get(name, [])
        views = category.get("views", {})
        if not expected or set(expected) != set(views):
            errors.append(f"{name}: incomplete required view matrix")
        for view in expected:
            result = views.get(view, {})
            if result.get("verdict") != "pass":
                errors.append(f"{name}/{view}: not inspected and accepted")
            references(result.get("evidence"), f"{name}/{view}")
            valid=[ref for ref in result.get("evidence",[]) if view in coverage.get(ref,{}).get(name,[])]
            kind="native-report" if name=="native-connectivity" else "image"
            if not any(evidence.get(ref,{}).get("kind")==kind for ref in valid):
                errors.append(f"{name}/{view}: no capture/report actually covers this view")
    for finding in record.get("findings", []):
        if finding.get("status") not in {"resolved", "intentional-exception"}:
            errors.append(f"Unresolved finding {finding.get('id')}")
        if not finding.get("resolution"):
            errors.append(f"Finding {finding.get('id')} lacks correction or exception rationale")
        references(finding.get("evidence"), "finding")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[4])
    args = parser.parse_args()
    errors = validate(json.loads(args.record.read_text(encoding="utf-8")), args.root)
    print(json.dumps({"passed": not errors, "errors": errors}, indent=2))
    raise SystemExit(bool(errors))


if __name__ == "__main__":
    main()
