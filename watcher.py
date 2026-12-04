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

def venuish(n):
    if any("venue" in k.lower() for k in n):
        return True
    return any(isinstance(v, dict) and any("venue" in k.lower() for k in v)
               for v in n.values())

def label(node, depth=2):
    if not isinstance(node, dict) or depth < 0:
        return None
    for v in node.values():
        if isinstance(v, str):
            low = v.lower()
            for k, n in THEATRES.items():
                if k in low:
                    return n
    for v in node.values():
        if isinstance(v, dict):
            r = label(v, depth - 1)
            if r:
                return r
    return None

def brief(n):
    return {k: (v[:50] if isinstance(v, str) else type(v).__name__)
            for k, v in list(n.items())[:10]}

def walk(node, venue, out, dbg, anc):
    if isinstance(node, dict):
        v = venue
        if venuish(node):
            lab = label(node)
            if lab:
                v = lab
        st = node.get("showTime")
        if isinstance(st, str) and "sessionId" in node:
            if not dbg:
                dbg.append(json.dumps([brief(a) for a in anc[-4:]])[:1800])
            if v:
                key = f"{v}|{st.upper()}|{node['sessionId']}"
                out[key] = [str(node.get("availStatus", "?")),
                            str(node.get("attributes", ""))[:30]]
        for x in node.values():
            walk(x, v, out, dbg, anc + [node])
    elif isinstance(node, list):
        for x in node:
            walk(x, venue, out, dbg, anc)

old = {}
if os.path.exists(STATE):
    try:
        raw = json.load(open(STATE))
        if raw.get("_v") == 2:
            old = {k: v for k, v in raw.items() if isinstance(v, dict)}
    except Exception:
        old = {}

new, alerts, summary, fresh = {"_v": 2}, [], [], False
total, dbg_all = 0, []

for d in DATES:
    k = d.isoformat()
    st = state_from(fetch(d))
    if st is None:
        if k in old:
            new[k] = old[k]
        summary.append(f"{d:%a %d %b}: could not read page")
        continue
    shows, dbg = {}, []
    walk(st, None, shows, dbg, [])
    dbg_all += dbg
    if not shows and old.get(k):
        new[k] = old[k]
        summary.append(f"{d:%a %d %b}: nothing parsed, kept previous")
        continue
    total += len(shows)
    counts = Counter(s.split("|")[0] for s in shows)
    summary.append(f"{d:%a %d %b}: " + (", ".join(f"{a} {b}" for a, b in counts.items()) or "no shows yet"))
    if k in old:
        for s, val in sorted(shows.items()):
            v, t, _ = s.split("|", 2)
            if s not in old[k]:
                alerts.append(f"NEW: {v} - {d:%a %d %b} - {t} {val[1]}")
            elif old[k][s][0] != val[0]:
                alerts.append(f"CHANGED: {v} - {d:%a %d %b} - {t} (status {old[k][s][0]} -> {val[0]})")
    else:
        fresh = True
    new[k] = shows

json.dump(new, open(STATE, "w"), indent=1)
print("\n".join(summary))
if fresh:
    notify("Watching Dec 16-18", "\n".join(summary))
    if total == 0 and dbg_all:
        notify("parse debug 2", dbg_all[0])
elif alerts:
    notify(f"{len(alerts)} show update(s)", "\n".join(alerts))
