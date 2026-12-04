import os, re, json, datetime, requests
from collections import Counter

THEATRES = {"prasads": "Prasads", "amb cinemas": "AMB Gachibowli",
            "art cinemas": "ART Vanasthalipuram", "allu cinemas": "ALLU Kokapet"}
DATES = [datetime.date(2026, 12, d) for d in (16, 17, 18)]
RAW = os.environ["MOVIE_URL"].strip()
TOPIC = os.environ["NTFY_TOPIC"]
KEY = os.environ["SCRAPERAPI_KEY"]
STATE = "state.json"

m = re.search(r"https://in\.bookmyshow\.com/movies/[^/?]+/[^/?]+/buytickets/ET\d+", RAW)
BASE = m.group(0) if m else RAW.split("?")[0]

def notify(title, body):
    requests.post(f"https://ntfy.sh/{TOPIC}", data=body[:3500].encode("utf-8"),
                  headers={"Title": title, "Click": BASE, "Priority": "high"})

def fetch(d):
    p = {"api_key": KEY, "url": f"{BASE}/{d:%Y%m%d}", "country_code": "in"}
    try:
        r = requests.get("https://api.scraperapi.com/", params=p, timeout=120)
        return r.text if r.status_code == 200 else ""
    except Exception:
        return ""

def state_from(html):
    i = html.find("__INITIAL_STATE__")
    if i < 0:
        return None
    j = html.find("{", i)
    try:
        return json.JSONDecoder().raw_decode(html[j:])[0]
    except Exception:
        return None

def label(node, depth=2):
    if depth < 0:
        return None
    if isinstance(node, dict):
        for v in node.values():
            if isinstance(v, str):
                low = v.lower()
                for k, n in THEATRES.items():
                    if k in low:
                        return n
        for v in node.values():
            if isinstance(v, (dict, list)):
                r = label(v, depth - 1)
                if r:
                    return r
    elif isinstance(node, list):
        for v in node[:20]:
            r = label(v, depth - 1)
            if r:
                return r
    return None

def walk(node, venue, out, sample):
    if isinstance(node, dict):
        v = venue
        if "venueCode" in node or "venueName" in node:
            lab = label(node)
            if lab:
                v = lab
            elif "venueName" in node:
                v = "other"
        st = node.get("showTime")
        if st and not isinstance(st, (dict, list)):
            if not sample:
                sample.append(json.dumps(node)[:1200])
            if v not in (None, "other"):
                sid = str(node.get("sessionId", ""))
                status = str(node.get("availStatus", node.get("availability", "?")))
                out[f"{v}|{str(st).upper()}|{sid}"] = status
        for x in node.values():
            walk(x, v, out, sample)
    elif isinstance(node, list):
        for x in node:
            walk(x, venue, out, sample)

old = {}
if os.path.exists(STATE):
    try:
        old = json.load(open(STATE))
    except Exception:
        old = {}
old = {k: v for k, v in old.items() if isinstance(v, dict)}

new, alerts, summary, fresh = {}, [], [], False
total, last_sample, last_keys = 0, [], None

for d in DATES:
    k = d.isoformat()
    st = state_from(fetch(d))
    if st is None:
        if k in old:
            new[k] = old[k]
        summary.append(f"{d:%a %d %b}: could not read page")
        continue
    shows, sample = {}, []
    walk(st, None, shows, sample)
    last_sample = last_sample or sample
    last_keys = list(st.keys())[:15] if isinstance(st, dict) else type(st).__name__
    total += len(shows)
    counts = Counter(s.split("|", 2)[0] for s in shows)
    summary.append(f"{d:%a %d %b}: " + (", ".join(f"{a} {b}" for a, b in counts.items()) or "no shows yet"))
    if k in old:
        for s, status in sorted(shows.items()):
            v, t, _ = s.split("|", 2)
            if s not in old[k]:
                alerts.append(f"NEW: {v} - {d:%a %d %b} - {t}")
            elif old[k][s] != status:
                alerts.append(f"CHANGED: {v} - {d:%a %d %b} - {t} (status {old[k][s]} -> {status})")
    else:
        fresh = True
    new[k] = shows

json.dump(new, open(STATE, "w"), indent=1)
print("\n".join(summary))
if fresh:
    notify("Watching Dec 16-18", "\n".join(summary))
    if total == 0:
        notify("parse debug", f"keys={last_keys}\nsample={last_sample}")
elif alerts:
    notify(f"{len(alerts)} show update(s)", "\n".join(alerts))
