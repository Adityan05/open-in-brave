@echo off
setlocal DisableDelayedExpansion
title Open in Brave - Setup
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -STA -WindowStyle Minimized -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "%~dp0native\setup.ps1"
if errorlevel 1 pause
