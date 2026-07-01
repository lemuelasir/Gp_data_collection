import asyncio
from playwright.async_api import async_playwright
import json
import subprocess
import os
import sys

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
            
            search_url = "https://www.justdial.com/Bangalore/search?q=pet-service-provider"
            detail_url = "https://www.justdial.com/Bangalore/Pet-Chefin-Cox-Town/080PXX80-XX80-211118213111-P9M8_BZDET"
            
            # Navigate to search url first
            print(f"Loading search page: {search_url}...")
            await page.goto(search_url, wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            # Navigate to detail url with referer header
            print(f"Loading detail page with referer: {detail_url}...")
            response = await page.goto(detail_url, referer=search_url, wait_until="domcontentloaded")
            print(f"Response status: {response.status if response else 'None'}")
            
            await page.wait_for_timeout(4000)
            title = await page.title()
            content = await page.content()
            print(f"Loaded Details Page Title: {title} | HTML Length: {len(content)}")
            
            await page.screenshot(path="details_page_referer_test.png")
            print("Screenshot saved to details_page_referer_test.png")
            
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
