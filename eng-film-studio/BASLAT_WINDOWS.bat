@echo off
REM ENG AI Film Studio - konsollu baslatici (hata ayiklama icin). Normal kullanim: masaustu ikonu.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Once KURULUM_WINDOWS.bat calistirin.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m filmstudio ui
pause
