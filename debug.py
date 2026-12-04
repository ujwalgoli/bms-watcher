import os, re, requests

URL = os.environ["MOVIE_URL"].strip()
TOPIC = os.environ["NTFY_TOPIC"]
KEY = os.environ["SCRAPERAPI_KEY"]
m = re.search(r"https://in\.bookmyshow\.com/movies/[^/?]+/[^/?]+/buytickets/ET\d+", URL)
base = m.group(0) if m else URL.split("?")[0]
u = base + "/20261217"
KEYS = ["Infinity Vision", "PCX", "showtime", "ShowTime", "showTime", "sessionId",
        "venueCode", "VenueCode", "__INITIAL_STATE__", "__NEXT_DATA__", "10:55", "1055"]

def push(title, body):
    requests.post(f"https://ntfy.sh/{TOPIC}", data=body[:3500].encode("utf-8"),
                  headers={"Title": title})

for render in (False, True):
    p = {"api_key": KEY, "url": u, "country_code": "in"}
    if render:
        p["render"] = "true"
    try:
        r = requests.get("https://api.scraperapi.com/", params=p, timeout=120)
    except Exception as e:
        push(f"debug2 render={render}", f"error {e}")
        continue
    html = r.text
    counts = {k: html.count(k) for k in KEYS if html.count(k)}
    snip = "none of the keys found"
    for k in ["Infinity Vision", "PCX", "sessionId", "venueCode", "VenueCode", "showTime", "ShowTime", "showtime"]:
        i = html.find(k)
        if i >= 0:
            snip = f"[{k}] " + html[max(0, i - 300):i + 400]
            break
    push(f"debug2 render={render}",
         f"url={u}\nstatus={r.status_code} chars={len(html)}\ncounts={counts}\n--SNIP--\n{snip}")
