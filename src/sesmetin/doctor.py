"""Dependency diagnostics without network requests or model loading."""

import importlib
import platform
import sys
from importlib.metadata import version

from .transcription import DEVICE, MODEL


def main():
    print(
        f"Python {platform.python_version()} | {platform.system()} {platform.machine()}"
    )
    print(f"Model {MODEL} | Cihaz {DEVICE}")
    failures = 0
    for module in (
        "av",
        "numpy",
        "ctranslate2",
        "onnxruntime",
        "faster_whisper",
        "fastapi",
        "uvicorn",
    ):
        try:
            importlib.import_module(module)
            print(f"[OK] {module} {version(module)}")
        except Exception as exc:  # noqa: BLE001 - report independent failures and continue
            failures += 1
            print(f"[HATA] {module}: {exc}", file=sys.stderr)
    if not failures:
        print("Bağımlılıklar yüklü. Model ve donanım için kısa bir sesle deneyin.")
    return int(bool(failures))
