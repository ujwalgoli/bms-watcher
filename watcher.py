import os, requests
from playwright.sync_api import sync_playwright

THEATRES = ["Prasads", "AMB Cinemas", "ART CINEMAS", "ALLU Cinemas"]
url = os.environ["MOVIE_URL"]
topic = os.environ["NTFY_TOPIC"]

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36")
    resp = page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(8000)
    title = page.title()
    text = page.inner_text("body")
    status = resp.status if resp else "none"
    b.close()

found = [t for t in THEATRES if t.lower() in text.lower()]
msg = f"status={status} title={title[:40]} chars={len(text)} found={found}"
print(msg)
requests.post(f"https://ntfy.sh/{topic}", data=msg.encode("utf-8"))
