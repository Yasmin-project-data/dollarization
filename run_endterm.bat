@echo off
REM ------------------------------------------------------------------------
REM Endterm: one command from raw data to the website.
REM
REM   run_endterm.bat          install if needed, rebuild every number, check, start the site
REM   run_endterm.bat build    rebuild and check only, do not start the site
REM   run_endterm.bat site     start the site only, from the files already built
REM
REM Uses the project's own Python environment in .venv (created on the first run).
REM It calls .venv\Scripts\python.exe directly, so PowerShell's "activate" script
REM is not needed. The same thing in two commands: python src/update.py, then
REM streamlit run src/endterm_app.py
REM ------------------------------------------------------------------------

chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PY=.venv\Scripts\python.exe

if not exist "%PY%" (
    echo [1/3] Creating the Python environment in .venv ...
    python -m venv .venv || goto :no_python
    "%PY%" -m pip install --upgrade pip >nul
    "%PY%" -m pip install -r requirements.txt || goto :failed
) else (
    echo [1/3] Python environment found in .venv
    "%PY%" -m pip install -q -r requirements.txt || goto :failed
)

if /i "%1"=="site" goto :site

echo [2/3] Rebuilding every number and running the checks: python src/update.py
"%PY%" src\update.py || goto :failed

if /i "%1"=="build" (
    echo.
    echo Build finished. All numbers reproduce.
    goto :eof
)

:site
echo [3/3] Starting the website. Stop it with Ctrl+C.
"%PY%" -m streamlit run src\endterm_app.py
goto :eof

:no_python
echo.
echo Python was not found. Install Python 3.11 or newer from python.org
echo and tick "Add python.exe to PATH" during installation.
exit /b 1

:failed
echo.
echo The step above failed. Read the message above this line.
exit /b 1
