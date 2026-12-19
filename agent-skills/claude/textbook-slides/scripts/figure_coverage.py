#!/usr/bin/env python3
"""Deprecated alias: figure check only. Use check_coverage.py (figures and tables)."""
import os
import sys

sys.argv.append("--figures-only")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_coverage import main  # noqa: E402

main()
