"""Acquire the licensed portable 2.1.24 client for private multiplayer acceptance.

The official download API uses existing FACTORIO_USERNAME/FACTORIO_TOKEN values.
URLs, credentials and response headers are excluded from diagnostics and receipts.
The repository development profile retains its own engine selection.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "output/geothermal-multiplayer-engine-2.1.24"
ENDPOINT = "https://factorio.com/get-download/2.1.24/expansion/win64-manual"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--artifact-run", help="Protected artifact registry ID for this acquisition")
    arguments = parser.parse_args()
    if not arguments.download:
        print(json.dumps({"endpoint": ENDPOINT, "output": str(OUTPUT),
            "required_environment": ["FACTORIO_USERNAME", "FACTORIO_TOKEN"],
            "documentation": "https://wiki.factorio.com/Download_API"}))
        return
    if not arguments.artifact_run:
        raise RuntimeError("Register the protected artifact directory before acquisition")
    if OUTPUT.is_junction() or OUTPUT.is_symlink():
        raise RuntimeError("The historical engine is archived; reuse it read-only instead of extracting over the archive")
    registry = ROOT / ".factorio-qc/housekeeping" / (arguments.artifact_run + ".json")
    record = json.loads(registry.read_text(encoding="utf-8-sig"))
    assert record["classification"] == "protected-evidence"
    assert record["status"] == "running" and record["task_open"], "Acquisition requires an active registration"
    assert (ROOT / record["payload_path"]).resolve() == OUTPUT.resolve()
    if shutil.disk_usage(OUTPUT).free < 10 * 1024**3:
        raise RuntimeError("Insufficient free space for the portable engine and reserve")
    archive = OUTPUT / "factorio-space-age_win64_2.1.24.zip"
    if not archive.exists():
        authentication = urllib.parse.urlencode({
            "username": os.environ["FACTORIO_USERNAME"],
            "token": os.environ["FACTORIO_TOKEN"],
        })
        request = urllib.request.Request(ENDPOINT + "?" + authentication,
            headers={"User-Agent": "ESIR-native-acceptance", "Accept": "application/octet-stream"})
        partial = archive.with_suffix(".partial")
        with urllib.request.urlopen(request, timeout=180) as response, partial.open("wb") as target:
            copied = 0
            while block := response.read(8*1024*1024):
                target.write(block)
                copied += len(block)
                if copied % (256*1024*1024) == 0:
                    print(json.dumps({"downloaded_bytes": copied}), flush=True)
        with zipfile.ZipFile(partial) as package:
            assert package.testzip() is None, "Invalid downloaded archive"
        partial.replace(archive)
    with zipfile.ZipFile(archive) as package:
        base_paths = [name for name in package.namelist() if name.endswith("/data/base/info.json")]
        assert len(base_paths)==1, "Expected one official base package"
        engine_root = base_paths[0].removesuffix("/data/base/info.json")
        info = json.loads(package.read(base_paths[0]))
        assert info["version"] == "2.1.24", "Unexpected base version"
        for member in package.infolist():
            destination = (OUTPUT / member.filename).resolve()
            assert destination.is_relative_to(OUTPUT.resolve()), "Unsafe archive member"
        package.extractall(OUTPUT)
    engine = OUTPUT / engine_root / "bin/x64/factorio.exe"
    probe = subprocess.run([str(engine), "--version"], capture_output=True, text=True, timeout=30)
    assert probe.returncode == 0 and "Version: 2.1.24 " in probe.stdout, "Executable version mismatch"
    assert "steam" not in probe.stdout.lower(), "Portable download still reports a Steam build"
    receipt = {"engine": str(engine), "version": probe.stdout.strip(),
        "engine_sha256": hashlib.sha256(engine.read_bytes()).hexdigest(),
        "endpoint": ENDPOINT, "archive_bytes": archive.stat().st_size}
    with archive.open("rb") as source:
        receipt["archive_sha256"] = hashlib.file_digest(source, "sha256").hexdigest()
    (OUTPUT / "acquisition.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps(receipt))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Download exception strings can contain authenticated URLs.
        failure = {"failed": True, "error_type": type(error).__name__}
        if isinstance(error, urllib.error.HTTPError):
            failure["http_status"] = error.code
        print(json.dumps(failure))
        raise SystemExit(1) from None
