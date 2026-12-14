@echo off
setlocal DisableDelayedExpansion
title Open in Brave - Uninstall
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -STA -WindowStyle Minimized -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "%~dp0native\setup.ps1" -Remove
if errorlevel 1 pause
