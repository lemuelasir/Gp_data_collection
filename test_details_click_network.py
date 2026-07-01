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
            
            # Navigate to homepage
            await page.goto("https://www.justdial.com", wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            # Search page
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
            
            print(f"Details Page Loaded: {page.url}")
            
            # Listen to ALL responses
            responses = []
            async def handle_response(response):
                responses.append(response)
                
            page.on("response", handle_response)
            
            # Click Show Number
            show_num_btn = page.locator(".company_info_call_btn, .action_item_call, span:has-text('Show Number')").first
            if await show_num_btn.count() > 0:
                print("Clicking 'Show Number' on details page...")
                await show_num_btn.click()
                await page.wait_for_timeout(10000)
            else:
                print("Show Number button not found.")
                
            print("\n--- Network Responses Captured After Click ---")
            for idx, res in enumerate(responses):
                url = res.url
                # Print any response containing ajax, justdial, API, or JSON
                if "justdial.com" in url:
                    try:
                        ct = res.headers.get("content-type", "")
                        status = res.status
                        print(f"[{idx}] URL: {url} | Content-Type: {ct} | Status: {status}")
                        if "json" in ct or "text" in ct:
                            body = await res.text()
                            print(f"    Body snippet: {body[:300]}")
                    except Exception as e:
                        print(f"[{idx}] URL: {url} (Error reading body: {e})")
                        
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
