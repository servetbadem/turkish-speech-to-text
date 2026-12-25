import argparse
from pathlib import Path

from .export import render
from .transcription import transcribe


def main():
    p = argparse.ArgumentParser(description="Türkçe ses kaydını metne dönüştür")
    p.add_argument("file", type=Path)
    p.add_argument(
        "-f", "--format", choices=["txt", "json", "srt", "vtt"], default="txt"
    )
    p.add_argument("-o", "--output", type=Path)
    p.add_argument("--prompt", default="")
    p.add_argument("--no-vad", action="store_true")
    p.add_argument("--no-normalize", action="store_true")
    args = p.parse_args()
    try:
        with args.file.open("rb") as stream:
            result = render(
                transcribe(stream, not args.no_normalize, not args.no_vad, args.prompt),
                args.format,
            )
        if args.output:
            with args.output.open("x", encoding="utf8") as out:
                out.write(result)
        else:
            print(result)
    except (ValueError, OSError, RuntimeError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
