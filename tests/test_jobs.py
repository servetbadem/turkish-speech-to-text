from io import BytesIO
from threading import Event, Lock
from time import monotonic, sleep

import pytest
from fastapi.testclient import TestClient

from sesmetin import api, batch, jobs
from sesmetin.audio import AudioError


def wait(predicate):
    end = monotonic() + 4
    while monotonic() < end:
        if predicate():
            return
        sleep(0.01)
    pytest.fail("timeout")


def test_queue_limits_and_cancel(monkeypatch):
    gate = Event()
    entered = Event()

    def fake(source, report):
        entered.set()
        gate.wait(3)
        report("transcribing", 50)
        return {}

    monkeypatch.setattr(jobs, "transcribe", fake)
    q = jobs.JobQueue(Lock(), limit=2)
    a = q.submit(BytesIO())
    assert entered.wait(2)
    b = q.submit(BytesIO())
    with pytest.raises(jobs.QueueFull):
        q.submit(BytesIO())
    assert q.delete(b) and q.delete(a)
    gate.set()
    wait(lambda: q.active == 0)
    assert q.get(a) is None and q.get(b) is None


def test_failure_recovery_and_expiry(monkeypatch):
    def fake(source, report):
        if source.read() == b"bad":
            raise AudioError("bozuk")
        return {"text": "ok"}

    monkeypatch.setattr(jobs, "transcribe", fake)
    q = jobs.JobQueue(Lock(), ttl=0.4)
    a = q.submit(BytesIO(b"bad"))
    b = q.submit(BytesIO(b"ok"))
    wait(lambda: q.active == 0)
    assert q.get(a)["state"] == "failed"
    assert q.get(b, True)["result"]["text"] == "ok"
    wait(lambda: q.get(b) is None)


def test_job_api(monkeypatch):
    monkeypatch.setattr(jobs, "transcribe", lambda *a, **kw: {"text": "Merhaba"})
    c = TestClient(api.app)
    r = c.post("/api/v1/jobs", files={"file": ("a", b"abc")})
    assert r.status_code == 202
    path = "/api/v1/jobs/" + r.json()["id"]
    wait(lambda: c.get(path).json()["state"] == "completed")
    assert "result" not in c.get(path).json()
    assert c.get(path + "?result=true").json()["result"]["text"] == "Merhaba"
    assert c.delete(path, headers={"origin": "https://example.com"}).status_code == 403
    assert c.delete(path).status_code == 200
    assert c.get(path).status_code == 404


def test_batch(tmp_path, monkeypatch):
    def fake(source, **kwargs):
        if not source.read():
            raise AudioError("bozuk")
        return {"text": "İzmir", "duration": 1, "elapsed": 2, "segments": []}

    monkeypatch.setattr(batch, "transcribe", fake)
    sub = tmp_path / "ders"
    sub.mkdir()
    for name in ["a.wav", "b.wav", "b.mp3"]:
        (sub / name).write_bytes(b"" if name.startswith("a") else b"ok")
    out = tmp_path / "out"

    def run():
        return [r["state"] for r in batch.process(tmp_path, out, "txt", recursive=True)]

    assert run() == ["failed", "completed", "completed"]
    assert (out / "ders/b.wav.txt").read_text(encoding="utf8") == "İzmir"
    assert run() == ["failed", "skipped", "skipped"]
