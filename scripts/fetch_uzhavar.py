"""Fetch today's Sulur Uzhavar Sandhai prices from the government Agmarknet feed on
data.gov.in and add them to data/uzhavar.json (keeps the last 45 days per item).
Needs the DATA_GOV_KEY secret (free key from data.gov.in)."""
import json, os, re, sys, datetime as dt
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
ITEMS = json.loads((ROOT / "scripts/items.json").read_text())
OUT = ROOT / "data/uzhavar.json"
RAW = ROOT / "data/uzhavar_raw_latest.json"
KEY = os.environ.get("DATA_GOV_KEY", "").strip()
RES = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
MARKET = re.compile(r"sulur", re.I)

if not KEY:
    print("DATA_GOV_KEY not set; skipping price fetch")
    sys.exit(0)


def fetch(filters):
    rows, off = [], 0
    while True:
        p = {"api-key": KEY, "format": "json", "limit": 1000, "offset": off}
        p.update(filters)
        r = requests.get(RES, params=p, timeout=60)
        r.raise_for_status()
        recs = r.json().get("records") or []
        rows += [{k.lower(): v for k, v in x.items()} for x in recs]
        if len(recs) < 1000 or off > 20000:
            return rows
        off += 1000


rows = []
for f in ({"filters[state.keyword]": "Tamil Nadu", "filters[district]": "Coimbatore"},
          {"filters[state]": "Tamil Nadu", "filters[district]": "Coimbatore"},
          {"filters[state.keyword]": "Tamil Nadu"}, {"filters[state]": "Tamil Nadu"}):
    try:
        rows = [x for x in fetch(f) if MARKET.search(x.get("market", ""))]
    except Exception as e:
        print("query failed", f, e)
        continue
    if rows:
        break

uz = [x for x in rows if re.search(r"uzhav|ulav", x.get("market", ""), re.I)]
rows = uz or rows
RAW.parent.mkdir(exist_ok=True)
RAW.write_text(json.dumps(rows, ensure_ascii=False, indent=1))
print(len(rows), "rows for Sulur")
if not rows:
    sys.exit(0)

data = json.loads(OUT.read_text()) if OUT.exists() else {"prices": {}}
data["market"] = rows[0].get("market", "Sulur")
data["updated"] = dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ")


def num(v):
    try:
        return round(float(v) / 100, 1)  # Rs per quintal -> Rs per kg
    except Exception:
        return None


for x in rows:
    name = f"{x.get('commodity', '')} | {x.get('variety', '')}".lower()
    d = x.get("arrival_date", "")
    try:
        d = dt.datetime.strptime(d, "%d/%m/%Y").date().isoformat()
    except Exception:
        continue
    for k, it in ITEMS.items():
        if not re.search(it["re"], name) or (it["ex"] and re.search(it["ex"], name)):
            continue
        e = {"d": d, "min": num(x.get("min_price")), "max": num(x.get("max_price")),
             "avg": num(x.get("modal_price")), "n": x.get("commodity", "") + (" · " + x["variety"] if x.get("variety") and x["variety"].lower() not in ("other", "local") else "")}
        if e["avg"] is None:
            continue
        lst = [y for y in data["prices"].get(k, []) if y["d"] != d] + [e]
        data["prices"][k] = sorted(lst, key=lambda y: y["d"])[-45:]

OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1))
print("saved", len(data["prices"]), "items")
