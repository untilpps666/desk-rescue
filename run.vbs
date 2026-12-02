' 重要事项提醒系统 - 静默启动（无 CMD 黑框）
' 双击此文件即可后台静默运行，不弹出任何控制台窗口
Set WshShell = CreateObject("WScript.Shell")
WshShell.Run "pythonw.exe """ & Replace(WScript.ScriptFullName, WScript.ScriptName, "") & "main.py""", 0, False
