@echo off
cd /d "%~dp0"
echo Starting ZeroTrust AI (backend + frontend build)...
echo.

set "PYTHON="
if exist ".venv\Scripts\python.exe" (
  .venv\Scripts\python.exe -c "import sys; print(sys.version)" >nul 2>&1
  if not errorlevel 1 set "PYTHON=.venv\Scripts\python.exe"
)
if not defined PYTHON if exist ".venv312\Scripts\python.exe" (
  .venv312\Scripts\python.exe -c "import sys; print(sys.version)" >nul 2>&1
  if not errorlevel 1 set "PYTHON=.venv312\Scripts\python.exe"
)
if not defined PYTHON if not exist ".venv\Scripts\python.exe" (
  echo Creating venv...
  python -m venv .venv
  if exist ".venv\Scripts\python.exe" .venv\Scripts\python.exe -m pip install -r backend\requirements.txt
  if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
)
if not defined PYTHON (
  echo No working Python environment was found. Install Python 3.12 or newer and recreate .venv, then run this launcher again.
  pause
  exit /b 1
)
if not exist ".env" copy .env.example .env
echo Checking dashboard authentication configuration...
"%PYTHON%" -c "from backend.app.auth import validate_auth_configuration; validate_auth_configuration()" >nul 2>&1
if errorlevel 1 (
  echo A dashboard account and strong signing secret are required for first launch.
  "%PYTHON%" scripts\setup_dashboard_auth.py
  if errorlevel 1 (
    echo Dashboard setup did not complete. The application was not started.
    pause
    exit /b 1
  )
)

rem Reuse an existing local app instead of building and starting a duplicate server.
"%PYTHON%" -c "import socket,sys; s=socket.socket(); s.settimeout(1); sys.exit(0 if s.connect_ex(('127.0.0.1',8000)) == 0 else 1); s.close()" >nul 2>&1
if not errorlevel 1 (
  "%PYTHON%" -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3).read()" >nul 2>&1
  if errorlevel 1 (
    echo Port 8000 is already in use by another service. Close that service or change its port, then run this launcher again.
    pause
    exit /b 1
  )
  echo ZeroTrust AI is already running at http://127.0.0.1:8000.
  echo If you changed dashboard credentials in .env, stop the existing backend and rerun START_APP.bat to load them.
  start "" "http://127.0.0.1:8000"
  exit /b 0
)

echo Building frontend...
cd frontend
if not exist "node_modules" call npm ci
call npm run build
if errorlevel 1 (
  echo Frontend build failed. The backend was not started.
  pause
  exit /b 1
)
cd ..
echo Starting backend (app at http://127.0.0.1:8000)...
start "" "http://127.0.0.1:8000"
"%PYTHON%" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
pause
