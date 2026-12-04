Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
On Error Resume Next
sh.Run "pythonw server.py", 0, False
If Err.Number <> 0 Then
  Err.Clear
  sh.Run "pyw server.py", 0, False
End If
If Err.Number <> 0 Then MsgBox "No encuentro Python. Usa abrir.bat para ver el error.", 48, "Mi espacio"
