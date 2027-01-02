#!/usr/bin/env python3
"""Compatibility entry point for Yoru Settings."""
import os
import sys
from pathlib import Path

os.execv(sys.executable, [sys.executable, str(Path(__file__).with_name("install.py")), "--settings"])
