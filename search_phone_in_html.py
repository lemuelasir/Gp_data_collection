import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
import subprocess
import os
import sys
import re
import json

sys.stdout.reconfigure(encoding='utf-8')

async def main():
    profile_dir = r"c:\Users\SimiLemi\Desktop\gp data collection\chrome_profile_search"
    os.makedirs(profile_dir, exist_ok=True)
    
    chrome_cmd = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "--remote-debugging-port=9222",
        f"--user-data-dir={profile_dir}",
        "--disable-blink-features=AutomationControlled",
        "--no-first-run",
        "--no-default-browser-check"
    ]
    
    proc = subprocess.Popen(chrome_cmd)
    await asyncio.sleep(5)
    
    try:
        async with async_playwright() as p:
            browser = await p.chromium.connect_over_cdp("http://localhost:9222")
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else await context.new_page()
            
            await page.goto("https://www.justdial.com", wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            url = "https://www.justdial.com/Bangalore/search?q=pet-service-provider"
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_timeout(5000)
            
            # Click title link to navigate to details
            title_link = page.locator(".resultbox a.resultbox_title_anchorbox").first
            await title_link.click()
            
            # Wait for URL to change to details page
            await page.wait_for_url(lambda u: "/search" not in u, timeout=15000)
            await page.wait_for_load_state("domcontentloaded")
            await page.wait_for_timeout(5000)
            
            print(f"Details Page Loaded. URL: {page.url}")
            html = await page.content()
            
            # Find the string '07947129767' (the virtual phone number of Pet Chefin) in the HTML
            target_num = "07947129767"
            print(f"\n--- Finding occurrences of '{target_num}' in HTML ---")
            
            matches = [m.start() for m in re.finditer(target_num, html)]
            print(f"Found {len(matches)} occurrences.")
            for idx, pos in enumerate(matches):
                start = max(0, pos - 150)
                end = min(len(html), pos + 150)
                snippet = html[start:end]
                print(f"\nOccurrence [{idx}] (pos {pos}):")
                print("-" * 60)
                print(snippet)
                print("-" * 60)

            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
