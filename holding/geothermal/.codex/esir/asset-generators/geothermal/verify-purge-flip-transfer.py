"""Compatibility entry point for the shared clean-Blender FLIP verifier."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'.codex/skills/esir-asset-pipeline/scripts/flip'))
from verify_transfer import main
main()
