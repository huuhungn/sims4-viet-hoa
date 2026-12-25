@echo off
chcp 65001 >nul
if not exist "%~dp0KiemTra.ps1" (
  echo Hãy giải nén cả gói tải về rồi mở lại file này.
  pause
  exit /b 1
)
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0KiemTra.ps1"
