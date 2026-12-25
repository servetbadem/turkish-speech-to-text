import os
import time
from functools import lru_cache

from .audio import RATE, prepare

MODEL = os.getenv("STT_MODEL", "base")
DEVICE = os.getenv("STT_DEVICE", "cpu")


@lru_cache(maxsize=1)
def engine():
    from faster_whisper import WhisperModel

    return WhisperModel(
        MODEL,
        device=DEVICE,
        compute_type=os.getenv("STT_COMPUTE", "int8" if DEVICE == "cpu" else "float16"),
        local_files_only=os.getenv("STT_OFFLINE") == "1",
    )


def transcribe(source, normalize=True, vad=True, prompt=""):
    start = time.monotonic()
    audio = prepare(source, normalize)
    iterator, _ = engine().transcribe(
        audio,
        language="tr",
        task="transcribe",
        vad_filter=vad,
        word_timestamps=True,
        initial_prompt=prompt.strip() or None,
        condition_on_previous_text=False,
        beam_size=5,
    )
    segments = [
        {
            "start": s.start,
            "end": s.end,
            "text": s.text.strip(),
            "words": [
                {
                    "start": w.start,
                    "end": w.end,
                    "word": w.word.strip(),
                    "probability": w.probability,
                }
                for w in s.words or []
            ],
        }
        for s in iterator
        if s.text.strip()
    ]
    return {
        "language": "tr",
        "model": os.path.basename(MODEL),
        "duration": round(len(audio) / RATE, 3),
        "elapsed": round(time.monotonic() - start, 3),
        "text": " ".join(s["text"] for s in segments),
        "segments": segments,
    }
