import asyncio
from playwright.async_api import async_playwright
import json
import subprocess
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

async def main():
    profile_dir = r"c:\Users\SimiLemi\Desktop\gp data collection\chrome_profile_search_click"
    os.makedirs(profile_dir, exist_ok=True)
    
    # Launch real Google Chrome via subprocess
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
            
            # Print initial text of the call button
            btn = page.locator("#listing_call_button").first
            if await btn.count() > 0:
                print("Call button text before click:", await btn.inner_text())
                
                # Let's check parent result box text
                parent = page.locator(".resultbox").first
                print("Result card text before click:", await parent.inner_text())
                
                print("Clicking 'Show Number'...")
                await btn.click()
                
                # Wait for update
                await page.wait_for_timeout(4000)
                
                # Print button text and card text after click
                print("\nCall button text after click:", await btn.inner_text())
                print("Result card text after click:", await parent.inner_text())
                
                # Take screenshot to verify visually
                await page.screenshot(path="search_after_click.png")
                print("Screenshot saved to search_after_click.png")
            else:
                print("No call button found.")
                
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
