import io
import wave

import numpy as np
import pytest
from fastapi.testclient import TestClient

from sesmetin import api, audio
from sesmetin.export import render, stamp

client = TestClient(api.app)


def recording(silent=False):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as f:
        f.setparams((2, 2, 44100, 0, "NONE", ""))
        tone = np.sin(np.arange(44100) * 0.1) * (0 if silent else 10000)
        f.writeframes(np.repeat(tone, 2).astype("<i2").tobytes())
    return buf


def test_resample():
    a = audio.prepare(recording())
    assert a.shape == (16000,) and abs(a.mean()) < 0.001
    assert 0.94 < float(abs(a).max()) < 0.96


def test_silence():
    with pytest.raises(audio.AudioError, match="duyulabilir"):
        audio.prepare(recording(True))


def test_limits(monkeypatch):
    monkeypatch.setattr(audio, "MAX_SECONDS", 0.5)
    with pytest.raises(audio.AudioError, match="dakika"):
        audio.prepare(recording())
    monkeypatch.setattr(audio, "MAX_BYTES", 1)
    with pytest.raises(audio.AudioError, match="MiB"):
        audio.prepare(recording())


def test_invalid():
    assert (
        client.post(
            "/api/v1/transcriptions", files={"file": ("a.wav", b"bad")}
        ).status_code
        == 422
    )


def test_busy():
    with api.busy:
        assert (
            client.post(
                "/api/v1/transcriptions", files={"file": ("a", b"a")}
            ).status_code
            == 429
        )


def test_http(monkeypatch):
    def fake(file, normalize, vad, prompt):
        assert not vad and normalize and prompt == "İzmir"
        return {"text": "İzmir"}

    monkeypatch.setattr(api, "transcribe", fake)
    assert client.post(
        "/api/v1/transcriptions",
        files={"file": ("a", b"1")},
        data={"vad": "false", "prompt": "İzmir"},
    ).json() == {"text": "İzmir"}
    assert client.get("/health").json()["busy"] is False
    assert "SesMetin" in client.get("/").text


def test_origin():
    assert (
        client.post(
            "/api/v1/transcriptions", headers={"origin": "https://example.org"}
        ).status_code
        == 403
    )


def test_subtitles():
    data = {"text": "Şişli", "segments": [{"start": 0, "end": 1.125, "text": "Şişli"}]}
    assert stamp(3599.9999, "srt") == "01:00:00,000"
    assert render(data, "srt") == "1\n00:00:00,000 --> 00:00:01,125\nŞişli\n\n"
    assert render(data, "vtt").startswith("WEBVTT\n\n00:00:00.000")
    assert "Şişli" in render(data, "json")
    assert render(data, "txt") == "Şişli"


def test_uploaded_stream(monkeypatch):
    from types import SimpleNamespace

    from sesmetin import transcription

    class Stub:
        def transcribe(self, samples, **options):
            assert len(samples) == 16000 and options["language"] == "tr"
            return [SimpleNamespace(text=" Türkçe", words=[], start=0, end=1)], None

    monkeypatch.setattr(transcription, "engine", Stub)
    r = client.post(
        "/api/v1/transcriptions", files={"file": ("ses.wav", recording().getvalue())}
    )
    assert r.json()["text"] == "Türkçe"


def test_input_metrics_before_gain():
    metrics = {}
    audio.prepare(recording(), metrics=metrics)
    assert -14 < metrics["rms_dbfs"] < -12
    assert metrics["near_full_scale_pct"] == 0
    assert 3 < metrics["gain"] < 3.2
