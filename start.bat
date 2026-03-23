@echo off
title SocialPost
cd /d "%~dp0"

echo.
echo === SocialPost - multiplatform posting service ===
echo.

rem Find Python (tries: py, python, python3)
set "PYTHON="

py --version >nul 2>&1
if not errorlevel 1 (
    set "PYTHON=py"
    goto :python_found
)

python --version >nul 2>&1
if not errorlevel 1 (
    set "PYTHON=python"
    goto :python_found
)

python3 --version >nul 2>&1
if not errorlevel 1 (
    set "PYTHON=python3"
    goto :python_found
)

echo ERROR: Python not found in PATH.
echo Install Python 3.10+ from https://python.org
echo During install, check "Add Python to PATH"
echo.
pause
exit /b 1

:python_found
echo [OK] Python: %PYTHON%
echo.

rem Install dependencies
echo Installing/checking dependencies...
%PYTHON% -m pip install -r requirements.txt --prefer-binary -q
if errorlevel 1 (
    echo.
    echo ERROR: pip install failed.
    echo.
    echo Most likely cause: Python 3.14 is too new for some packages.
    echo Recommended: install Python 3.11 or 3.12 from https://python.org
    echo Then delete this .venv folder if present and run start.bat again.
    pause
    exit /b 1
)
echo [OK] Dependencies ready.
echo.

rem Start server
echo Open in browser: http://localhost:8000
echo Press Ctrl+C to stop.
echo.

%PYTHON% -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
if errorlevel 1 (
    echo Trying fallback: python app.py
    %PYTHON% app.py
)

echo.
echo Server stopped.
pause
