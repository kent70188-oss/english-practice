@echo off
chcp 65001 >nul
title 英文練習 一鍵安裝
cd /d "%~dp0"
echo 正在啟動安裝程式，請稍候...

call :findpy
if defined PYEXE goto :found
echo.
echo 這台電腦還沒有 Python，正在自動安裝 Python 3.12（約 1～3 分鐘）...
winget install --id Python.Python.3.12 -e --silent --accept-package-agreements --accept-source-agreements
call :findpy
if not defined PYEXE goto :nopython

:found
set "PYW=%PYEXE:python.exe=pythonw.exe%"
"%PYEXE%" -c "import tkinter" >nul 2>nul || goto :console
if not exist "%PYW%" goto :console
start "" "%PYW%" "%~dp0app\installer_gui.py" %*
exit /b 0

:console
"%PYEXE%" "%~dp0app\installer_gui.py" --console
pause
exit /b 0

:findpy
set "PYEXE="
for /f "delims=" %%P in ('py -3.12 -c "import sys;print(sys.executable)" 2^>nul') do set "PYEXE=%%P"
if defined PYEXE exit /b 0
for /f "delims=" %%P in ('py -3 -c "import sys;print(sys.executable)" 2^>nul') do set "PYEXE=%%P"
if defined PYEXE exit /b 0
for /f "delims=" %%P in ('python -c "import sys;print(sys.executable)" 2^>nul') do set "PYEXE=%%P"
if defined PYEXE exit /b 0
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PYEXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
exit /b 0

:nopython
echo.
echo 無法自動安裝 Python。請到 https://www.python.org/downloads/ 下載 Python 3.12，
echo 安裝時記得勾選「Add python.exe to PATH」，裝好後再雙擊本檔案一次。
start https://www.python.org/downloads/
pause
exit /b 1
