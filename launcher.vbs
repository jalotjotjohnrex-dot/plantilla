Set WinScriptHost = CreateObject("WScript.Shell")
' The 0 at the end makes the window invisible
WinScriptHost.Run Chr(34) & "C:\plantilla_lgu\run_dev.bat" & Chr(34), 0
Set WinScriptHost = Nothing