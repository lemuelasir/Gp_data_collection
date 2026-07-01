@echo off
echo ==========================================================
echo restarting Chrome with Remote Debugging Enabled...
echo ==========================================================
set CHROME_PATH="C:\Program Files\Google\Chrome\Application\chrome.exe"
if not exist %CHROME_PATH% set CHROME_PATH="C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
if not exist %CHROME_PATH% set CHROME_PATH="%LocalAppData%\Google\Chrome\Application\chrome.exe"

taskkill /F /IM chrome.exe 2>nul
start "" %CHROME_PATH% --remote-debugging-port=9222 --user-data-dir="%~dp0chrome_profile_scraper_ui" --disable-blink-features=AutomationControlled --no-first-run
echo Chrome restarted in remote debugging mode.
