Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\Users\FERUZBEK\Lessons\MedTech"
WshShell.Run "uv run run_app.py", 0, False
