@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=python"
if not exist ".venv\Scripts\python.exe" if exist "offline\pypdf-7.4.2-py3-none-any.whl" (
  echo Preparing local PDF support. No internet connection needed.
  python -m venv .venv
  if exist ".venv\Scripts\python.exe" ".venv\Scripts\python.exe" -m pip install --no-index --find-links offline --disable-pip-version-check --require-hashes -r requirements.txt
)
if exist ".venv\Scripts\python.exe" set "PYTHON=.venv\Scripts\python.exe"
"%PYTHON%" -m skillbridge --open
if errorlevel 1 pause
