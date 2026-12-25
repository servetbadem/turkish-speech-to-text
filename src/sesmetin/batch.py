"""Resumable local directory transcription."""

import argparse
import json
import os
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

from .export import render
from .transcription import transcribe

MEDIA = {
    ".wav",
    ".flac",
    ".ogg",
    ".mp3",
    ".m4a",
    ".aac",
    ".opus",
    ".mp4",
    ".webm",
    ".mkv",
    ".mov",
}


def publish(path, text):
    # Link only after a complete write. Never overwrite another process's output.
    with NamedTemporaryFile(
        dir=path.parent, delete=False, mode="w", encoding="utf8"
    ) as tmp:
        name = Path(tmp.name)
        try:
            tmp.write(text)
            tmp.close()
            os.link(name, path)
        finally:
            tmp.close()
            name.unlink(missing_ok=True)


def process(folder, output, fmt="json", prompt="", recursive=False):
    files = folder.rglob("*") if recursive else folder.iterdir()
    for path in sorted(files):
        if not path.is_file() or path.is_symlink() or path.suffix.lower() not in MEDIA:
            continue
        relative = path.relative_to(folder)
        dest = output / relative.parent / (path.name + "." + fmt)
        row = {"file": str(relative)}
        if dest.exists():
            yield {**row, "state": "skipped"}
            continue
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with path.open("rb") as source:
                result = transcribe(source, prompt=prompt)
            publish(dest, render(result, fmt))
            yield {
                **row,
                "state": "completed",
                "duration": result["duration"],
                "elapsed": result["elapsed"],
                "segments": len(result["segments"]),
            }
        except Exception as exc:  # noqa: BLE001 - report independent failures and continue
            yield {**row, "state": "failed", "reason": str(exc)}


def main():
    parser = argparse.ArgumentParser(
        description="Dizindeki kayıtları sırayla dönüştürür."
    )
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument(
        "-f", "--format", choices=["txt", "srt", "vtt", "json"], default="json"
    )
    parser.add_argument("--recursive", action="store_true")
    parser.add_argument("--prompt", default="")
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error("Kaynak klasör bulunamadı.")
    counts = {"completed": 0, "skipped": 0, "failed": 0}
    for row in process(
        args.folder, args.output, args.format, args.prompt, args.recursive
    ):
        counts[row["state"]] += 1
        print(json.dumps(row), flush=True)
    print(json.dumps(counts), file=sys.stderr)
    return int(counts["failed"] > 0)
