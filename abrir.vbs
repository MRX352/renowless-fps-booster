Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
base = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = base
py = base & "\.venv\Scripts\pythonw.exe"
If Not fso.FileExists(py) Then
    MsgBox "Execute instalar.bat primeiro.", 48, "Renowless FPS Booster"
    WScript.Quit 1
End If
sh.Run Chr(34) & py & Chr(34) & " " & Chr(34) & base & "\main.py" & Chr(34), 0, False
