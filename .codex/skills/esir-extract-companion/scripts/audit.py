"""Inventory feature references in a Factorio checkout without writing to it."""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path


TEXT = {".lua", ".json", ".cfg", ".md", ".txt", ".py", ".ps1", ".psm1",
        ".yaml", ".yml", ".toml", ".sh"}
MEDIA = {".png", ".jpg", ".jpeg", ".webp", ".dds", ".ogg", ".wav", ".flac",
         ".blend", ".glb", ".gltf", ".svg", ".mp4", ".webm"}
EXCLUDES = "!**/{output,outputs,temp,tmp,build,dist,target,releases,Render,node_modules,__pycache__}/**"
# Hints for a line in an already identified feature file. The first match groups the evidence.
SIGNALS = [
    ("Storage and migration", r"\bstorage(?:\.|\[)|\btransfer\.(?:encode|decode)\b|[\"']initialize[\"']|\badopt_from\b|\bprevious_tag\b"),
    ("GUI and circuits", r"\b(?:on_gui_\w+|get_wire_connector|wire_connector_id|circuit_connector|open_gui)\b|\.gui(?:\.|\[)"),
    ("Research and progression", r"\b(?:technolog(?:y|ies)|research(?:ed)?|on_research_\w+|set_force_modifier)\b"),
    ("Scheduling and dispatch", r"\b(?:on_tick|on_nth_tick|updater|has_tick_work|has_work|ei_maxEntityUpdates)\b|[\"']step[\"']"),
    ("Prototypes and registration", r"\bdata[:.]extend\b|\bdata\.raw\b|\.register\s*\(|\bplace_result\b"),
    ("Public API and dependencies", r"\bremote\.(?:call|add_interface|interfaces)\b|\brequire\s*\(?\s*[\"']__"),
    ("Assets", r"__(?:/|\\)(?:graphics|sounds)/|\b(?:filename|filenames|icon|icons|sound)\s*="),
]
SIGNALS = [(group, re.compile(pattern, re.I)) for group, pattern in SIGNALS]
IMPORT = re.compile(r"""^\s*local\s+(\w+)\s*=\s*require\s*\(?\s*["']([^"']+)["']""")
DYNAMIC = re.compile(r"(?<!\.)\.\.(?!\.)|\bstring\.format\s*\(")


def literal_pattern(terms):
    # All punctuation is literal except that '-' and '_' are interchangeable.
    return re.compile("|".join("[-_]".join(re.escape(part) for part in re.split("[-_]", term))
                               for term in terms), re.I)


def files(root):
    roots = ["."]
    if (root / ".codex/esir").is_dir():
        roots.append(".codex/esir")
    cmd = ["rg", "--files", "--null", "--no-config", "--no-ignore-parent", "--no-require-git",
           "--glob", EXCLUDES, "--glob", "!.codex/esir/handoffs/**", "--", *roots]
    result = subprocess.run(cmd, cwd=root, capture_output=True)
    if result.returncode not in (0, 1) or result.stderr:
        raise OSError(result.stderr.decode(errors="replace").strip() or "rg file inventory failed")
    return sorted({Path(os.fsdecode(name)) for name in result.stdout.split(b"\0") if name},
                  key=Path.as_posix)


def file_group(path):
    parts = set(path.parts)
    if parts & {"tests", "qc", "scenarios", "examples", "native-tests"} or path.name == "test-suites.json":
        return "Tests and examples"
    if "locale" in parts:
        return "Locale"
    if "migrations" in parts:
        return "Storage and migration"
    if path.suffix.lower() in MEDIA or parts & {"graphics", "models", "sounds", "asset-generators", "art"}:
        return "Assets"
    if path.name == "info.json" or path.name.startswith("settings") or path.name == "factorio-development.json":
        return "Public API and dependencies"
    if "prototypes" in parts or path.name.startswith(("data.", "data-")):
        return "Prototypes and registration"
    if path.name == "control.lua":
        return "Scheduling and dispatch"
    if path.suffix.lower() == ".md":
        return "Documentation"
    return "Other source references"


def companion_manifest(root):
    manifests = [root / "info.json"] if (root / "info.json").is_file() else sorted(root.glob("*/info.json"))
    if len(manifests) == 1:
        name = json.loads(manifests[0].read_text(encoding="utf-8-sig"))["name"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"Invalid mod name in {manifests[0]}")
        return name, manifests[0].parent
    return None, None


