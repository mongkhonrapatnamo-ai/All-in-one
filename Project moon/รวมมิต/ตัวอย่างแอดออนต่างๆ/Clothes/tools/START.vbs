' เปิด Wardrobe Studio แบบไม่มีหน้าต่างดำ
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh  = CreateObject("WScript.Shell")

here = fso.GetParentFolderName(WScript.ScriptFullName)
script = here & "\wardrobe_studio.py"

If Not fso.FileExists(script) Then
    MsgBox "หาไฟล์ wardrobe_studio.py ไม่เจอ" & vbCrLf & script, 16, "Wardrobe Studio"
    WScript.Quit
End If

' หา pythonw.exe (รันแบบไม่มีคอนโซล) ถ้าไม่มีค่อยใช้ python.exe
exe = ""
On Error Resume Next
exe = sh.RegRead("HKCU\Software\Python\PythonCore\3.11\InstallPath\")
On Error GoTo 0
If exe <> "" And fso.FileExists(exe & "pythonw.exe") Then
    cmd = """" & exe & "pythonw.exe"" """ & script & """"
Else
    cmd = "pythonw.exe """ & script & """"
End If

sh.CurrentDirectory = here
sh.Run cmd, 0, False
