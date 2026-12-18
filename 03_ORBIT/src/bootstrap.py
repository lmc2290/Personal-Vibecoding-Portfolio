"""Resolve bundled numeric dependencies without global installations."""
import sys
from pathlib import Path
VENDOR=Path(__file__).parent/'vendor'
if VENDOR.exists() and str(VENDOR) not in sys.path:
    sys.path.insert(0,str(VENDOR))
