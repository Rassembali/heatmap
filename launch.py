#!/usr/bin/env python3
"""
Hetmaps CV — main launcher.

Run this script to open the graphical launcher window where you can
browse for your video, floor plan, model, and calibration file,
then start either the calibration editor or the live-overlay pipeline.

Usage:
    .\.venv\Scripts\python.exe launch.py
"""

from hetmaps_cv.tools.launcher import run_launcher

if __name__ == "__main__":
    run_launcher()