def scan(root, terms, feature, pack):
    groups = {}

    def add(group, path, number, kind, excerpt, review=None):
        hit = {"path": path.as_posix(), "line": number, "kind": kind, "excerpt": excerpt}
        if review:
            hit["review"] = review
        groups.setdefault(group, []).append(hit)

    for path in files(root):
        suffix = path.suffix.lower()
        if suffix not in TEXT and suffix not in MEDIA:
            continue
        # Ignore the installable folder's own name when testing whether a filename
        # identifies the feature. A companion can contain several independent features.
        absolute = root / path
        in_pack = pack is not None and absolute.is_relative_to(pack)
        inside = absolute.relative_to(pack) if in_pack else path
        named = bool(feature.search(inside.as_posix()))
        group = file_group(path)
        if named:
            add(group, path, None, "path", "", "check asset consumers" if group == "Assets" else None)
        if suffix not in TEXT:
            continue
        contextual = suffix == ".lua" and (named or in_pack)
        content = absolute.read_text(encoding="utf-8-sig", errors="replace")
        if not contextual and not terms.search(content):
            continue
        lines = content.splitlines()
        aliases = set()
        if suffix == ".lua":
            for line in lines:
                binding = IMPORT.match(line)
                if binding and terms.search(binding[2]):
                    aliases.add(binding[1])
        calls = re.compile(r"\b(?:" + "|".join(sorted(aliases)) + r")[.:]\w+") if aliases else None
        for number, line in enumerate(lines, 1):
            match = terms.search(line)
            alias_call = calls.search(line) if calls else None
            if not match and not alias_call and not contextual:
                continue
            code = suffix == ".lua" and not line.lstrip().startswith("--")
            signal = next((g for g, pattern in SIGNALS if pattern.search(line)), None) if code else None
            if not (match or alias_call or signal):
                continue
            if match:
                kind = "literal"
            elif alias_call:
                kind = "import alias"
            else:
                kind = "feature-file hint" if named else "companion-file hint"
            category = group if group in ("Tests and examples", "Storage and migration") else signal or group
            review = []
            if code and DYNAMIC.search(line):
                review.append("trace constructed value")
            if category == "Assets" or re.search(r"\.(?:png|ogg|wav|glb|blend)\b", line, re.I):
                review.append("check asset consumers")
            anchor = match or alias_call
            start = max(0, anchor.start() - 72) if anchor else 0
            excerpt = line[start:start + 220].strip()
            add(category, path, number, kind, excerpt, ", ".join(review) or None)
    return dict(sorted(groups.items()))


def show_text(report):
    print("Search terms: " + ", ".join(report["terms"]))
    for label, result in report["roots"].items():
        print(f"\n{label}  {result['directory']}")
        if not result["groups"]:
            print("  No matches. Try another spelling, prototype ID or module name.")
        for group, hits in result["groups"].items():
            # Show one useful anchor per file in the compact view.
            by_path = {}
            for hit in hits:
                first = by_path.get(hit["path"])
                if first is None or anchor_rank(hit) < anchor_rank(first):
                    by_path[hit["path"]] = hit
            print(f"\n  {group} ({len(by_path)} files, {len(hits)} findings)")
            for hit in list(by_path.values())[:8]:
                location = hit["path"]
                if hit["line"] is not None:
                    location += f":{hit['line']}"
                detail = ", " + hit["review"] if "review" in hit else ""
                print(f"    {location}  [{hit['kind']}{detail}] {hit['excerpt']}")
            if len(by_path) > 8:
                print(f"    ... {len(by_path) - 8} more files")
    for note in report["review"]:
        print("\n" + note)


def anchor_rank(hit):
    if hit["line"] is None:
        return 3
    if hit["excerpt"].startswith("--"):
        return 2
    return 1 if hit["kind"].endswith("hint") else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="host checkout (default: current directory)")
    parser.add_argument("--term", action="append", required=True, help="literal feature name or ID; repeat for aliases")
    parser.add_argument("--companion", type=Path, help="optional sibling checkout or installable mod directory")
    parser.add_argument("--json", action="store_true", help="emit all grouped findings as JSON")
    args = parser.parse_args()
    terms = list(dict.fromkeys(term.strip() for term in args.term))
    if not all(terms):
        parser.error("--term must contain a nonblank feature name or ID")
    roots = {"repo": args.repo.resolve()}
    if args.companion:
        roots["companion"] = args.companion.resolve()
    for root in roots.values():
        if not root.is_dir():
            parser.error(f"Directory does not exist: {root}")
    review = ["Trace constructed identifiers through their configuration and final prototypes. "
              "Check direct and shared asset consumers before moving any files. "
              "Use --json for all locations, evidence kinds and per-hit review flags."]
    try:
        mod_id, pack = companion_manifest(roots["companion"]) if args.companion else (None, None)
        if args.companion and not mod_id:
            review.append("No unique companion mod manifest was found. Supply its ID as an additional --term.")
        search_terms = list(dict.fromkeys(terms + ([mod_id] if mod_id else [])))
        feature, pattern = literal_pattern(terms), literal_pattern(search_terms)
        results = {label: {"directory": str(root), "groups": scan(root, pattern, feature, pack if label == "companion" else None)}
                   for label, root in roots.items()}
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(2, f"Audit failed: {exc}\n")
    report = {"terms": search_terms, "roots": results, "review": review}
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        show_text(report)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    main()
