#!/usr/bin/env python3
"""Deprecated alias for viewport_audit.py (renamed 2026-12-22: the script audits ALL
viewports — mobile portrait/landscape AND desktop — not just mobile). Kept so existing
commands keep working; delegates argv and exit code unchanged."""
import os
import runpy
import sys

sys.argv[0] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "viewport_audit.py")
runpy.run_path(sys.argv[0], run_name="__main__")
