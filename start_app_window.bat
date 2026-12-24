@echo off
chcp 65001 >nul
cd /d "%~dp0"

REM 1. Start Python server in background if not already running
netstat -ano | findstr 8765 | findstr LISTENING >nul
if %errorlevel% neq 0 (
    start "" /b python server.py --no-browser
    REM Brief wait for socket bind
    timeout /t 1 /nobreak >nul
)

REM 2. Check if Edge or Chrome exists to launch as standalone App Window with native dark frame
if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" (
    start "" "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" --app=http://127.0.0.1:8765 --window-size=1024,710 --user-data-dir="%LOCALAPPDATA%\AntigravityTokenTracker\profile" --force-dark-mode --app-id=antigravity_token_tracker
    exit /b
)

if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" (
    start "" "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" --app=http://127.0.0.1:8765 --window-size=1024,710 --user-data-dir="%LOCALAPPDATA%\AntigravityTokenTracker\profile" --force-dark-mode --app-id=antigravity_token_tracker
    exit /b
)

if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" (
    start "" "%ProgramFiles%\Google\Chrome\Application\chrome.exe" --app=http://127.0.0.1:8765 --window-size=1024,710 --user-data-dir="%LOCALAPPDATA%\AntigravityTokenTracker\profile" --force-dark-mode --app-id=antigravity_token_tracker
    exit /b
)

if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" (
    start "" "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" --app=http://127.0.0.1:8765 --window-size=1024,710 --user-data-dir="%LOCALAPPDATA%\AntigravityTokenTracker\profile" --force-dark-mode --app-id=antigravity_token_tracker
    exit /b
)

REM Fallback: default browser
start http://127.0.0.1:8765
