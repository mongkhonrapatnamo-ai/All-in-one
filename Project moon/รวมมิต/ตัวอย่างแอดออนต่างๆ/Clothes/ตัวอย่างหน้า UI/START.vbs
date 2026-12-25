' Auto Addon Injector - silent launcher (no console window at all)
Option Explicit
Dim sh, fso, base, script, q, target
Set sh  = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

q      = Chr(34)
base   = fso.GetParentFolderName(WScript.ScriptFullName)
script = fso.BuildPath(base, "auto_addon_injector.py")
sh.CurrentDirectory = base

If Not fso.FileExists(script) Then
    MsgBox "auto_addon_injector.py not found in:" & vbCrLf & base, 16, _
           "Auto Addon Injector"
    WScript.Quit 1
End If

target = q & script & q

On Error Resume Next

' pythonw.exe = Python with no console window
sh.Run "pythonw.exe " & target, 0, False
If Err.Number = 0 Then WScript.Quit 0
Err.Clear

' fallback: py launcher in windowed mode
sh.Run "py.exe -w " & target, 0, False
If Err.Number = 0 Then WScript.Quit 0
Err.Clear

' last resort: python.exe with the window hidden
sh.Run "python.exe " & target, 0, False
If Err.Number = 0 Then WScript.Quit 0

MsgBox "Python not found on this computer." & vbCrLf & vbCrLf & _
       "Install it from https://python.org and tick the" & vbCrLf & _
       "Add Python to PATH  checkbox during setup.", 16, "Auto Addon Injector"
