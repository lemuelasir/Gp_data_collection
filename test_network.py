import asyncio
from playwright.async_api import async_playwright
import json
import subprocess
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

async def log_response(response):
    # Log any JSON response or responses from potential endpoints
    url = response.url
    if any(k in url for k in ["ajax", "phone", "contact", "call", "detail", "vendor", "show", "number"]):
        try:
            # Check content type
            ct = response.headers.get("content-type", "")
            if "json" in ct or "javascript" in ct or "text" in ct:
                text = await response.text()
                print(f"\n[NETWORK RESPONSE] URL: {url}")
                print(f"Content-Type: {ct} | Status: {response.status}")
                print(f"Body snippet: {text[:1000]}")
        except Exception as e:
            pass

async def main():
    profile_dir = r"c:\Users\SimiLemi\Desktop\gp data collection\chrome_profile_network"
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
            
            # Attach response event listener
            page.on("response", log_response)
            
            await page.goto("https://www.justdial.com", wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            url = "https://www.justdial.com/Bangalore/search?q=pet-service-provider"
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_timeout(5000)
            
            btn = page.locator("#listing_call_button").first
            if await btn.count() > 0:
                print("Clicking 'Show Number' to trigger API request...")
                await btn.click()
                # Wait 10 seconds to capture all async network logs
                await page.wait_for_timeout(10000)
            else:
                print("Call button not found.")
                
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
