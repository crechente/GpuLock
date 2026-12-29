@echo off
chcp 65001 >nul
setlocal
where py >nul 2>nul
if errorlevel 1 (
  python -I -X utf8 "%~dp0install.py" %*
) else (
  py -3 -I -X utf8 "%~dp0install.py" %*
)
set "rc=%errorlevel%"
if not "%rc%"=="0" echo Installation failed. See README.md.
pause
exit /b %rc%
