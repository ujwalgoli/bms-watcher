import os, re, requests

URL = os.environ["MOVIE_URL"].strip()
TOPIC = os.environ["NTFY_TOPIC"]
KEY = os.environ["SCRAPERAPI_KEY"]
base = re.sub(r"/\d{8}/?$", "", URL.rstrip("/"))
u = base + "/20261217"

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
        push(f"debug render={render}", f"error {e}")
        continue
    html = r.text
    times = len(re.findall(r"\d{1,2}:\d{2}\s?[AP]M", html, re.I))
    i = html.find("10:55")
    j = html.find("Prasads")
    s1 = html[max(0, i - 250):i + 250] if i >= 0 else "10:55 not found"
    s2 = html[max(0, j - 150):j + 250] if j >= 0 else "Prasads not found"
    push(f"debug render={render}",
         f"url={u}\nstatus={r.status_code} chars={len(html)} times={times} prasads={html.count('Prasads')}\n--TIME--\n{s1}\n--VENUE--\n{s2}")
