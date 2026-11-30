import subprocess
import time
import os

# 1. Serverni orqa fonda (qora oynasiz) ishga tushirish
startupinfo = None
if os.name == 'nt':
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW

server = subprocess.Popen(
    ["uv", "run", "uvicorn", "app.main:app", "--port", "8000"],
    startupinfo=startupinfo
)
time.sleep(2)

# 2. Alohida Mini App oynasida ochish va oyna yopilishini kutish
chrome_paths = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]

app_process = None
for path in chrome_paths:
    if os.path.exists(path):
        app_process = subprocess.Popen([
            path,
            "--app=http://127.0.0.1:8000",
            "--window-size=430,820",
            "--user-data-dir=" + os.path.abspath(".app_profile")
        ])
        break

try:
    if app_process:
        app_process.wait()  # Oyna yopilguncha kutadi
finally:
    server.terminate()      # Oyna yopilishi bilan serverni ham o'chiradi