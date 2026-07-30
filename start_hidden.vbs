' 视频知识库 - 静默启动
' 双击无窗口，服务后台运行
' 访问 http://localhost:9000
' 停止: 双击 stop.bat

Set ws = CreateObject("Wscript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

curDir = fso.GetParentFolderName(WScript.ScriptFullName)
ws.CurrentDirectory = curDir

' 启动 launcher.pyw（pyw天生无窗口）
ws.Run "pythonw """ & curDir & "\launcher.pyw""", 0, False

Set ws = Nothing
Set fso = Nothing