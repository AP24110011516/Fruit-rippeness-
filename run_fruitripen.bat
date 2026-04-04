@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv313\Scripts\python.exe" (
  echo Python environment not found at .venv313\Scripts\python.exe
  pause
  exit /b 1
)

if not exist "frontend\node_modules" (
  echo Frontend dependencies are missing. Running npm install...
  pushd frontend
  call npm.cmd install
  if errorlevel 1 (
    popd
    echo npm install failed.
    pause
    exit /b 1
  )
  popd
)

echo Building frontend...
pushd frontend
call npm.cmd run build
if errorlevel 1 (
  popd
  echo Frontend build failed.
  pause
  exit /b 1
)
popd

echo Starting FruitRipen on http://127.0.0.1:8000
start "" http://127.0.0.1:8000
".venv313\Scripts\python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8000
