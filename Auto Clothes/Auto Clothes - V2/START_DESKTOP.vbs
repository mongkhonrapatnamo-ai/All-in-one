' เปิด Wardrobe Studio โหมดเดสก์ท็อป แบบไม่มีหน้าต่างดำ
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh  = CreateObject("WScript.Shell")
here = fso.GetParentFolderName(WScript.ScriptFullName)
script = here & "\tools\wardrobe_studio.py"
If Not fso.FileExists(script) Then
    MsgBox "หาไฟล์ tools\wardrobe_studio.py ไม่เจอ" & vbCrLf & script, 16, "Wardrobe Studio"
    WScript.Quit
End If
sh.CurrentDirectory = here
sh.Run "pythonw.exe """ & script & """", 0, False
