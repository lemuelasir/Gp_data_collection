import asyncio
from playwright.async_api import async_playwright
import json
import subprocess
import time
import os

async def main():
    profile_dir = r"c:\Users\SimiLemi\Desktop\gp data collection\chrome_profile_cdp"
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
    
    print("Launching real Chrome process...")
    proc = subprocess.Popen(chrome_cmd)
    
    # Give it a few seconds to start
    await asyncio.sleep(5)
    
    try:
        async with async_playwright() as p:
            print("Connecting Playwright over CDP to localhost:9222...")
            browser = await p.chromium.connect_over_cdp("http://localhost:9222")
            
            # Use the existing context of the launched Chrome
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else await context.new_page()
            
            url = "https://www.justdial.com/Bangalore/Pet-Chefin-Cox-Town/080PXX80-XX80-211118213111-P9M8_BZDET"
            print(f"Navigating to {url}...")
            
            response = await page.goto(url, wait_until="domcontentloaded")
            print(f"Status: {response.status if response else 'No response'}")
            
            # Wait for content to render
            await page.wait_for_timeout(5000)
            
            # Take a screenshot
            await page.screenshot(path="details_page_cdp.png")
            print("Screenshot saved to details_page_cdp.png")
            
            html = await page.content()
            print(f"Content Length: {len(html)}")
            print("Content Snippet:", html[:500])
            
            # Get business name
            name_selector = "h1, [class*='name'], [class*='title']"
            names = await page.eval_on_selector_all(name_selector, "elements => elements.map(el => ({tag: el.tagName, text: el.innerText, class: el.className}))")
            print("\n--- Name Elements ---")
            for n in names[:5]:
                print(n)
                
            # Get website link
            websites = await page.eval_on_selector_all("a", "elements => elements.map(el => ({href: el.href, text: el.innerText, class: el.className}))")
            print("\n--- A tags with website/social keywords ---")
            for w in websites:
                href = w['href'].lower()
                text = w['text'].lower()
                if any(k in href or k in text for k in ['website', 'facebook', 'instagram', 'youtube', 'pinterest', 'twitter', 'social']):
                    print(w)

            # Get open/close time
            times = await page.eval_on_selector_all("[class*='time'], [class*='hour'], [class*='open'], [class*='close']", "elements => elements.map(el => ({tag: el.tagName, text: el.innerText, class: el.className}))")
            print("\n--- Time Elements (subset) ---")
            for t in times[:10]:
                if t['text'].strip():
                    print(t)
                    
            # Get address
            addresses = await page.eval_on_selector_all("[class*='address'], [class*='addr'], [class*='location']", "elements => elements.map(el => ({tag: el.tagName, text: el.innerText, class: el.className}))")
            print("\n--- Address Elements (subset) ---")
            for a in addresses[:10]:
                if a['text'].strip():
                    print(a)

            # Get images
            images = await page.eval_on_selector_all("img", "elements => elements.map(el => ({src: el.src, alt: el.alt}))")
            print("\n--- Image Tags (subset) ---")
            for img in images[:10]:
                if img['src']:
                    print(img)
            
            await browser.close()
    finally:
        # Terminate the Chrome process
        proc.terminate()
        proc.wait()
        print("Chrome process terminated.")

if __name__ == "__main__":
    asyncio.run(main())
