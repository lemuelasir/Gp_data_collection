import asyncio
from playwright.async_api import async_playwright
import json
import subprocess
import os

async def main():
    profile_dir = r"c:\Users\SimiLemi\Desktop\gp data collection\chrome_profile_click"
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
            
            url = "https://www.justdial.com/Bangalore/Pet-Chefin-Cox-Town/080PXX80-XX80-211118213111-P9M8_BZDET"
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_timeout(5000)
            
            # Click "Show Number"
            show_num = page.locator("span:has-text('Show Number')").first
            if await show_num.is_visible():
                print("Clicking Show Number...")
                await show_num.click()
            else:
                print("Show Number not visible, clicking call button...")
                await page.locator(".call_btn").first.click()
                
            # Wait for modal to appear and load
            await page.wait_for_timeout(5000)
            
            # Print DOM elements of any dialog/modal or class containing contact/phone/modal
            selectors = [
                "[class*='modal']",
                "[class*='dialog']",
                "[class*='popup']",
                "[class*='contact']",
                "[class*='phone']",
                "[class*='call']",
                "h2",
                "h3"
            ]
            
            print("\n--- Diagnostic Element Dump ---")
            for sel in selectors:
                try:
                    locator = page.locator(sel)
                    count = await locator.count()
                    for i in range(count):
                        el = locator.nth(i)
                        if await el.is_visible():
                            txt = await el.inner_text()
                            if txt.strip():
                                print(f"Selector: {sel} [{i}] | Class: {await el.evaluate('el => el.className')} | Text: {txt.strip()}")
                except Exception as e:
                    pass

            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
