import asyncio
from playwright.async_api import async_playwright
import os
import sys
import shutil
import glob

sys.stdout.reconfigure(encoding='utf-8')

def clone_chrome_session(target_dir):
    try:
        user_profile = os.environ.get("USERPROFILE", "")
        chrome_user_data = os.path.join(user_profile, "AppData", "Local", "Google", "Chrome", "User Data")
        if not os.path.exists(chrome_user_data):
            print("Chrome user data folder not found.")
            return
            
        cookie_paths = glob.glob(os.path.join(chrome_user_data, "*", "Network", "Cookies"))
        if not cookie_paths:
            # Try legacy path
            cookie_paths = glob.glob(os.path.join(chrome_user_data, "*", "Cookies"))
            
        if not cookie_paths:
            print("No Chrome cookies databases found.")
            return
            
        # Sort by modification time
        cookie_paths.sort(key=lambda x: os.path.getmtime(x), reverse=True)
        best_cookie_file = cookie_paths[0]
        
        # Determine profile name (e.g. Default)
        parts = best_cookie_file.split(os.sep)
        profile_name = "Default"
        for p in parts:
            if p in ["Default", "Profile 1", "Profile 2", "Profile 3"]:
                profile_name = p
                break
                
        target_profile_dir = os.path.join(target_dir, profile_name)
        os.makedirs(os.path.join(target_profile_dir, "Network"), exist_ok=True)
        
        # Copy file
        shutil.copy2(best_cookie_file, os.path.join(target_profile_dir, "Network", "Cookies"))
        print(f"Successfully copied active cookies database from {best_cookie_file} to target {profile_name}.")
    except Exception as e:
        print("Failed to clone cookies:", e)

async def main():
    profile_dir = r"c:\Users\SimiLemi\Desktop\gp data collection\chrome_profile_scraper_ui"
    
    # Clone cookies
    clone_chrome_session(profile_dir)
    
    chrome_cmd = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "--remote-debugging-port=9222",
        f"--user-data-dir={profile_dir}",
        "--disable-blink-features=AutomationControlled",
        "--no-first-run",
        "--no-default-browser-check"
    ]
    
    import subprocess
    try:
        cmd = "netstat -ano | findstr :9222"
        output = subprocess.check_output(cmd, shell=True).decode()
        for line in output.splitlines():
            if "LISTENING" in line:
                parts = line.strip().split()
                pid = parts[-1]
                subprocess.run(f"taskkill /F /PID {pid}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass
        
    print("Launching Chrome...")
    proc = subprocess.Popen(chrome_cmd)
    await asyncio.sleep(5)
    
    try:
        async with async_playwright() as p:
            print("Connecting Playwright...")
            browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
            context = browser.contexts[0]
            
            # Geolocation grant
            await context.grant_permissions(["geolocation"])
            await context.set_geolocation({"latitude": 11.0168, "longitude": 76.9558})
            
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)
            
            page = await context.new_page()
            
            # Go directly to search page since we have cookies cloned!
            url = "https://www.justdial.com/Coimbatore/Pet-Boarding-Services/nct-11270297"
            print(f"Navigating to: {url}...")
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(6000)
            
            title = await page.title()
            print("Search Results Page Title:", title)
            
            cards_count = await page.locator(".resultbox").count()
            print("Listing cards found:", cards_count)
            
            await page.screenshot(path="cloned_profile_debug.png")
            print("Screenshot saved to cloned_profile_debug.png")
            
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
