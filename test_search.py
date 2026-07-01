import asyncio
from playwright.async_api import async_playwright
import json
import subprocess
import os
import sys

# Reconfigure stdout to UTF-8 to avoid encoding crashes on Windows
sys.stdout.reconfigure(encoding='utf-8')

async def main():
    profile_dir = r"c:\Users\SimiLemi\Desktop\gp data collection\chrome_profile_search"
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
            
            # Start on homepage to establish cookies
            await page.goto("https://www.justdial.com", wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            # Go to search results page
            url = "https://www.justdial.com/Bangalore/search?q=pet-service-provider"
            print(f"Navigating to {url}...")
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_timeout(5000)
            
            # Extract links
            links = await page.eval_on_selector_all("a", 
                "elements => elements.map(el => ({href: el.href, text: el.innerText}))")
            
            print("\n--- Listing Links Extracted ---")
            found_urls = set()
            for link in links:
                href = link['href']
                text = link['text'].strip()
                # Just Dial business detail links are usually structured with City/Name/ID
                if "/Bangalore/" in href and not any(x in href.lower() for x in ["/search", "/functions", "/gallery", "/review", "/blog", "/news", "/jobs"]):
                    # Ensure it looks like a details URL (typically ends with unique alphanumeric ID)
                    parts = href.rstrip('/').split('/')
                    if len(parts) >= 5 and '-' in parts[-1]:
                        if href not in found_urls:
                            found_urls.add(href)
                            print(f"Name: {text} | URL: {href}")
                            
            print(f"\nTotal detail URLs found: {len(found_urls)}")
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
