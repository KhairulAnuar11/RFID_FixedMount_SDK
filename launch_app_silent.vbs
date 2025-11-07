Set WshShell = CreateObject("WScript.Shell")
' Get the directory where this script is located
ScriptDir = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
' Change to src directory and run Python
WshShell.CurrentDirectory = ScriptDir & "\src"
' Run Python silently (no console window)
WshShell.Run "pythonw main.py", 0, False
