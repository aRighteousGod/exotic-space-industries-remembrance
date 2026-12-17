"""Compatibility adapter for the retained native endpoint diagnostic."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'.codex/esir/asset-generators/geothermal'))
from spine_alpha import stage
