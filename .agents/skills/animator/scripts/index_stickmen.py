#!/usr/bin/env python3
"""
index_stickmen.py - Deprecated wrapper; Sep 30 - 13_12 is now strictly the Narrator Pose Library.
Delegates directly to index_narrator.py -> global_assets/narrator_poses/.
"""
import os
import sys

_SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPT_DIR not in sys.path:
    sys.path.insert(0, _SCRIPT_DIR)

from index_narrator import main

if __name__ == "__main__":
    main()
