@echo off
setlocal DisableDelayedExpansion
title Open in Brave - Setup
if exist "%~dp0native\start.cmd" "%~dp0native\start.cmd"
echo Open in Brave needs the complete project folder.
echo Right-click the ZIP, choose Extract All and open Setup.cmd in the extracted folder.
pause
exit /b 1
