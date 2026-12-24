@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo 正在创建桌面快捷方式...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0create_desktop_shortcut.ps1"

echo.
echo 完成！您现在可以直接在 Windows 桌面上双击 "Antigravity Token Tracker" 图标打开桌面应用。
pause
