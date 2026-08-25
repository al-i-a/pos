"""
main.py (project root)

Thin launcher so the app can be run as `python main.py` from the project
root, and so PyInstaller has a single obvious entry-point file to point
at later. All real logic lives under app/.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.main import main

if __name__ == "__main__":
    main()
