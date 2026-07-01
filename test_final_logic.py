import asyncio
from playwright.async_api import async_playwright
import json
import subprocess
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

async def main():
    profile_dir = r"c:\Users\SimiLemi\Desktop\gp data collection\chrome_profile_final"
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
            
            # Navigate to homepage
            await page.goto("https://www.justdial.com", wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            # Go to search results page
            url = "https://www.justdial.com/Bangalore/search?q=pet-service-provider"
            print(f"Navigating to {url}...")
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_timeout(5000)
            
            # Find the first card title link using .resultbox_title_anchorbox
            title_link = page.locator(".resultbox a.resultbox_title_anchorbox").first
            
            if await title_link.count() > 0:
                text = await title_link.inner_text()
                href = await title_link.get_attribute("href")
                print(f"Found title link: Text='{text.strip()}' | Href={href}")
                
                # Check for new tabs
                new_page_event = asyncio.Event()
                new_tab_ref = []
                
                async def handle_new_page(new_p):
                    print("New tab detected!")
                    new_tab_ref.append(new_p)
                    new_page_event.set()
                
                context.on("page", handle_new_page)
                
                print("Clicking title link to navigate to details...")
                # To prevent navigation hangs, we trigger click and wait
                await title_link.click()
                
                # Wait to see if a new tab opens or if the same page navigates
                try:
                    await asyncio.wait_for(new_page_event.wait(), timeout=5)
                except asyncio.TimeoutError:
                    pass
                
                if new_tab_ref:
                    # Navigation opened in a new tab
                    detail_page = new_tab_ref[0]
                    await detail_page.wait_for_load_state("domcontentloaded")
                    print("\n--- Details Page (New Tab) ---")
                    print("URL:", detail_page.url)
                    print("Title:", await detail_page.title())
                    html = await detail_page.content()
                    print("HTML Length:", len(html))
                    await detail_page.close()
                else:
                    # Same tab navigation
                    await page.wait_for_load_state("domcontentloaded")
                    print("\n--- Details Page (Same Tab) ---")
                    print("URL:", page.url)
                    print("Title:", await page.title())
                    html = await page.content()
                    print("HTML Length:", len(html))
            else:
                print("Could not find '.resultbox a.resultbox_title_anchorbox' element.")
                
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
