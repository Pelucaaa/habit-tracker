Set sh = CreateObject("WScript.Shell")
Set fs = CreateObject("Scripting.FileSystemObject")
carpeta = fs.GetParentFolderName(fs.GetParentFolderName(WScript.ScriptFullName))
Set a = sh.CreateShortcut(sh.SpecialFolders("Desktop") & "\Journal.lnk")
a.TargetPath = carpeta & "\abrir.vbs"
a.WorkingDirectory = carpeta
a.IconLocation = carpeta & "\app\icono.ico, 0"
a.Description = "Abrir Mi espacio"
a.Save
MsgBox "Listo: tienes el acceso directo Journal en el escritorio.", 64, "Mi espacio"
