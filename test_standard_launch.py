import asyncio
from playwright.async_api import async_playwright
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

async def main():
    try:
        async with async_playwright() as p:
            print("Launching standard Playwright Chromium browser...")
            browser = await p.chromium.launch(
                headless=False,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-first-run"
                ]
            )
            context = await browser.new_context()
            
            # Geolocation grant
            await context.grant_permissions(["geolocation"])
            await context.set_geolocation({"latitude": 11.0168, "longitude": 76.9558})
            
            await context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)
            
            page = await context.new_page()
            
            print("Visiting Homepage...")
            await page.goto("https://www.justdial.com", wait_until="domcontentloaded", timeout=25000)
            await page.wait_for_timeout(3000)
            
            url = "https://www.justdial.com/Coimbatore/Pet-Boarding-Services/nct-11270297"
            print(f"Navigating to: {url}...")
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(8000)
            
            title = await page.title()
            print("Page Title:", title)
            
            cards_count = await page.locator(".resultbox").count()
            print("Listing cards found:", cards_count)
            
            await page.screenshot(path="standard_launch_debug.png")
            print("Screenshot saved to standard_launch_debug.png")
            
            await browser.close()
    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    asyncio.run(main())
