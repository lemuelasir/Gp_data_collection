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
            
            url = "https://www.justdial.com/Bangalore/search?q=pet-service-provider"
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_timeout(5000)
            
            cards = await page.locator(".resultbox").all()
            print(f"Total cards found: {len(cards)}")
            
            for idx, card in enumerate(cards[:5]):
                # Get card title
                title_el = card.locator("a.resultbox_title_anchorbox").first
                title = await title_el.inner_text() if await title_el.count() > 0 else "Unknown Title"
                print(f"\nCard [{idx}] Title: {title.strip()}")
                
                # Print all child elements of the card that contain "call" or "number" or "phone"
                elements = await card.locator("*").all()
                found_buttons = []
                for el in elements:
                    try:
                        tag = await el.evaluate("el => el.tagName")
                        cls = await el.get_attribute("class") or ""
                        el_id = await el.get_attribute("id") or ""
                        txt = await el.inner_text() or ""
                        
                        if "call" in cls.lower() or "call" in el_id.lower() or "phone" in cls.lower() or "number" in txt.lower():
                            # Filter to keep unique elements or ones that look like call buttons
                            html = await el.evaluate("el => el.outerHTML")
                            found_buttons.append({
                                "tag": tag,
                                "class": cls,
                                "id": el_id,
                                "text": txt.strip(),
                                "html": html[:150]
                            })
                    except Exception as e:
                        pass
                
                print(f"Found {len(found_buttons)} candidate elements inside card:")
                for b in found_buttons[:10]:
                    print(f"  Tag: {b['tag']} | Class: {b['class']} | ID: {b['id']} | Text: '{b['text']}'")
                    print(f"    HTML: {b['html']}")
                    
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
