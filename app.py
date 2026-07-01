import streamlit as st
import asyncio
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
import pandas as pd
import subprocess
import os
import sys
import re
import csv
import random
import time
import requests

sys.stdout.reconfigure(encoding='utf-8')

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
CHROME_PROFILE_DIR = os.path.join(PROJECT_DIR, "chrome_profile_scraper_ui")
CDP_URL = "http://127.0.0.1:9222"

# ----------------- STREAMLIT PAGE SETUP -----------------
st.set_page_config(
    page_title="Just Dial Smart Scraper Dashboard",
    page_icon="🐕",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Premium Dark Mode Theme Injection
st.markdown("""
    <style>
        /* Base styles */
        .reportview-container {
            background: #0e1117;
        }
        .main .block-container {
            padding-top: 2rem;
            padding-bottom: 2rem;
        }
        h1 {
            color: #00ffcc;
            font-family: 'Outfit', 'Inter', sans-serif;
            font-weight: 700;
            letter-spacing: -0.5px;
        }
        h3 {
            color: #ffffff;
            font-family: 'Outfit', 'Inter', sans-serif;
        }
        /* Custom card styling */
        .metric-card {
            background-color: #1e293b;
            border: 1px solid #334155;
            padding: 1.5rem;
            border-radius: 12px;
            text-align: center;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
            transition: transform 0.2s ease-in-out;
        }
        .metric-card:hover {
            transform: translateY(-2px);
            border-color: #00ffcc;
        }
        .metric-value {
            font-size: 2.25rem;
            font-weight: bold;
            color: #00ffcc;
            margin-bottom: 0.25rem;
        }
        .metric-label {
            font-size: 0.875rem;
            color: #94a3b8;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        }
        /* Button styling */
        div.stButton > button:first-child {
            background-color: #00ffcc;
            color: #0f172a;
            font-weight: bold;
            border: none;
            padding: 0.75rem 2rem;
            border-radius: 8px;
            transition: all 0.3s ease;
            box-shadow: 0 4px 14px 0 rgba(0, 255, 204, 0.3);
        }
        div.stButton > button:first-child:hover {
            background-color: #05d5aa;
            transform: scale(1.02);
            box-shadow: 0 6px 20px 0 rgba(0, 255, 204, 0.5);
        }
    </style>
""", unsafe_allow_html=True)

# ----------------- PARSING UTILITIES -----------------
def clean_text(text):
    if not text:
        return ""
    return re.sub(r'\s+', ' ', text).strip()

def fetch_justdial_suggestions(query, city):
    if not query or len(query.strip()) < 2:
        return []
    url = f"https://auto.127777.com/auto.php?source=77&wap=77&version=2.9&user=1&search={requests.utils.quote(query)}&city={requests.utils.quote(city)}&format=1"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*"
    }
    try:
        response = requests.get(url, headers=headers, timeout=3)
        if response.status_code == 200:
            res_json = response.json()
            results = res_json.get("results", [])
            sugs = []
            seen = set()
            for r in results:
                val = r.get("value", "")
                ncatid = r.get("ncatid", "")
                if val and val.lower() not in seen:
                    seen.add(val.lower())
                    sugs.append({"value": val, "ncatid": ncatid})
            return sugs
    except Exception:
        pass
    return []

def get_chrome_path():
    import os
    paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe")
    ]
    for p in paths:
        if os.path.exists(p):
            return p
    return "chrome.exe"

def get_chrome_short_user_data_dir():
    import os
    user_profile = os.environ.get("USERPROFILE", "")
    short_path = os.path.join(user_profile, "AppData", "Local", "Google", "Chrome", "USERDA~1")
    if os.path.exists(short_path):
        return short_path
    return os.path.join(user_profile, "AppData", "Local", "Google", "Chrome", "User Data")

def is_cdp_available():
    try:
        resp = requests.get(f"{CDP_URL}/json/version", timeout=2)
        return resp.status_code == 200
    except Exception:
        return False

def launch_chrome_for_scraping():
    os.makedirs(CHROME_PROFILE_DIR, exist_ok=True)
    chrome_path = get_chrome_path()
    cmd = [
        chrome_path,
        "--remote-debugging-port=9222",
        f"--user-data-dir={CHROME_PROFILE_DIR}",
        "--disable-blink-features=AutomationControlled",
        "--no-first-run",
        "--no-default-browser-check",
    ]
    return subprocess.Popen(cmd)

