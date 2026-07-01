import asyncio
from playwright.async_api import async_playwright
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

async def main():
    profile_dir = r"c:\Users\SimiLemi\Desktop\gp data collection\edge_profile_scraper_ui"
    edge_cmd = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        "--remote-debugging-port=9222",
        f"--user-data-dir={profile_dir}"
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
        
    print("Launching Edge with custom profile...")
    proc = subprocess.Popen(edge_cmd)
    await asyncio.sleep(5)
    
    try:
        async with async_playwright() as p:
            print("Connecting Playwright...")
            browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
            context = browser.contexts[0]
            
            await context.grant_permissions(["geolocation"])
            await context.set_geolocation({"latitude": 11.0168, "longitude": 76.9558})
            
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)
            
            page = await context.new_page()
            
            # Navigate to Homepage first
            print("Visiting Homepage...")
            await page.goto("https://www.justdial.com", wait_until="domcontentloaded", timeout=25000)
            await page.wait_for_timeout(3000)
            
            url = "https://www.justdial.com/Coimbatore/Pet-Boarding-Services/nct-11270297"
            print(f"Navigating to: {url}...")
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(8000)
            
            title = await page.title()
            print("Page Title:", title)
            
            cards_count = await page.locator(".resultbox").count()
            print("Listing cards found:", cards_count)
            
            await page.screenshot(path="edge_profile_debug.png")
            print("Screenshot saved to edge_profile_debug.png")
            
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
