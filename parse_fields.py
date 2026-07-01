from bs4 import BeautifulSoup
import re
import json

def clean_text(text):
    if not text:
        return ""
    return re.sub(r'\s+', ' ', text).strip()

def main():
    # Read the diagnostic details page HTML we printed in final logic test
    # (Since we didn't save the HTML content to a file in task 297, let's write a script to load the page again and save the HTML, then parse it).
    # Wait, we can write a script that does BOTH: loads the page, saves HTML, and runs our parsing logic!
    pass

if __name__ == "__main__":
    # We will write the full loader and parser here to verify selectors
    import asyncio
    from playwright.async_api import async_playwright
    import subprocess
    import os

    async def run_parser():
        profile_dir = r"c:\Users\SimiLemi\Desktop\gp data collection\chrome_profile_parser"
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
                
                # Navigate to details page by click
                title_link = page.locator(".resultbox a.resultbox_title_anchorbox").first
                await title_link.click()
                await page.wait_for_timeout(5000)
                
                # We are on the details page. Click 'Follow us' to reveal social links if needed
                follow_btn = page.locator("span:has-text('Follow us'), div:has-text('Follow us')").first
                if await follow_btn.count() > 0 and await follow_btn.is_visible():
                    try:
                        await follow_btn.click()
                        await page.wait_for_timeout(1000)
                    except:
                        pass
                
                # Now extract elements
                html = await page.content()
                soup = BeautifulSoup(html, "html.parser")
                
                # 1. Name
                name = ""
                name_el = soup.find("h1")
                if name_el:
                    name = clean_text(name_el.text)
                print("Extracted Name:", name)
                
                # 2. Address
                address = ""
                address_el = soup.find("address")
                if address_el:
                    address = clean_text(address_el.text)
                elif soup.find(class_=re.compile(r"address_box|vendorinfo_address")):
                    address = clean_text(soup.find(class_=re.compile(r"address_box|vendorinfo_address")).text)
                print("Extracted Address:", address)
                
                # 3. Description
                description = ""
                # Check for About Us, Overview, or Description sections
                desc_el = soup.find(class_=re.compile(r"about_section|about_content|vendor_description|overview_content|description_text"))
                if desc_el:
                    description = clean_text(desc_el.text)
                else:
                    # Fallback to look for elements containing "About Us" or "Overview"
                    for div in soup.find_all(["div", "section", "p"]):
                        text = div.text.strip()
                        if text.startswith("About Us") or text.startswith("Overview") or "Overview" in text[:30] or "About Us" in text[:30]:
                            if len(text) > len(description):
                                description = clean_text(text)
                print("Extracted Description:", description[:200])
                
                # 4. Categories
                categories = []
                # Find category tags (often badges or labels)
                for el in soup.find_all(class_=re.compile(r"category|tag|keyword|vendor_category")):
                    txt = clean_text(el.text)
                    if txt and len(txt) < 50 and txt not in categories:
                        categories.append(txt)
                print("Extracted Categories:", categories)
                
                # 5. Open/Close Time
                open_time = ""
                close_time = ""
                time_text = ""
                # Find elements showing operating hours
                time_el = soup.find(class_=re.compile(r"hours_operation|open_close|operating_hours|timing"))
                if time_el:
                    time_text = clean_text(time_el.text)
                else:
                    # Fallback: look for "Open Now", "Open 24 Hrs", or timing matches
                    for el in soup.find_all(class_=re.compile(r"time|hour")):
                        t = clean_text(el.text)
                        if any(x in t.lower() for x in ["open", "close", "timing", "hrs"]):
                            if len(t) < 100:
                                time_text = t
                                break
                print("Extracted Time Text:", time_text)
                # Parse open_time / close_time from time_text if possible
                # e.g., "Open Now: 9:30 AM - 8:30 PM"
                match = re.search(r'(\d{1,2}:\d{2}\s*(?:AM|PM|am|pm))\s*-\s*(\d{1,2}:\d{2}\s*(?:AM|PM|am|pm))', time_text)
                if match:
                    open_time = match.group(1)
                    close_time = match.group(2)
                elif "24 hrs" in time_text.lower():
                    open_time = "12:00 AM"
                    close_time = "12:00 AM"
                print(f"Parsed Open: {open_time} | Close: {close_time}")
                
                # 6. Website
                website = ""
                # Look for links containing Website or custom redirect link dtjlink
                for a in soup.find_all("a", href=True):
                    href = a["href"]
                    text = a.text.lower()
                    if "website" in text or "dtjlink" in href or "visit our website" in text:
                        # Extract the actual URL from dtjlink if needed, or if it's direct
                        website = href
                        break
                print("Extracted Website:", website)
                
                # 7. Social Links (Facebook, Instagram, YouTube, Pinterest)
                socials = {"facebook": "", "instagram": "", "youtube": "", "pinterest": ""}
                for a in soup.find_all("a", href=True):
                    href = a["href"].lower()
                    for platform in socials.keys():
                        if platform in href:
                            socials[platform] = a["href"]
                print("Extracted Socials:", socials)
                
                # 8. Images (minimum 1)
                image_urls = []
                # Extract image tags
                for img in soup.find_all("img", src=True):
                    src = img["src"]
                    # Ignore small icons, gifs, trackers, data:image
                    if "content.jdmagicbox.com" in src or "images.jdmagicbox.com" in src:
                        if not src.startswith("data:") and src not in image_urls:
                            image_urls.append(src)
                print("Extracted Images count:", len(image_urls))
                if image_urls:
                    print("Sample Image URL:", image_urls[0])
                
                await browser.close()
        finally:
            proc.terminate()
            proc.wait()

    asyncio.run(run_parser())
