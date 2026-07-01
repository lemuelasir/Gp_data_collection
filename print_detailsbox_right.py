import sys
from bs4 import BeautifulSoup

sys.stdout.reconfigure(encoding='utf-8')

with open("user_details.html", "r", encoding="utf-8") as f:
    html = f.read()

soup = BeautifulSoup(html, "html.parser")

box = soup.find(class_=re.compile(r"detailsbox_right")) if "re" in globals() else None
# Let's import re first
import re
box = soup.find(class_=re.compile(r"detailsbox_right"))
if box:
    print("Found detailsbox_right box:")
    print("--- HTML ---")
    print(str(box)[:2000])
    print("\n--- All Links inside detailsbox_right ---")
    for a in box.find_all("a", href=True):
        print(f"  Text: '{a.text.strip()}' | Href: '{a['href']}' | Class: {a.get('class')}")
else:
    print("detailsbox_right not found.")
