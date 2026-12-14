@echo off
setlocal DisableDelayedExpansion
if not exist "%~dp0setup.py" goto incomplete
if not exist "%~dp0installer.py" goto incomplete
if not exist "%~dp0host.py" goto incomplete

rem Search PATH explicitly instead of searching the current directory first.
set "ACTION="
if "%~1"=="--remove" set "ACTION=--remove"
for %%P in (python.exe) do set "PYTHON=%%~$PATH:P"
if defined PYTHON "%PYTHON%" -I -S -B -c "import sys, tkinter; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if defined PYTHON if not errorlevel 1 goto found
for %%P in (py.exe) do set "LAUNCHER=%%~$PATH:P"
if defined LAUNCHER "%LAUNCHER%" -3 -I -S -B -c "import sys, tkinter; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if defined LAUNCHER if not errorlevel 1 goto launcher
echo Open in Brave requires Python 3.10 or newer with Tcl/Tk.
echo Install Python from python.org with Tcl/Tk and the Python launcher or PATH option enabled.
echo Then reopen setup.
pause
exit /b 1

:found
for %%P in ("%PYTHON%") do set "GUI=%%~dpPpythonw.exe"
if exist "%GUI%" (
    start "" "%GUI%" -I -S -B "%~dp0setup.py" %ACTION%
) else (
    "%PYTHON%" -I -S -B "%~dp0setup.py" %ACTION%
)
exit /b

:launcher
"%LAUNCHER%" -3 -I -S -B "%~dp0setup.py" %ACTION%
exit /b

:incomplete
echo Missing setup files. Choose Extract All on the ZIP and try again from the extracted folder.
pause
exit /b 1
