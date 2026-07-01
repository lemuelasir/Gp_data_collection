import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
import json
import subprocess
import os
import sys
import re

sys.stdout.reconfigure(encoding='utf-8')

def clean_text(text):
    if not text:
        return ""
    return re.sub(r'\s+', ' ', text).strip()

async def main():
    profile_dir = r"c:\Users\SimiLemi\Desktop\gp data collection\chrome_profile_parser_real"
    os.makedirs(profile_dir, exist_ok=True)
    
    # Launch Chrome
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
            print(f"Navigating to {url}...")
            await page.goto(url, wait_until="domcontentloaded")
            await page.wait_for_timeout(5000)
            
            # Setup tab listener in case it opens in a new tab
            new_page_event = asyncio.Event()
            new_tab_ref = []
            
            async def handle_new_page(new_p):
                print("New tab opened!")
                new_tab_ref.append(new_p)
                new_page_event.set()
                
            context.on("page", handle_new_page)
            
            # Click first title
            title_link = page.locator(".resultbox a.resultbox_title_anchorbox").first
            if await title_link.count() > 0:
                print("Clicking title link...")
                await title_link.click()
                
                # Wait up to 5 seconds to see if it opened in a new tab
                try:
                    await asyncio.wait_for(new_page_event.wait(), timeout=5)
                except asyncio.TimeoutError:
                    pass
                
                if new_tab_ref:
                    detail_page = new_tab_ref[0]
                    await detail_page.wait_for_load_state("domcontentloaded")
                else:
                    detail_page = page
                    # Wait for same-tab URL to change (no longer containing "/search?")
                    print("Waiting for same-tab URL to change...")
                    await detail_page.wait_for_url(lambda u: "/search" not in u, timeout=15000)
                    await detail_page.wait_for_load_state("domcontentloaded")
                
                await detail_page.wait_for_timeout(5000)
                print(f"Loaded Details Page URL: {detail_page.url}")
                print(f"Loaded Details Page Title: {await detail_page.title()}")
                
                # Click 'Follow us' to reveal social links
                follow_btn = detail_page.locator("span:has-text('Follow us'), div:has-text('Follow us')").first
                if await follow_btn.count() > 0 and await follow_btn.is_visible():
                    try:
                        print("Clicking 'Follow us'...")
                        await follow_btn.click()
                        await detail_page.wait_for_timeout(1000)
                    except Exception as e:
                        print("Error clicking Follow us:", e)
                
                # Click 'Show Number' and listen to callallocate response
                phone_number = "Not Found"
                phone_event = asyncio.Event()
                
                async def handle_response(response):
                    nonlocal phone_number
                    if "callallocate" in response.url:
                        try:
                            res_json = await response.json()
                            phone_number = res_json.get("result", {}).get("vn", "Not Found")
                            print(f"Intercepted phone number from API: {phone_number}")
                            phone_event.set()
                        except Exception as e:
                            print("Error parsing phone response:", e)
                
                detail_page.on("response", handle_response)
                
                # Find and click Show Number button on details page
                show_num_btn = detail_page.locator(".company_info_call_btn, .action_item_call, span:has-text('Show Number')").first
                if await show_num_btn.count() > 0:
                    print("Clicking 'Show Number' to fetch phone number...")
                    await show_num_btn.click()
                    try:
                        await asyncio.wait_for(phone_event.wait(), timeout=5)
                    except asyncio.TimeoutError:
                        print("Timeout waiting for phone number API response.")
                
                # Extract DOM elements
                html = await detail_page.content()
                soup = BeautifulSoup(html, "html.parser")
                
                # 1. Name
                name = ""
                name_el = soup.find("h1")
                if name_el:
                    name = clean_text(name_el.text)
                
                # 2. Description
                description = ""
                desc_el = soup.find(class_=re.compile(r"about_section|about_content|vendor_description|overview_content|description_text|about_us"))
                if desc_el:
                    description = clean_text(desc_el.text)
                else:
                    for div in soup.find_all(["div", "section", "p"]):
                        t = div.text.strip()
                        if t.startswith("About Us") or t.startswith("Overview") or "Overview" in t[:30] or "About Us" in t[:30]:
                            if len(t) > len(description):
                                description = clean_text(t)
                                
                # 3. Categories
                categories = []
                for el in soup.find_all(class_=re.compile(r"category|tag|keyword|vendor_category|cat_tags")):
                    txt = clean_text(el.text)
                    if txt and len(txt) < 50 and txt not in categories:
                        categories.append(txt)
                
                # 4. Address
                address = ""
                address_el = soup.find("address")
                if address_el:
                    address = clean_text(address_el.text)
                else:
                    addr_box = soup.find(class_=re.compile(r"address_box|vendorinfo_address|addr_text"))
                    if addr_box:
                        address = clean_text(addr_box.text)
                
                # 5. Open/Close Time
                open_time = ""
                close_time = ""
                time_text = ""
                time_el = soup.find(class_=re.compile(r"hours_operation|open_close|operating_hours|timing|timing_box"))
                if time_el:
                    time_text = clean_text(time_el.text)
                else:
                    for el in soup.find_all(class_=re.compile(r"time|hour")):
                        t = clean_text(el.text)
                        if any(x in t.lower() for x in ["open", "close", "timing", "hrs"]):
                            if len(t) < 100:
                                time_text = t
                                break
                
                match = re.search(r'(\d{1,2}:\d{2}\s*(?:AM|PM|am|pm))\s*-\s*(\d{1,2}:\d{2}\s*(?:AM|PM|am|pm))', time_text)
                if match:
                    open_time = match.group(1)
                    close_time = match.group(2)
                elif "24 hrs" in time_text.lower():
                    open_time = "12:00 AM"
                    close_time = "12:00 AM"
                else:
                    match2 = re.search(r'(\d{1,2}(?::\d{2})?\s*(?:AM|PM|am|pm))\s*(?:to|-)\s*(\d{1,2}(?::\d{2})?\s*(?:AM|PM|am|pm))', time_text)
                    if match2:
                        open_time = match2.group(1)
                        close_time = match2.group(2)
                
                # 6. Website
                website = ""
                for a in soup.find_all("a", href=True):
                    href = a["href"]
                    text = a.text.lower()
                    if "website" in text or "dtjlink" in href or "visit our website" in text:
                        website = href
                        break
                        
                # 7. Social Links
                socials = {"facebook": "", "instagram": "", "youtube": "", "pinterest": ""}
                for a in soup.find_all("a", href=True):
                    href = a["href"].lower()
                    for platform in socials.keys():
                        if platform in href:
                            socials[platform] = a["href"]
                            
                # 8. Images
                image_urls = []
                for img in soup.find_all("img", src=True):
                    src = img["src"]
                    if "content.jdmagicbox.com" in src or "images.jdmagicbox.com" in src:
                        if not src.startswith("data:") and src not in image_urls:
                            image_urls.append(src)
                
                print("\n--- SCRAPED RESULTS ---")
                print("Name:", name)
                print("Phone:", phone_number)
                print("Description:", description)
                print("Categories:", categories)
                print("Address:", address)
                print("Open Time:", open_time if open_time else time_text)
                print("Close Time:", close_time)
                print("Website:", website)
                print("Facebook:", socials["facebook"])
                print("Instagram:", socials["instagram"])
                print("YouTube:", socials["youtube"])
                print("Pinterest:", socials["pinterest"])
                print("Images Found:", len(image_urls))
                if image_urls:
                    print("First Image:", image_urls[0])
                    
                if new_tab_ref:
                    await detail_page.close()
            else:
                print("No title link found.")
                
            await browser.close()
    finally:
        proc.terminate()
        proc.wait()

if __name__ == "__main__":
    asyncio.run(main())
