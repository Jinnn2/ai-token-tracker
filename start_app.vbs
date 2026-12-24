Set WshShell = CreateObject("WScript.Shell")
strPath = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = strPath

' Launch start_app_window.bat silently in the background (0 = hide black CMD window)
WshShell.Run "cmd /c """ & strPath & "\start_app_window.bat""", 0, False
