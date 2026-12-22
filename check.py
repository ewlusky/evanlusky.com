#!/usr/bin/env python3
"""The whole check. Exit code 0 is a pass. Runs every test/test_*.py with this Python.
With no test at all it fails: the first job in a new project is a test that can fail."""
import subprocess, sys
from pathlib import Path

tests = sorted((Path(__file__).resolve().parent / "test").glob("test_*.py"))
if not tests:
    sys.exit("no test yet: write test/test_SOMETHING.py first")
bad = [t.name for t in tests if subprocess.run([sys.executable, str(t)]).returncode]
print("%d of %d passed" % (len(tests) - len(bad), len(tests)) + ("; failed: " + ", ".join(bad) if bad else ""))
sys.exit(1 if bad else 0)
