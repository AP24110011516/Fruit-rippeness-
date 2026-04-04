@echo off
setlocal
cd /d "%~dp0"

set LOGFILE=%~dp0fruitripen_debug.log
echo ==== FruitRipen Debug Start %date% %time% ==== > "%LOGFILE%"

echo Working directory: %cd% >> "%LOGFILE%"

if not exist ".venv313\Scripts\python.exe" (
  echo Missing Python environment: .venv313\Scripts\python.exe >> "%LOGFILE%"
  echo Python environment not found.
  echo Check "%LOGFILE%"
  pause
  exit /b 1
)

echo Python found >> "%LOGFILE%"

if not exist "frontend\node_modules" (
  echo node_modules missing, running npm install... >> "%LOGFILE%"
  pushd frontend
  call npm.cmd install >> "%LOGFILE%" 2>&1
  if errorlevel 1 (
    popd
    echo npm install failed >> "%LOGFILE%"
    echo npm install failed.
    echo Check "%LOGFILE%"
    pause
    exit /b 1
  )
  popd
)

echo Building frontend... >> "%LOGFILE%"
pushd frontend
call npm.cmd run build >> "%LOGFILE%" 2>&1
if errorlevel 1 (
  popd
  echo Frontend build failed >> "%LOGFILE%"
  echo Frontend build failed.
  echo Check "%LOGFILE%"
  pause
  exit /b 1
)
popd

echo Starting backend on http://127.0.0.1:8000 >> "%LOGFILE%"
echo Open http://127.0.0.1:8000 after this window says Uvicorn running.
echo Logs are also being written to "%LOGFILE%"
".venv313\Scripts\python.exe" -m uvicorn app:app --host 127.0.0.1 --port 8000 >> "%LOGFILE%" 2>&1

echo Backend stopped. >> "%LOGFILE%"
echo The server stopped. Check "%LOGFILE%"
pause
