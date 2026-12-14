@echo off
setlocal DisableDelayedExpansion
title Open in Brave - Uninstall
if exist "%~dp0native\start.cmd" "%~dp0native\start.cmd" --remove
echo Open in Brave needs the complete project folder.
echo Right-click the ZIP, choose Extract All and open Uninstall.cmd in the extracted folder.
pause
exit /b 1
