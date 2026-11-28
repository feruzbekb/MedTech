import subprocess
import time
import os

# 1. Serverni fonda ishga tushirish
server = subprocess.Popen(["uv", "run", "uvicorn", "app.main:app", "--port", "8000"])
time.sleep(2)

# 2. Alohida ilova oynasida (URL panelsiz Mini App) ochish
chrome_paths = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
]

for path in chrome_paths:
    if os.path.exists(path):
        subprocess.Popen([path, "--app=http://127.0.0.1:8000", "--window-size=430,820"])
        break

try:
    server.wait()
except KeyboardInterrupt:
    server.terminate()