@echo off
chcp 65001 >nul
title Antigravity Token Tracker

echo =======================================================
echo          Antigravity Token 统计与监控小程序
echo =======================================================
echo.
echo 正在启动本地服务并打开浏览器...
echo.

cd /d "%~dp0"
python server.py

pause
