import os, requests

THEATRES = ["Prasads", "AMB Cinemas", "ART CINEMAS", "ALLU Cinemas"]
url = os.environ["MOVIE_URL"]
topic = os.environ["NTFY_TOPIC"]
key = os.environ["SCRAPERAPI_KEY"]

r = requests.get("https://api.scraperapi.com/",
                 params={"api_key": key, "url": url,
                         "render": "true", "country_code": "in"},
                 timeout=120)
text = r.text
found = [t for t in THEATRES if t.lower() in text.lower()]
msg = f"status={r.status_code} chars={len(text)} found={found}"
print(msg)
requests.post(f"https://ntfy.sh/{topic}", data=msg.encode("utf-8"))
