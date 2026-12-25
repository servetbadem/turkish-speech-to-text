"""Bounded PCM decoding shared by HTTP and CLI."""

import av
import numpy as np

RATE = 16000
MAX_SECONDS = 1800
MAX_BYTES = 200 * 1024**2


class AudioError(ValueError):
    pass


def prepare(source, normalize=True):
    source.seek(0, 2)
    if source.tell() > MAX_BYTES:
        raise AudioError("Dosya 200 MiB sınırını aşıyor.")
    source.seek(0)
    pcm = bytearray()
    converter = av.AudioResampler(format="s16", layout="mono", rate=RATE)

    def append(frame):
        for item in converter.resample(frame):
            if len(pcm) + item.samples * 2 > MAX_SECONDS * RATE * 2:
                raise AudioError("Kayıt 30 dakikayı aşıyor.")
            pcm.extend(item.to_ndarray().tobytes())

    try:
        with av.open(source, mode="r", options={"protocol_whitelist": "pipe"}) as media:
            if not media.streams.audio:
                raise AudioError("Ses kanalı bulunamadı.")
            for frame in media.decode(audio=0):
                frame.pts = None
                append(frame)
            append(None)
    except AudioError:
        raise
    except (av.error.FFmpegError, ValueError, EOFError, OverflowError) as exc:
        raise AudioError("Ses okunamadı. WAV veya MP3 deneyin.") from exc
    if len(pcm) < RATE // 2:
        raise AudioError("En az 0,25 saniyelik bir kayıt seçin.")
    samples = np.frombuffer(pcm, dtype="<i2").astype("float32")
    samples /= 32768
    samples -= samples.mean()
    peak = float(np.abs(samples).max())
    if peak < 0.0001:
        raise AudioError("Kayıtta duyulabilir ses bulunamadı.")
    if normalize:
        samples *= min(4, 0.95 / peak)
    return samples.clip(-1, 1)
