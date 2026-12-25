from pathlib import Path
from threading import Lock

from fastapi import FastAPI, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .audio import MAX_BYTES, AudioError
from .transcription import DEVICE, MODEL, engine, transcribe

app = FastAPI(title="SesMetin • Turkish Speech to Text", version="0.1.0")
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)
busy = Lock()


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method == "POST":
        if request.headers.get("origin", str(request.base_url).rstrip("/")) != str(
            request.base_url
        ).rstrip("/"):
            return JSONResponse({"detail": "Kaynak reddedildi."}, 403)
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


app.mount("/", StaticFiles(directory=Path(__file__).parent / "web", html=True))
