@echo off
REM ------------------------------------------------------------------------
REM Endterm: one command to see the website, and one to rebuild every number.
REM
REM   run_endterm.bat          install if needed, then start the website
REM                            (reads the committed model/endterm_artifact.json; fast)
REM   run_endterm.bat update   install if needed, rebuild every number and run the
REM                            checks (python src/update.py, about 6 minutes), then
REM                            start the website
REM   run_endterm.bat build    like update, but do not start the website
REM   run_endterm.bat site     start the website only (no installation)
REM
REM Uses the project's own Python environment in .venv (created on the first run).
REM It calls .venv\Scripts\python.exe directly, so PowerShell's "activate" script
REM is not needed. The same thing by hand: pip install -r requirements.txt, then
REM streamlit run src/endterm_app.py (and python src/update.py to rebuild).
REM ------------------------------------------------------------------------

chcp 65001 >nul
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PY=.venv\Scripts\python.exe

if /i "%1"=="site" goto :site

if not exist "%PY%" (
    echo [1/3] Creating the Python environment in .venv ...
    python -m venv .venv || goto :no_python
    "%PY%" -m pip install --upgrade pip >nul
    "%PY%" -m pip install -r requirements.txt || goto :failed
) else (
    echo [1/3] Python environment found in .venv
    "%PY%" -m pip install -q -r requirements.txt || goto :failed
)

if /i "%1"=="update" goto :update
if /i "%1"=="build" goto :update
echo [2/3] Skipping the rebuild: using the committed model/endterm_artifact.json (run_endterm.bat update rebuilds it)
goto :site

:update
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
