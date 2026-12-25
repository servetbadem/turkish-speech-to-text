@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  python -m venv .venv || goto failed
)
.venv\Scripts\python.exe -c "import sesmetin.api, faster_whisper, onnxruntime, importlib.metadata as m; assert m.version('sesmetin') == '0.2.0'" >nul 2>&1
if errorlevel 1 (
  .venv\Scripts\python.exe -m pip install -c constraints.txt -e . || goto failed
)
echo http://127.0.0.1:8000
.venv\Scripts\python.exe -m uvicorn sesmetin.api:app --host 127.0.0.1 --port 8000
:failed
pause
