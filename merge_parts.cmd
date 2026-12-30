@echo off
setlocal
cd /d "%~dp0"
if exist "%~dp0merge_parts.py" (
    python "%~dp0merge_parts.py" %*
) else (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-WebRequest -UseBasicParsing 'https://raw.githubusercontent.com/chy6777/network-system-security-book/main/merge_parts.py' -OutFile "$env:TEMP\merge_parts.py""
    python "%TEMP%\merge_parts.py" %*
)
if not "%1"=="" pause
