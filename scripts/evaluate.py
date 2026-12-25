"""Compare UTF-8 Turkish reference and hypothesis transcripts."""

import argparse
import re
from pathlib import Path


def normalize(text):
    return " ".join(
        re.findall(r"\w+", text.translate(str.maketrans("İI", "iı")).lower())
    )


def error_rate(reference, prediction):
    if not reference:
        raise ValueError("Boş referans")
    from rapidfuzz.distance import Levenshtein

    return Levenshtein.distance(reference, prediction) / len(reference)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("reference", type=Path)
    parser.add_argument("prediction", type=Path)
    args = parser.parse_args()
    ref, hyp = [
        normalize(p.read_text(encoding="utf-8-sig"))
        for p in (args.reference, args.prediction)
    ]
    print(
        f"WER {error_rate(ref.split(), hyp.split()):.2%} | CER {error_rate(ref, hyp):.2%}"
    )
