"""Bounded PCM decoding shared by HTTP and CLI."""

import av
import numpy as np

RATE = 16000
MAX_SECONDS = 1800
MAX_BYTES = 200 * 1024**2


class AudioError(ValueError):
    pass


def prepare(source, normalize=True, *, metrics=None):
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
    if metrics is not None:
        extreme = np.count_nonzero(samples >= 0.999) + np.count_nonzero(
            samples <= -0.999
        )
        metrics["near_full_scale_pct"] = round(100 * extreme / len(samples), 3)
    samples -= samples.mean()
    peak = float(np.abs(samples).max())
    if peak < 0.0001:
        raise AudioError("Kayıtta duyulabilir ses bulunamadı.")
    gain = min(4, 0.95 / peak) if normalize else 1
    if metrics is not None:
        rms = float(np.linalg.norm(samples)) / len(samples) ** 0.5
        metrics["rms_dbfs"] = round(float(20 * np.log10(rms)), 1)
        metrics["gain"] = round(gain, 3)
    samples *= gain
    return samples.clip(-1, 1, out=samples)
