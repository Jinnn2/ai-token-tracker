$WshShell = New-Object -ComObject WScript.Shell
$DesktopPath = [System.Environment]::GetFolderPath([System.Environment+SpecialFolder]::Desktop)
$ShortcutPath = Join-Path $DesktopPath "Antigravity Token Tracker.lnk"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$TargetVbs = Join-Path $ScriptDir "start_app.vbs"
$IconFile = Join-Path $ScriptDir "icon.ico"

$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = "wscript.exe"
$Shortcut.Arguments = "`"$TargetVbs`""
$Shortcut.WorkingDirectory = $ScriptDir
$Shortcut.IconLocation = "$IconFile,0"
$Shortcut.Description = "Antigravity Token 统计与实时计费监控桌面客户端"
$Shortcut.Save()

Write-Host "已在桌面成功创建快捷方式: $ShortcutPath" -ForegroundColor Green
