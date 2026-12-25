"""Single-process FIFO with bounded uploads and ephemeral results."""

import secrets
import shutil
from collections import deque
from dataclasses import dataclass, field
from tempfile import TemporaryFile
from threading import Event, Lock, Thread, Timer
from typing import BinaryIO

from .audio import AudioError
from .transcription import transcribe


class QueueFull(Exception):
    pass


class Cancelled(Exception):
    pass


@dataclass
class Job:
    stream: BinaryIO
    options: tuple
    id: str = field(default_factory=lambda: secrets.token_urlsafe(24))
    state: str = "queued"
    progress: int = 0
    result: dict | None = None
    error: str | None = None
    cancelled: Event = field(default_factory=Event)
    timer: Timer | None = None


class JobQueue:
    def __init__(self, model_lock, limit=3, ttl=900):
        self.model_lock = model_lock
        self.limit = limit
        self.ttl = ttl
        self.lock = Lock()
        self.pending = deque()
        self.jobs = {}
        self.running = False
        self.active = 0

    def submit(self, source, *options):
        with self.lock:
            if self.active >= self.limit or len(self.jobs) >= 32:
                raise QueueFull
            self.active += 1
        try:
            stream = TemporaryFile()  # noqa: SIM115 - ownership passes to the worker
            try:
                source.seek(0)
                shutil.copyfileobj(source, stream, 1024 * 1024)
                stream.seek(0)
            except Exception:
                stream.close()
                raise
        except Exception:
            with self.lock:
                self.active -= 1
            raise
        job = Job(stream, options)
        with self.lock:
            self.jobs[job.id] = job
            self.pending.append(job)
            if not self.running:
                self.running = True
                Thread(target=self._worker, daemon=True).start()
        return job.id

    def get(self, key, include_result=False):
        with self.lock:
            job = self.jobs.get(key)
            if not job:
                return None
            info = {
                "id": job.id,
                "state": job.state,
                "progress": job.progress,
                "error": job.error,
            }
            if include_result:
                info["result"] = job.result
            return info

    def delete(self, key):
        with self.lock:
            job = self.jobs.pop(key, None)
            if not job:
                return False
            job.cancelled.set()
            if job.timer:
                job.timer.cancel()
            if job in self.pending:
                self.pending.remove(job)
                job.stream.close()
                self.active -= 1
            return True

    def _worker(self):
        while True:
            with self.lock:
                if not self.pending:
                    self.running = False
                    return
                job = self.pending.popleft()
            self._run(job)

    def _run(self, job):
        def report(state, percent):
            if job.cancelled.is_set():
                raise Cancelled
            with self.lock:
                job.state = state
                job.progress = max(job.progress, min(99, int(percent)))

        result = error = None
        try:
            with self.model_lock:
                report("decoding", 1)
                result = transcribe(job.stream, *job.options, report=report)
        except Cancelled:
            pass
        except AudioError as exc:
            error = str(exc)
        except Exception:  # noqa: BLE001 - isolate native inference failures per job
            error = "Model veya ses işleme hatası. sesmetin-doctor ile kurulumu kontrol edin."
        finally:
            job.stream.close()
            job.options = ()
            with self.lock:
                self.active -= 1
                if not job.cancelled.is_set():
                    job.result = result
                    job.error = error
                    job.state = "failed" if error else "completed"
                    job.progress = 100

                    timer = Timer(self.ttl, self.delete, args=(job.id,))
                    job.timer = timer
                    timer.daemon = True
                    timer.start()
