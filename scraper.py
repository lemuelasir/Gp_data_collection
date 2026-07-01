import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
import csv
import json
import subprocess
import os
import sys
import re
import random

sys.stdout.reconfigure(encoding='utf-8')

def clean_text(text):
    if not text:
        return ""
    return re.sub(r'\s+', ' ', text).strip()

async def get_inputs():
    print("=" * 60)
    print("           JUST DIAL WEB SCRAPER FOR PET SERVICES")
    print("=" * 60)
    query = "Pet service provider"
    city = "Bangalore"
    max_results = 5
    print(f"Scraping config: Query='{query}', City='{city}', Max Results={max_results}")
    return query, city, max_results

async def main():
    query, city, max_results = await get_inputs()
    
    # Set up profile directory
    profile_dir = r"c:\Users\SimiLemi\Desktop\gp data collection\chrome_profile_scraper"
    os.makedirs(profile_dir, exist_ok=True)
    
    # Launch Chrome subprocess on remote debugging port 9222
    chrome_cmd = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "--remote-debugging-port=9222",
        f"--user-data-dir={profile_dir}",
        "--disable-blink-features=AutomationControlled",
        "--no-first-run",
        "--no-default-browser-check"
    ]
    
    print("\nStarting Google Chrome browser...")
    proc = subprocess.Popen(chrome_cmd)
    # Wait for Chrome to fully initialize
    await asyncio.sleep(5)
    
    # Output CSV configuration
    csv_file = "pet_service_providers.csv"
    csv_headers = [
        "Name", "Phone", "Description", "Categories", "Address", 
        "Open Time", "Close Time", "Website", "Facebook", 
        "Instagram", "YouTube", "Pinterest", "Image"
    ]
    
    # Initialize CSV file with headers
    with open(csv_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(csv_headers)
        
    print(f"Initialized output file: {csv_file}")
    
    try:
        async with async_playwright() as p:
            # Connect Playwright
            print("Connecting Playwright over CDP to localhost:9222...")
            browser = await p.chromium.connect_over_cdp("http://localhost:9222")
            context = browser.contexts[0]
            context.set_default_navigation_timeout(60000)
            page = context.pages[0] if context.pages else await context.new_page()
            
            # Establish base Just Dial session cookies by hitting the homepage
            print("Loading Just Dial homepage to initialize session...")
            await page.goto("https://www.justdial.com", wait_until="domcontentloaded")
            await page.wait_for_timeout(3000)
            
            # Navigate to Search Page
            search_query_formatted = query.lower().replace(" ", "-")
            search_url = f"https://www.justdial.com/{city}/{search_query_formatted}"
            print(f"Navigating to search page: {search_url}...")
            await page.goto(search_url, wait_until="domcontentloaded")
            await page.wait_for_timeout(5000)
            
            # Scroll to load listings
            print("Scrolling page to load listings...")
            prev_cards_count = 0
            for i in range(5):  # scroll a few times to get enough listing elements
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await page.wait_for_timeout(2000)
                cards_count = await page.locator(".resultbox").count()
                print(f"Scroll {i+1}: Found {cards_count} listings...")
                if cards_count >= max_results:
                    break
                if cards_count == prev_cards_count:
                    break
                prev_cards_count = cards_count
                
            # Get result boxes
            cards_count = await page.locator(".resultbox").count()
            print(f"\nFound total {cards_count} listings on the search page.")
            
            # We will fetch up to max_results listings
            total_to_process = min(cards_count, max_results)
            print(f"Processing first {total_to_process} listings...")
            
            for idx in range(total_to_process):
                print(f"\n--- Scraping Listing {idx+1}/{total_to_process} ---")
                
                # Re-locate card
                card = page.locator(".resultbox").nth(idx)
                title_link = card.locator("a.resultbox_title_anchorbox").first
                
                if await title_link.count() == 0:
                    print("Title link not found for this card, skipping...")
                    continue
                    
                title_text = await title_link.inner_text()
                print(f"Target Business: {title_text.strip()}")
                
                # 1. Click "Show Number" ON THE SEARCH PAGE and intercept response
                phone_number = "Not Found"
                phone_event = asyncio.Event()
                
                async def handle_response(response):
                    nonlocal phone_number
                    if "callallocate" in response.url:
                        try:
                            res_json = await response.json()
                            phone_number = res_json.get("result", {}).get("vn", "Not Found")
                            print(f"Intercepted phone number from search API: {phone_number}")
                            phone_event.set()
                        except Exception as e:
                            pass
                            
                page.on("response", handle_response)
                
                # Find call button in current card (using div.callbutton to target the active button)
                call_btn = card.locator("div.callbutton").first
                if await call_btn.count() > 0:
                    try:
                        print("Clicking call button on search results page...")
                        await call_btn.scroll_into_view_if_needed()
                        await call_btn.click()
                        # Wait up to 6 seconds for response
                        await asyncio.wait_for(phone_event.wait(), timeout=6)
                    except asyncio.TimeoutError:
                        print("Phone API response timed out on search page.")
                    except Exception as e:
                        print("Error clicking call button on search page:", e)
                
                # Remove listener to prevent memory leaks and collision
                page.remove_listener("response", handle_response)
                
                # If a login modal appeared, dismiss it by pressing Escape
                await page.keyboard.press("Escape")
                await page.wait_for_timeout(1000)
                
                # 2. Click title link to navigate to details
                new_page_event = asyncio.Event()
                new_tab_ref = []
                
                async def handle_new_page(new_p):
                    new_tab_ref.append(new_p)
                    new_page_event.set()
                    
                context.on("page", handle_new_page)
                
                print("Clicking title link to navigate to details page...")
                await title_link.click()
                
                # Wait for navigation
                try:
                    await asyncio.wait_for(new_page_event.wait(), timeout=4)
                except asyncio.TimeoutError:
                    pass
                
                context.remove_listener("page", handle_new_page)
                
                if new_tab_ref:
                    detail_page = new_tab_ref[0]
                    await detail_page.wait_for_load_state("domcontentloaded")
                else:
                    detail_page = page
                    # Wait for same-tab URL change
                    try:
                        await detail_page.wait_for_url(lambda u: "/search" not in u, timeout=15000)
                        await detail_page.wait_for_load_state("domcontentloaded")
                    except Exception as e:
                        print("Timeout waiting for navigation URL change, skipping details...")
                        continue
                
                # Sleep a bit to let details render
                await detail_page.wait_for_timeout(4000)
                
                # Extract DOM elements from details page
                detail_html = await detail_page.content()
                soup = BeautifulSoup(detail_html, "html.parser")
                
                # Name
                name = ""
                name_el = soup.find("h1")
                if name_el:
                    name = clean_text(name_el.text)
                else:
                    name = clean_text(title_text)
                    
                # Description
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
                                
                # Categories
                categories = []
                for el in soup.find_all(class_=re.compile(r"category|tag|keyword|vendor_category|cat_tags")):
                    txt = clean_text(el.text)
                    if txt and len(txt) < 50 and txt not in categories:
                        categories.append(txt)
                categories_str = ", ".join(categories)
                
                # Address
                address = ""
                address_el = soup.find("address")
                if address_el:
                    address = clean_text(address_el.text)
                else:
                    addr_box = soup.find(class_=re.compile(r"address_box|vendorinfo_address|addr_text"))
                    if addr_box:
                        address = clean_text(addr_box.text)
                        
                # Open/Close Time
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
                if not open_time and time_text:
                    open_time = time_text
                
                # Click 'Follow us' to reveal social links
                follow_btn = detail_page.locator("span:has-text('Follow us'), div:has-text('Follow us'), a:has-text('Follow us')").first
                if await follow_btn.count() > 0 and await follow_btn.is_visible():
                    try:
                        await follow_btn.click()
                        await detail_page.wait_for_timeout(1000)
                        # Re-parse html to get loaded links
                        detail_html = await detail_page.content()
                        soup = BeautifulSoup(detail_html, "html.parser")
                    except:
                        pass
                
                # Website
                website = ""
                for a in soup.find_all("a", href=True):
                    href = a["href"]
                    text = a.text.lower()
                    if "website" in text or "dtjlink" in href or "visit our website" in text:
                        website = href
                        break
                        
                # Social Links (filtered to avoid JD's own social profiles)
                socials = {"facebook": "", "instagram": "", "youtube": "", "pinterest": ""}
                for a in soup.find_all("a", href=True):
                    href = a["href"].lower()
                    if "justdial" in href or "jd_" in href:
                        continue
                    for platform in socials.keys():
                        if platform in href:
                            socials[platform] = a["href"]
                            
                # Images
                image_urls = []
                for img in soup.find_all("img", src=True):
                    src = img["src"]
                    if "content.jdmagicbox.com" in src or "images.jdmagicbox.com" in src:
                        if not src.startswith("data:") and src not in image_urls:
                            image_urls.append(src)
                main_image = image_urls[0] if image_urls else ""
                
                # Write to CSV
                row = [
                    name, phone_number, description, categories_str, address, 
                    open_time, close_time, website, socials["facebook"], 
                    socials["instagram"], socials["youtube"], socials["pinterest"], 
                    main_image
                ]
                with open(csv_file, "a", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow(row)
                    
                print(f"Scraped and saved: {name} | Phone: {phone_number} | Web: {website}")
                
                # Navigate back/close tab
                if new_tab_ref:
                    await detail_page.close()
                else:
                    print("Navigating back to search page...")
                    await page.go_back(wait_until="domcontentloaded")
                    await page.wait_for_timeout(5000)
                    
                # Human-like delay
                delay = random.uniform(3.0, 6.0)
                print(f"Waiting {delay:.2f} seconds before next listing...")
                await asyncio.sleep(delay)
                
            await browser.close()
            print("\n" + "=" * 60)
            print(f"Scraping completed! Data saved to '{csv_file}'")
            print("=" * 60)
            
    finally:
        # Cleanly terminate Chrome process
        proc.terminate()
        proc.wait()
        print("Chrome browser closed.")

if __name__ == "__main__":
    asyncio.run(main())
