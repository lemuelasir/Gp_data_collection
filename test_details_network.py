import asyncio
from playwright.async_api import async_playwright
import json
import subprocess
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

async def log_response(response):
    url = response.url
    if any(k in url for k in ["ajax", "phone", "contact", "call", "detail", "vendor", "show", "number"]):
        try:
            ct = response.headers.get("content-type", "")
            if "json" in ct or "javascript" in ct or "text" in ct:
                text = await response.text()
                print(f"\n[NETWORK RESPONSE] URL: {url}")
                print(f"Content-Type: {ct} | Status: {response.status}")
                print(f"Body: {text}")
        except Exception as e:
            pass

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
            
            page.on("response", log_response)
            
            await page.goto("https://www.justdial.com", wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            url = "https://www.justdial.com/Bangalore/Pet-Chefin-Cox-Town/080PXX80-XX80-211118213111-P9M8_BZDET"
            print(f"Navigating to {url}...")
            response = await page.goto(url, wait_until="domcontentloaded")
            print(f"Response status: {response.status if response else 'None'}")
            await page.wait_for_timeout(5000)
            
            # Print page title and size
            title = await page.title()
            content = await page.content()
            print(f"Page Title: {title} | HTML Length: {len(content)}")
            
            # Take screenshot for diagnosis
            await page.screenshot(path="details_network_diag.png")
            print("Screenshot saved to details_network_diag.png")
            
            btn = page.locator("span:has-text('Show Number')").first
            if await btn.count() > 0:
                print("Clicking 'Show Number' on details page...")
                await btn.click()
                await page.wait_for_timeout(8000)
            else:
                print("Call button not found on details page.")
                
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
