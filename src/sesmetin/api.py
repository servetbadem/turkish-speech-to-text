from pathlib import Path
from threading import Lock

from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .audio import MAX_BYTES, AudioError
from .jobs import JobQueue, QueueFull
from .transcription import DEVICE, MODEL, engine, transcribe

app = FastAPI(title="SesMetin • Turkish Speech to Text", version="0.2.0")
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)
busy = Lock()
queue = JobQueue(busy)


@app.middleware("http")
async def guard(request: Request, call_next):
    origin = str(request.base_url).rstrip("/")
    if (
        request.method in {"POST", "DELETE"}
        and request.headers.get("origin", origin) != origin
    ):
        return JSONResponse({"detail": "Kaynak reddedildi."}, 403)
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdecimal():
            return JSONResponse({"detail": "Content-Length gerekli."}, 411)
        if len(size) > 12 or int(size) > MAX_BYTES + 65536:
            return JSONResponse({"detail": "Dosya çok büyük."}, 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/health")
def health():
    return {
        "model": Path(MODEL).name,
        "device": DEVICE,
        "loaded": bool(engine.cache_info().currsize),
        "busy": busy.locked(),
    }


@app.post("/api/v1/transcriptions")
def create(
    file: UploadFile,
    normalize: bool = Form(True),
    vad: bool = Form(True),
    prompt: str = Form("", max_length=300),
):
    """Türkçe ses yükleyin. Zamanlar saniye cinsindendir."""
    if not busy.acquire(False):
        raise HTTPException(429, "Başka bir kayıt işleniyor. Tekrar deneyin.")
    try:
        return transcribe(file.file, normalize, vad, prompt)
    except AudioError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            503,
            "Dönüşüm başarısız. Model önbelleğini, bağımlılıkları ve cihazı kontrol edin.",
        ) from exc
    finally:
        busy.release()


@app.post("/api/v1/jobs", status_code=202, tags=["İş kuyruğu"])
def enqueue(
    file: UploadFile,
    normalize: bool = Form(True),
    vad: bool = Form(True),
    prompt: str = Form("", max_length=300),
):
    """Tek kullanıcılı yerel kuyruk. Sonuçlar 15 dakika tutulur."""
    if file.size is not None and file.size > MAX_BYTES:
        raise HTTPException(413, "Dosya çok büyük.")
    try:
        return {"id": queue.submit(file.file, normalize, vad, prompt)}
    except QueueFull as exc:
        raise HTTPException(
            429, "Kuyruk dolu. Sonuçları temizleyin veya bekleyin."
        ) from exc
    except OSError as exc:
        raise HTTPException(507, "Geçici dosya oluşturulamadı.") from exc


@app.get("/api/v1/jobs/{key}", tags=["İş kuyruğu"])
def job_status(key: str, result: bool = False):
    """Sonucu almak için result=true kullanın."""
    info = queue.get(key, result)
    if info is None:
        raise HTTPException(404, "İş bulunamadı veya süresi doldu.")
    return info


@app.delete("/api/v1/jobs/{key}", tags=["İş kuyruğu"])
def forget(key: str):
    """Bekleyen işi siler, çalışan işi ilk kontrol noktasında durdurur."""
    if not queue.delete(key):
        raise HTTPException(404, "İş bulunamadı.")
    return {"deleted": True}


app.mount("/", StaticFiles(directory=Path(__file__).parent / "web", html=True))