def ensure_chrome_cdp():
    if is_cdp_available():
        return None
    proc = launch_chrome_for_scraping()
    for _ in range(15):
        time.sleep(1)
        if is_cdp_available():
            return proc
    proc.terminate()
    raise RuntimeError(
        "Could not start Chrome with remote debugging on port 9222.\n\n"
        "Please install Google Chrome and try again, or run 'Launch Chrome Debugger.bat' manually."
    )

def restart_chrome_in_debugging_mode():
    try:
        subprocess.run(
            "taskkill /F /IM chrome.exe",
            shell=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        time.sleep(2)
    except Exception:
        pass
    launch_chrome_for_scraping()

async def extract_phone_from_card(card, page, timeout=6):
    captured = {"phone": ""}
    phone_event = asyncio.Event()

    async def handle_response(response):
        if "callallocate" in response.url:
            try:
                res_json = await response.json()
                captured["phone"] = res_json.get("result", {}).get("vn", "")
                if captured["phone"]:
                    phone_event.set()
            except Exception:
                pass

    page.on("response", handle_response)
    call_btn = card.locator(
        "div.callbutton, .callcontentbox, .callcontent, span:has-text('Show Number'), a[href^='tel:']"
    ).first
    if await call_btn.count() > 0:
        try:
            await call_btn.scroll_into_view_if_needed()
            await call_btn.click()
            try:
                await asyncio.wait_for(phone_event.wait(), timeout=timeout)
            except Exception:
                pass
        except Exception:
            pass
    page.remove_listener("response", handle_response)

    phone = captured["phone"]
    if not phone:
        for selector in ["a[href^='tel:']", ".callcontent", "[class*='callnumber']", "[class*='mobilesv']"]:
            el = card.locator(selector).first
            if await el.count() > 0:
                text = await el.inner_text() if selector != "a[href^='tel:']" else await el.get_attribute("href")
                if text:
                    phone = re.sub(r"[^\d+]", "", text.replace("tel:", ""))
                    if len(phone) >= 10:
                        break
    await page.keyboard.press("Escape")
    return phone

async def fetch_phone_from_page(target_page, timeout=6):
    captured = {"phone": ""}
    phone_event = asyncio.Event()

    async def handle_response(response):
        if "callallocate" in response.url:
            try:
                res_json = await response.json()
                captured["phone"] = res_json.get("result", {}).get("vn", "")
                if captured["phone"]:
                    phone_event.set()
            except Exception:
                pass

    target_page.on("response", handle_response)
    for selector in [
        "div.callbutton", ".company_info_call_btn", ".action_item_call",
        "span:has-text('Show Number')", "div:has-text('Show Number')",
    ]:
        btn = target_page.locator(selector).first
        if await btn.count() > 0:
            try:
                await btn.scroll_into_view_if_needed()
                await btn.click()
                try:
                    await asyncio.wait_for(phone_event.wait(), timeout=timeout)
                except Exception:
                    pass
                if captured["phone"]:
                    break
            except Exception:
                pass
    target_page.remove_listener("response", handle_response)

    phone = captured["phone"]
    if not phone:
        tel = target_page.locator("a[href^='tel:']").first
        if await tel.count() > 0:
            href = await tel.get_attribute("href") or ""
            phone = re.sub(r"[^\d+]", "", href.replace("tel:", ""))
    await target_page.keyboard.press("Escape")
    return phone

# ----------------- ASYNC SCRAPER ENGINE -----------------
async def scrape_engine(query, city, max_results, mode, progress_bar, status_text, metrics_placeholder, table_placeholder, chrome_proc=None):
    results = []
    start_time = time.time()
    
    async with async_playwright() as p:
        status_text.text("Starting Chrome browser for scraping...")
        if chrome_proc is None and not is_cdp_available():
            chrome_proc = ensure_chrome_cdp()
        
        status_text.text("Connecting Playwright to Chrome...")
        try:
            browser = await p.chromium.connect_over_cdp(CDP_URL)
        except Exception as conn_err:
            raise RuntimeError(
                "Could not connect to Chrome on remote debugging port 9222.\n\n"
                "Click 'Auto-Configure & Restart Chrome' in the sidebar, or run 'Launch Chrome Debugger.bat'."
            ) from conn_err
            
        context = browser.contexts[0]
        context.set_default_navigation_timeout(60000)
        page = context.pages[0] if context.pages else await context.new_page()
        try:
            # Always load homepage first to establish session cookies/headers
            status_text.text("Establishing secure session with Just Dial...")
            try:
                await page.goto("https://www.justdial.com", wait_until="domcontentloaded", timeout=25000)
                await page.wait_for_timeout(3000)
            except Exception:
                pass

            if query.startswith("http://") or query.startswith("https://"):
                search_url = query
                status_text.text(f"Loading search page directly: {search_url}...")
                try:
                    await page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
                except Exception:
                    pass
                await page.wait_for_timeout(4000)
            else:
                # Try to interact with autocomplete on homepage
                city_input_locator = page.locator("#city-auto-sug")
                if await city_input_locator.count() > 0:
                    try:
                        status_text.text("Interacting with location search to select recommended city...")
                        await city_input_locator.click()
                        await page.wait_for_timeout(500)
                        await city_input_locator.press("Control+A")
                        await city_input_locator.press("Backspace")
                        await city_input_locator.press_sequentially(city, delay=120)
                        await page.wait_for_timeout(2500)
                        
                        list_items = await page.locator("li").all()
                        clicked_city = False
                        for li in list_items:
                            text = await li.inner_text()
                            if city.lower() in text.lower():
                                status_text.text(f"Selecting recommended city: {text.strip()}")
                                await li.click()
                                clicked_city = True
                                break
                        
                        if not clicked_city:
                            div_items = await page.locator("div").all()
                            for div in div_items:
                                text = await div.inner_text()
                                cls = await div.get_attribute("class")
                                if cls and "auto" in cls.lower() and city.lower() in text.lower():
                                    status_text.text(f"Selecting recommended city: {text.strip()}")
                                    await div.click()
                                    clicked_city = True
                                    break
                        await page.wait_for_timeout(2000)
                        
                        status_text.text(f"Entering business/service query: '{query}'...")
                        service_input_locator = page.locator("#main-auto")
                        await service_input_locator.click()
                        await service_input_locator.press_sequentially(query, delay=120)
                        await page.wait_for_timeout(3500)
                        
                        suggestions = await page.locator("li.react-autosuggest__suggestion, [id*='react-autowhatever'] li, .react-autosuggest__suggestions-list li").all()
                        if suggestions:
                            first_sug = suggestions[0]
                            sug_text = await first_sug.inner_text()
                            status_text.text(f"Selecting recommended query: '{sug_text.strip()}'")
                            await first_sug.click()
                        else:
                            status_text.text("No query suggestions found, submitting search...")
                            await service_input_locator.press("Enter")
                        
                        status_text.text("Waiting for listings page to load...")
                        await page.wait_for_timeout(6000)
                    except Exception as e:
                        # Fallback to direct navigation if interaction fails
                        search_query_formatted = query.lower().replace(" ", "-")
                        search_url = f"https://www.justdial.com/{city}/{search_query_formatted}"
                        status_text.text(f"Autocomplete interaction failed, fallback loading search page: {search_url}...")
                        await page.goto(search_url, wait_until="domcontentloaded")
                        await page.wait_for_timeout(4000)
                else:
                    # Direct navigation if homepage layout is different
                    search_query_formatted = query.lower().replace(" ", "-")
                    search_url = f"https://www.justdial.com/{city}/{search_query_formatted}"
                    status_text.text(f"Homepage inputs not found, fallback loading search page: {search_url}...")
                    await page.goto(search_url, wait_until="domcontentloaded")
                    await page.wait_for_timeout(4000)
            
            # Check for Unable to Load errors and retry
            content = await page.content()
            if "unable to load" in content.lower() or "try again" in content.lower():
                try_again_btn = page.locator("button:has-text('Try again'), a:has-text('Try again'), div:has-text('Try again')").last
                if await try_again_btn.count() > 0:
                    status_text.text("Just Dial request delayed. Retrying query ('Try again')...")
                    await try_again_btn.click()
                    await page.wait_for_timeout(6000)
                else:
                    status_text.text("Just Dial request delayed. Reloading search page...")
                    await page.reload(wait_until="domcontentloaded")
                    await page.wait_for_timeout(6000)

            # Infinite Scroll
            status_text.text("Scrolling search page to load listings...")
            prev_cards_count = 0
            scroll_attempts = 0
            max_scrolls = 25 if max_results == 9999 else 8
            
            while scroll_attempts < max_scrolls:
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await page.wait_for_timeout(2000)
                cards_count = await page.locator(".resultbox").count()
                status_text.text(f"Scrolling... Loaded {cards_count} listings.")
                
                if max_results != 9999 and cards_count >= max_results:
                    break
                if cards_count == prev_cards_count:
                    # Retry scroll up and down to trigger dynamic loading
                    await page.evaluate("window.scrollBy(0, -300)")
                    await page.wait_for_timeout(500)
                    await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    await page.wait_for_timeout(2000)
                    cards_count = await page.locator(".resultbox").count()
                    if cards_count == prev_cards_count:
                        break # reached end
                prev_cards_count = cards_count
                scroll_attempts += 1
                
            # Get result boxes
            cards_count = await page.locator(".resultbox").count()
            if cards_count == 0:
                status_text.text("No listings found matching your search.")
                return []
                
            total_to_process = min(cards_count, max_results)
            status_text.text(f"Found {cards_count} listings. Extracting initial details from search cards...")
            
            # Initialize results array with empty templates
            for idx in range(total_to_process):
                results.append({
                    "Name": "Loading...", "Phone": "", "Description": "",
                    "Categories": "", "Address": "", "Open Time": "", "Close Time": "",
                    "Website": "", "Facebook": "", "Instagram": "", "YouTube": "", "Pinterest": "",
                    "Image": ""
                })
            
            # Extract basic data and click phone buttons sequentially
            for idx in range(total_to_process):
                card = page.locator(".resultbox").nth(idx)
                title_link = card.locator("a.resultbox_title_anchorbox").first
                
                name_text = "Unknown Business"
                detail_url = ""
                if await title_link.count() > 0:
                    name_text = await title_link.inner_text()
                    href = await title_link.get_attribute("href")
                    if href:
                        detail_url = f"https://www.justdial.com{href}" if href.startswith('/') else href
                
                # Fetch categories
                categories = []
                for el in await card.locator("[class*='category'], [class*='tag']").all():
                    txt = clean_text(await el.inner_text())
                    if txt and len(txt) < 50 and txt not in categories:
                        categories.append(txt)
                categories_str = ", ".join(categories)
                
                # Fetch address
                address = ""
                addr_box = card.locator(".address_box, [class*='address']").first
                if await addr_box.count() > 0:
                    address = clean_text(await addr_box.inner_text())
                
                # Fetch image
                image_url = ""
                img = card.locator("img").first
                if await img.count() > 0:
                    src = await img.get_attribute("src")
                    if src and not src.startswith("data:"):
                        image_url = src
                        
                results[idx].update({
                    "Name": clean_text(name_text),
                    "Categories": categories_str,
                    "Address": address,
                    "Image": image_url,
                    "detail_url": detail_url
                })
                
                phone_number = await extract_phone_from_card(card, page)
                results[idx]["Phone"] = phone_number
                
                # Live update UI table
                df_temp = pd.DataFrame(results).drop(columns=["detail_url"], errors="ignore")
                table_placeholder.dataframe(df_temp)
                
                # Live update metrics
                elapsed = time.time() - start_time
                metrics_placeholder.markdown(f"""
                <div style="display: flex; justify-content: space-around; margin-bottom: 20px;">
                    <div class="metric-card" style="flex: 1; margin: 0 10px;">
                        <div class="metric-value">{cards_count}</div>
                        <div class="metric-label">Total Listings Found</div>
                    </div>
                    <div class="metric-card" style="flex: 1; margin: 0 10px;">
                        <div class="metric-value">{idx + 1}/{total_to_process}</div>
                        <div class="metric-label">Processed (Initial)</div>
                    </div>
                    <div class="metric-card" style="flex: 1; margin: 0 10px;">
                        <div class="metric-value">{elapsed:.1f}s</div>
                        <div class="metric-label">Elapsed Time</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                progress_bar.progress(float((idx + 1) / (total_to_process * 2)))
                await asyncio.sleep(0.5) # small stagger
            
            # --- DEEP SCRAPING SECTION ---
            if mode == "Fast Mode (Parallel Tabs)":
                status_text.text("Starting parallel workers for details page extraction...")
                queue = asyncio.Queue()
                for idx in range(total_to_process):
                    detail_url = results[idx].get("detail_url", "")
                    if detail_url:
                        await queue.put((idx, detail_url))
                
                # Worker definition
                async def worker(w_id):
                    while not queue.empty():
                        item = await queue.get()
                        idx, detail_url = item
                        card_snapshot = dict(results[idx])
                        detail_page = await context.new_page()
                        
                        try:
                            await detail_page.goto(detail_url, wait_until="domcontentloaded", timeout=30000)
                            await detail_page.wait_for_timeout(1500)
                            
                            # Try phone on detail page if missing from search card
                            if not results[idx].get("Phone"):
                                detail_phone = await fetch_phone_from_page(detail_page)
                                if detail_phone:
                                    results[idx]["Phone"] = detail_phone
                            
                            # Click 'Follow us' to reveal social links in the DOM
                            follow_btn = detail_page.locator("span:has-text('Follow us'), div:has-text('Follow us'), a:has-text('Follow us'), [class*='follow']").first
                            if await follow_btn.count() > 0:
                                try:
                                    await follow_btn.scroll_into_view_if_needed()
                                    await follow_btn.click()
                                    await detail_page.wait_for_timeout(1500)
                                except Exception:
                                    pass
                            
                            html = await detail_page.content()
                            soup = BeautifulSoup(html, "html.parser")
                            
                            # 1. Parse Description / Business Summary
                            description_parts = []
                            desc_el = soup.find(class_=re.compile(r"about_section|about_content|vendor_description|overview_content|description_text|about_us"))
                            if desc_el:
                                txt = clean_text(desc_el.text)
                                if txt:
                                    description_parts.append(txt)
                            
                            for header in soup.find_all(["h1", "h2", "h3", "h4", "div", "span"]):
                                txt = clean_text(header.text)
                                if any(k in txt for k in ["About Us", "Overview", "Business Summary", "Services Provided", "Services Offered", "Services"]):
                                    parent = header.parent
                                    sibling = header.find_next_sibling()
                                    if sibling:
                                        sib_txt = clean_text(sibling.text)
                                        if len(sib_txt) > 20 and sib_txt not in description_parts:
                                            description_parts.append(f"{txt}: {sib_txt}")
                                    else:
                                        p_sibling = parent.find_next_sibling()
                                        if p_sibling:
                                            ps_txt = clean_text(p_sibling.text)
                                            if len(ps_txt) > 20 and ps_txt not in description_parts:
                                                description_parts.append(f"{txt}: {ps_txt}")
                                                
                            faq_el = soup.find(class_=re.compile(r"jddtl_overview|faq_section"))
                            if faq_el:
                                txt = clean_text(faq_el.text)
                                if "Frequently Asked" in txt or "FAQ" in txt:
                                    txt = re.sub(r'\s+', ' ', txt).strip()
                                    if len(txt) > 50 and txt not in description_parts:
                                        description_parts.append(txt)
                                        
                            description = " | ".join(description_parts) if description_parts else ""
                            if not description:
                                # Category fallback
                                fallback_tags = []
                                for el in soup.find_all(class_=re.compile(r"category|tag|keyword|vendor_category|cat_tags")):
                                    txt = clean_text(el.text)
                                    if txt and len(txt) < 50 and txt not in fallback_tags:
                                        fallback_tags.append(txt)
                                if fallback_tags:
                                    description = "Provides services in: " + ", ".join(fallback_tags)
                            
                            # 2. Parse Open/Close Times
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
                            
                            # 3. Parse Website from Contact Box (detailsbox_right)
                            website = ""
                            right_box = soup.find(class_=re.compile(r"detailsbox_right|address_box|vendorinfo_box"))
                            if right_box:
                                for a in right_box.find_all("a", href=True):
                                    href = a["href"]
                                    text = a.text.lower()
                                    if "website" in text or "dtjlink" in href or "visit" in text or "address_link" in a.get("class", []):
                                        if "justdial" not in href.lower() and "matrimonial" not in text:
                                            website = href
                                            break
                            if not website:
                                for a in soup.find_all("a", href=True):
                                    href = a["href"]
                                    text = a.text.lower()
                                    if "visit our website" in text or "visit website" in text or "website" in text or "visit" in text:
                                        if "justdial" not in href.lower() and "matrimonial" not in text:
                                            website = href
                                            break
                                            
                            # 4. Parse Socials
                            socials = {"facebook": "", "instagram": "", "youtube": "", "pinterest": ""}
                            right_box = soup.find(class_=re.compile(r"detailsbox_right|address_box|vendorinfo_box|follow"))
                            if right_box:
                                for a in right_box.find_all("a", href=True):
                                    href = a["href"].lower()
                                    if "justdial" in href or "jd_" in href:
                                        continue
                                    for platform in socials.keys():
                                        if platform in href:
                                            socials[platform] = a["href"]
                            
                            # Fallback to whole page for socials if still empty
                            for platform in socials.keys():
                                if not socials[platform]:
                                    for a in soup.find_all("a", href=True):
                                        href = a["href"].lower()
                                        if "justdial" in href or "jd_" in href:
                                            continue
                                        if platform in href:
                                            socials[platform] = a["href"]
                                            break
                                        
                            # 5. Parse Highlights (Categories)
                            highlights = []
                            highlights_section = soup.find(class_=re.compile(r"jddtl_highlights|highlights_section|highlights_slide|highlights_txtbox"))
                            if highlights_section:
                                for el in highlights_section.find_all(["span", "li", "div"]):
                                    txt = clean_text(el.text)
                                    if txt and len(txt) < 100 and "highlights" not in txt.lower() and txt not in highlights:
                                        highlights.append(txt)
                            
                            if not highlights:
                                for el in soup.find_all(class_=re.compile(r"highlights_txtbox|highlights_slide|highlights_item")):
                                    txt = clean_text(el.text)
                                    if txt and len(txt) < 100 and txt not in highlights:
                                        highlights.append(txt)
                                        
                            if not highlights:
                                for a in soup.find_all(class_=re.compile(r"listed_item_anchor|category_link")):
                                    txt = clean_text(a.text)
                                    if txt and len(txt) < 50 and txt not in highlights:
                                        highlights.append(txt)
                                        
                            categories_str = ", ".join(highlights) if highlights else card_snapshot.get("Categories", "")
                            
                            # 6. Parse Images
                            image_urls = []
                            for img in soup.find_all("img", src=True):
                                src = img["src"]
                                if "content.jdmagicbox.com" in src or "images.jdmagicbox.com" in src:
                                    if not src.startswith("data:") and src not in image_urls:
                                        image_urls.append(src)
                            main_image = image_urls[0] if image_urls else card_snapshot.get("Image", "")
                            
                            # Update results
                            results[idx].update({
                                "Description": description,
                                "Categories": categories_str,
                                "Open Time": open_time,
                                "Close Time": close_time,
                                "Website": website,
                                "Facebook": socials["facebook"],
                                "Instagram": socials["instagram"],
                                "YouTube": socials["youtube"],
                                "Pinterest": socials["pinterest"],
                                "Image": main_image
                            })
                            
                            await detail_page.close()
                            
                        except Exception as w_err:
                            print(f"Worker {w_id} error on listing {idx}: {w_err}")
                            try:
                                await detail_page.close()
                            except Exception:
                                pass
                        
                        # Live update UI table
                        df_temp = pd.DataFrame(results).drop(columns=["detail_url"], errors="ignore")
                        table_placeholder.dataframe(df_temp)
                        
                        # Update progress bar
                        processed = total_to_process - queue.qsize()
                        progress_bar.progress(float(0.5 + (processed / (total_to_process * 2))))
                        
                        queue.task_done()
                        await asyncio.sleep(random.uniform(0.5, 1.2))
                
                # Spin up 3 parallel workers
                workers = [asyncio.create_task(worker(i)) for i in range(3)]
                await asyncio.gather(*workers)
                
            else:
                status_text.text("Ultra-Fast Mode: Skipping deep details pages.")
                progress_bar.progress(1.0)
                
            status_text.text("Scraping complete! Disconnected safely.")
        finally:
            pass
            
    return results

# ----------------- STREAMLIT RUN CODE -----------------
def run_scrape(query, city, max_results, mode):
    metrics_placeholder = st.empty()
    progress_bar = st.progress(0.0)
    status_text = st.empty()
    table_placeholder = st.empty()
    
    df_init = pd.DataFrame(columns=[
        "Name", "Phone", "Description", "Categories", "Address", 
        "Open Time", "Close Time", "Website", "Facebook", 
        "Instagram", "YouTube", "Pinterest", "Image"
    ])
    table_placeholder.dataframe(df_init)
    
    chrome_proc = ensure_chrome_cdp()
    
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        results = loop.run_until_complete(
            scrape_engine(
                query, city, max_results, mode, 
                progress_bar, status_text, 
                metrics_placeholder, table_placeholder,
                chrome_proc=chrome_proc,
            )
        )
    finally:
        loop.close()
    return results

# ----------------- MAIN UI LAYOUT -----------------
st.title("🐕 Just Dial Smart Business Scraper")
st.write("Extract un-obfuscated phone numbers, websites, social media links, and images for local businesses instantly.")

# Predefined recommended cities matching Just Dial suggestions
CITIES = [
    "Agartala", "Agra", "Ahmedabad", "Ahmednagar", "Aizawl", "Ajmer", "Akola", "Aligarh", "Allahabad", "Alwar", 
    "Ambala", "Amravati", "Amritsar", "Amroha", "Anand", "Anantapur", "Arrah", "Asansol", "Aurangabad", "Avadi", 
    "Bahraich", "Bally", "Bangalore", "Baranagar", "Barasat", "Bardhaman", "Bareilly", "Bathinda", "Begusarai", "Belgaum", 
    "Bellary", "Bhagalpur", "Bharatpur", "Bhatpara", "Bhavnagar", "Bhilai", "Bhilwara", "Bhimavaram", "Bhind", "Bhiwandi", 
    "Bhiwani", "Bhopal", "Bhubaneswar", "Bhuj", "Bidar", "Bidhan Nagar", "Bihar Sharif", "Bijapur", "Bikaner", "Bilaspur", 
    "Bokaro", "Bongaigaon", "Bulandshahr", "Burhanpur", "Buxar", "Chandigarh", "Chandrapur", "Chapra", "Chennai", "Chittoor", 
    "Coimbatore", "Cuttack", "Darbhanga", "Davangere", "Dehradun", "Deoghar", "Dewas", "Dhanbad", "Dharmavaram", "Dhule", 
    "Dibrugarh", "Dindigul", "Dispur", "Durg", "Durgapur", "Eluru", "Erode", "Etawah", "Faridabad", "Farrukhabad", 
    "Fatehpur", "Firozabad", "Gandhidham", "Gandhinagar", "Gangtok", "Gaya", "Ghaziabad", "Ghazipur", "Giridih", "Gopalpur", 
    "Gorakhpur", "Gudivada", "Gulbarga", "Guntur", "Gurgaon", "Guwahati", "Gwalior", "Hajipur", "Haldia", "Hapur", 
    "Haridwar", "Hassan", "Hazaribagh", "Hindupur", "Hisar", "Hoshiarpur", "Howrah", "Hubli-Dharwad", "Hugli-Chinsurah", "Hyderabad", 
    "Ichalkaranji", "Imphal", "Indore", "Jabalpur", "Jagdalpur", "Jaipur", "Jalandhar", "Jalgaon", "Jalna", "Jammu", 
    "Jamnagar", "Jamshedpur", "Jhansi", "Jodhpur", "Junagadh", "Kadapa", "Kakinada", "Kalyan-Dombivli", "Kamarhati", "Kancheepuram", 
    "Kanpur", "Kapra", "Karafat", "Karamadai", "Karnal", "Karur", "Katihar", "Khammam", "Khandwa", "Kharagpur", 
    "Kochi", "Kolar", "Kolhapur", "Kolkata", "Kollam", "Korba", "Kota", "Kottayam", "Kozhikode", "Kulti", 
    "Kumbakonam", "Kurnool", "Latur", "Loni", "Lucknow", "Ludhiana", "Machilipatnam", "Madanapalle", "Madhyamgram", "Madurai", 
    "Mahbubnagar", "Maheshtala", "Malda", "Malegaon", "Mangalore", "Mango", "Mathura", "Mau", "Meerut", "Mira-Bhayandar", 
    "Mirzapur", "Moradabad", "Morena", "Motihari", "Mughalsarai", "Mumbai", "Munger", "Muzaffarnagar", "Muzaffarpur", "Mysore", 
    "Nadiad", "Nagercoil", "Nagpur", "Naihati", "Nanded", "Nandyal", "Nangloi Jat", "Narasaraopet", "Nashik", "Navi Mumbai", 
    "Nellore", "New Delhi", "Nizamabad", "Noida", "North Dumdum", "Ongole", "Orai", "Ozhukarai", "Pakyong", "Palanpur", 
    "Palakkad", "Pali", "Panaji", "Panchkula", "Panihati", "Panipat", "Panvel", "Parbhani", "Patan", "Pathankot", 
    "Patiala", "Patna", "Pimpri-Chinchwad", "Pithampur", "Pondicherry", "Proddatur", "Pune", "Puri", "Purnia", "Purulia", 
    "Raichur", "Raiganj", "Raipur", "Rajahmundry", "Rajkot", "Rajnandgaon", "Ramagundam", "Rampur", "Ranchi", "Raniganj", 
    "Ratlam", "Raurkela", "Rewa", "Rohtak", "Roorkee", "Sagar", "Saharanpur", "Salem", "Sambalpur", "Sambhal", 
    "Sangli-Miraj & Kupwad", "Satara", "Satna", "Secunderabad", "Serampore", "Shahjahanpur", "Shimla", "Shimoga", "Shivpuri", "Sikar", 
    "Siliguri", "Singrauli", "Sirsa", "Sitapur", "Solapur", "Sonipat", "South Dumdum", "Sreerampur", "Srinagar", "Surat", 
    "Surendranagar Dudhrej", "Tadepalligudem", "Tadpatri", "Teni", "Tezpur", "Thane", "Thanjavur", "Thiruvananthapuram", "Thoothukudi", "Thrissur", 
    "Tinsukia", "Tiruchirappalli", "Tirunelveli", "Tirupati", "Tiruppur", "Tiruvannamalai", "Todi", "Tonk", "Tumkur", "Udaipur", 
    "Udupi", "Ujjain", "Ulhasnagar", "Uluberia", "Unnao", "Uttarpara Kotrung", "Vadodara", "Valsad", "Vapi", "Varanasi", 
    "Vasai-Virar", "Vellore", "Veraval", "Vidisha", "Vijayawada", "Visakhapatnam", "Vizianagaram", "Warangal", "Wardha", "Yamunanagar", 
    "Yavatmal"
]

st.sidebar.markdown("<h3 style='color:#00ffcc;'>Configuration</h3>", unsafe_allow_html=True)
city_input = st.sidebar.selectbox(
    "City / Region", 
    options=CITIES, 
    index=CITIES.index("Coimbatore") if "Coimbatore" in CITIES else 0
)

# Text input for query keyword
query_typed = st.sidebar.text_input("Business / Service Query (e.g. pet board)", value="Pet Boarding")

# Fetch autocomplete recommendations from Just Dial suggestions API
suggestions = fetch_justdial_suggestions(query_typed, city_input) if query_typed else []

if suggestions:
    query_input = st.sidebar.selectbox(
        "Select Recommended Service",
        options=suggestions,
        format_func=lambda x: x["value"],
        help="Choose the exact category or service recommended by Just Dial."
    )
else:
    query_input = query_typed
    st.sidebar.caption("No recommendations found. Scraper will search using your free text.")

max_results_selection = st.sidebar.selectbox(
    "Listings Limit",
    options=["10 Listings", "25 Listings", "50 Listings", "All Available Listings"]
)
if max_results_selection == "10 Listings":
    max_limit = 10
elif max_results_selection == "25 Listings":
    max_limit = 25
elif max_results_selection == "50 Listings":
    max_limit = 50
else:
    max_limit = 9999

mode_selection = st.sidebar.radio(
    "Scraping Speed Mode",
    options=["Fast Mode (Parallel Tabs)", "Ultra-Fast Mode (Search List Only)"],
    help="Parallel Tabs opens detail pages in parallel. Search List Only only scrapes the search results page (much faster but skips Description, Website, and Socials)."
)

start_button = st.sidebar.button("Start Scraping")

# Initial placeholder before clicking
if not start_button:
    st.info("💡 Enter your parameters in the sidebar and click **Start Scraping** to run the tool.")
    
    csv_path = os.path.join(PROJECT_DIR, "pet_service_providers.csv")
    if os.path.exists(csv_path):
        st.markdown("### Previously Scraped Data")
        try:
            df_existing = pd.read_csv(csv_path)
            st.dataframe(df_existing, use_container_width=True, height=400)
            st.caption(f"Showing {len(df_existing)} records from `pet_service_providers.csv`")
        except Exception:
            pass
    
    st.markdown("""
    ### Dashboard Quick Reference
    * **Parallel Tabs Mode**: Concurrently crawls detail pages using 3 background workers to fetch full descriptions, websites, open/close times, and social profile links.
    * **Ultra-Fast Mode**: Extracts Name, Phone, Address, Categories, and Images directly from search cards.
    * **Akamai Evasion**: Integrates automatic remote CDP debugging via real Chrome to prevent security blockages.
    """)
else:
    if isinstance(query_input, dict):
        query_text = query_input["value"]
        query_for_engine = f"https://www.justdial.com/{city_input}/{query_input['value'].replace(' ', '-')}/nct-{query_input['ncatid']}"
    else:
        query_text = query_input
        query_for_engine = query_input

    st.subheader(f"Results for '{query_text}' in {city_input}")
    
    try:
        scraped_data = run_scrape(query_for_engine, city_input, max_limit, mode_selection)
    except Exception as e:
        st.error(f"❌ Scraper Connection Error:\n\n{str(e)}")
        st.info("💡 Chrome must be running in Remote Debugging mode for the scraper to work securely.")
        if st.button("🚀 Auto-Configure & Restart Chrome (Recommended)"):
            st.warning("Restarting Chrome... The browser will close and reopen in a few seconds. Please wait.")
            restart_chrome_in_debugging_mode()
        scraped_data = []
    
    if scraped_data:
        df_final = pd.DataFrame(scraped_data).drop(columns=["detail_url"], errors="ignore")
        
        csv_file = "pet_service_providers.csv"
        df_final.to_csv(csv_file, index=False, encoding="utf-8")
        
        st.success(f"Successfully scraped {len(df_final)} records!")
        
        st.markdown("### Scraped Results")
        st.dataframe(df_final, use_container_width=True, height=500)
        
        safe_query = query_text.lower().replace(" ", "_").replace("/", "_")
        with open(csv_file, "r", encoding="utf-8") as f:
            csv_content = f.read()
        st.download_button(
            label="📥 Download CSV Results",
            data=csv_content,
            file_name=f"{safe_query}_{city_input.lower()}.csv",
            mime="text/csv"
        )
    else:
        st.warning("⚠️ No records were extracted. Please make sure Chrome is installed and you are connected to the internet.")
