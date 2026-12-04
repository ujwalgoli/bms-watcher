import os, re, json, datetime, requests
from collections import Counter
from bs4 import BeautifulSoup

THEATRES = {"prasads": "Prasads", "amb cinemas": "AMB Gachibowli",
            "art cinemas": "ART Vanasthalipuram", "allu cinemas": "ALLU Kokapet"}
DATES = [datetime.date(2026, 12, d) for d in (16, 17, 18)]
URL = os.environ["MOVIE_URL"].strip()
TOPIC = os.environ["NTFY_TOPIC"]
KEY = os.environ["SCRAPERAPI_KEY"]
STATE = "state.json"
TIME = re.compile(r"^\d{1,2}:\d{2}\s?(AM|PM)$", re.I)
VENUE = re.compile(r"^[^\d:]{3,60}:\s*[A-Za-z][A-Za-z .&'-]{2,40}$")

def notify(title, body):
    requests.post(f"https://ntfy.sh/{TOPIC}", data=body.encode("utf-8"),
                  headers={"Title": title, "Click": URL, "Priority": "high"})

def url_for(d):
    base = re.sub(r"/\d{8}/?$", "", URL.rstrip("/"))
    return f"{base}/{d:%Y%m%d}"

def fetch(u, render):
    p = {"api_key": KEY, "url": u, "country_code": "in"}
    if render:
        p["render"] = "true"
    try:
        r = requests.get("https://api.scraperapi.com/", params=p, timeout=120)
        return r.text if r.status_code == 200 else ""
    except Exception:
        return ""

def parse(html):
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style"]):
        t.decompose()
    lines = [l.strip() for l in soup.get_text("\n").split("\n") if l.strip()]
    shows, venue, seen = set(), None, False
    for l in lines:
        if TIME.match(l):
            if venue:
                shows.add(venue + "|" + re.sub(r"\s+", " ", l.upper()))
        elif VENUE.match(l):
            low = l.lower()
            venue = next((n for k, n in THEATRES.items() if k in low), None)
            seen = seen or venue is not None
    return shows, seen

def get_day(d):
    u = url_for(d)
    for render in (False, True):
        shows, seen = parse(fetch(u, render))
        if seen:
            return shows
    return None

old = json.load(open(STATE)) if os.path.exists(STATE) else {}
new, alerts, summary, fresh = {}, [], [], False

for d in DATES:
    k = d.isoformat()
    shows = get_day(d)
    if shows is None:
        shows = set(old.get(k, []))
    counts = Counter(s.split("|")[0] for s in shows)
    summary.append(f"{d:%a %d %b}: " + (", ".join(f"{a} {b}" for a, b in counts.items()) or "no shows yet"))
    if k in old:
        for s in sorted(shows - set(old[k])):
            v, t = s.split("|")
            alerts.append(f"{v} - {d:%a %d %b} - {t}")
    else:
        fresh = True
    new[k] = sorted(shows)

json.dump(new, open(STATE, "w"), indent=1)
print("\n".join(summary))
if fresh:
    notify("Watching Dec 16-18", "\n".join(summary))
elif alerts:
    notify(f"{len(alerts)} new show(s)", "\n".join(alerts))
