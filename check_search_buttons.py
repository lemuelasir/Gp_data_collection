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
            
            await page.goto("https://www.justdial.com", wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            url = "https://www.justdial.com/Bangalore/search?q=pet-service-provider"
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_timeout(5000)
            
            # Find all buttons/links that contain "Show Number" or "Call" or have class call
            elements = await page.eval_on_selector_all("[class*='call'], a, button, div", 
                """elements => elements.filter(el => {
                    let txt = (el.innerText || '').toLowerCase();
                    return txt.includes('show number') || txt.includes('call');
                }).map(el => {
                    let attrs = {};
                    for (let attr of el.attributes) {
                        attrs[attr.name] = attr.value;
                    }
                    return {
                        tag: el.tagName,
                        class: el.className,
                        text: el.innerText.substring(0, 50),
                        attributes: attrs
                    };
                })"""
            )
            
            print("\n--- Inspecting Buttons/Elements ---")
            for idx, el in enumerate(elements[:15]):
                print(f"\n[{idx}] Tag: {el['tag']} | Class: {el['class']}")
                print(f"Text: {el['text']}")
                print("Attributes:", json.dumps(el['attributes'], indent=2))
                
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
