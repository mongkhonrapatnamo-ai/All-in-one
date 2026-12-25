' Wardrobe Studio - open (no console window)
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh  = CreateObject("WScript.Shell")
here = fso.GetParentFolderName(WScript.ScriptFullName)
script = here & "\tools\wardrobe_studio.py"
py = here & "\runtime\pythonw.exe"
If Not fso.FileExists(py) Then py = "pythonw.exe"
If Not fso.FileExists(script) Then
    MsgBox "Missing file: tools\wardrobe_studio.py" & vbCrLf & script, 16, "Wardrobe Studio"
    WScript.Quit
End If
sh.CurrentDirectory = here
sh.Run """" & py & """ -E -s """ & script & """", 0, False
