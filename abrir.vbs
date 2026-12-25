Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
On Error Resume Next
sh.Run "pythonw app\server.py", 0, False
If Err.Number <> 0 Then
  Err.Clear
  sh.Run "pyw app\server.py", 0, False
End If
If Err.Number <> 0 Then MsgBox "No encuentro Python. Usa lanzadores\abrir.bat para ver el error.", 48, "Mi espacio"
