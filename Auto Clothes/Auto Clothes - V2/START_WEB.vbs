' เปิด Wardrobe Studio โหมดเว็บ แบบไม่มีหน้าต่างดำ (ปิดได้จากปุ่ม "ปิดโปรแกรม" ในหน้าเว็บ)
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh  = CreateObject("WScript.Shell")
here = fso.GetParentFolderName(WScript.ScriptFullName)
script = here & "\tools\wardrobe_web.py"
If Not fso.FileExists(script) Then
    MsgBox "หาไฟล์ tools\wardrobe_web.py ไม่เจอ" & vbCrLf & script, 16, "Wardrobe Studio"
    WScript.Quit
End If
sh.CurrentDirectory = here
sh.Run "pythonw.exe """ & script & """", 0, False
