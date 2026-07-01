import os

paths = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Users\SimiLemi\AppData\Local\Google\Chrome\Application\chrome.exe"
]

for path in paths:
    if os.path.exists(path):
        print(f"Found Chrome at: {path}")
