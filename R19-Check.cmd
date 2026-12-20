@echo off
setlocal
where python.exe >nul 2>&1
if errorlevel 1 goto use_launcher
python.exe -B "%~dp0r19.py" verify
exit /b %errorlevel%
:use_launcher
py.exe -3 -B "%~dp0r19.py" verify
exit /b %errorlevel%
