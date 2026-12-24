@echo off
chcp 65001 >nul
title Antigravity Token Tracker Desktop

echo =======================================================
echo     Antigravity Token 统计与监控桌面客户端
echo =======================================================
echo.
echo 正在启动桌面应用程序...

REM Try local electron if available
if exist "node_modules\electron\dist\electron.exe" (
    start "" "node_modules\electron\dist\electron.exe" .
    exit /b
)

if exist "..\..\node_modules\electron\dist\electron.exe" (
    start "" "..\..\node_modules\electron\dist\electron.exe" .
    exit /b
)

REM Fallback to native fast App Window launcher (Edge / Chrome standalone App Mode)
call "%~dp0start_app_window.bat"
