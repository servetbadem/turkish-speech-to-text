"""Türkçe konuşma tanıma."""

import os
import sys
from pathlib import Path

# Python on Windows isolates DLL search paths for native extension modules.
if sys.platform == "win32" and (Path(sys.prefix) / "msvcp140.dll").exists():
    _runtime = os.add_dll_directory(sys.prefix)
