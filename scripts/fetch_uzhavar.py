"""Fetch today's Sulur Uzhavar Sandhai prices from the government Agmarknet feed on
data.gov.in and add them to data/uzhavar.json (keeps the last 45 days per item).
Needs the DATA_GOV_KEY secret (free key from data.gov.in)."""
import json, os, re, sys, time, datetime as dt
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
ITEMS = json.loads((ROOT / "scripts/items.json").read_text())
OUT = ROOT / "data/uzhavar.json"
RAW = ROOT / "data/uzhavar_raw_latest.json"
KEY = os.environ.get("DATA_GOV_KEY", "").strip()
# data.gov.in's public sample key from its API docs (10 rows per request): used only if the own key fails
SAMPLE_KEY = "579b464db66ec23bdd000001cdd3946e44ce4aad7209ff7b23ac571b"
RES = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
MARKET = re.compile(r"sulur", re.I)

# Switched off: data.gov.in refuses GitHub's servers (502 / time-outs), so each run only wasted ~15 minutes.
# The app links to Commodity Online's Sulur Uzhavar Sandhai page instead. Delete these two lines to try again.
print("uzhavar price fetch is switched off"); sys.exit(0)

if not KEY:
    print("DATA_GOV_KEY not set; using the public sample key")
    KEY = SAMPLE_KEY


TRIES = 3


def get(params):
    last = None
    for attempt in range(TRIES):
        try:
            r = requests.get(RES, params=params, timeout=150)
            r.raise_for_status()
            return r.json().get("records") or []
        except Exception as e:
            last = e
            print("  retry", attempt + 1, "after:", str(e)[:120], flush=True)
            time.sleep(10 * (attempt + 1))
    raise last


def fetch(filters, key, page=100):
    rows, off = [], 0
    while True:
        p = {"api-key": key, "format": "json", "limit": page, "offset": off}
        p.update(filters)
        recs = get(p)
        rows += [{k.lower(): v for k, v in x.items()} for x in recs]
        print("  got", len(recs), "rows at offset", off, flush=True)
        if len(recs) < page or off > 20000:
            return rows
        off += page


rows = []
PLANS = [(KEY, 100, "own key")] + ([(SAMPLE_KEY, 10, "sample key")] if KEY != SAMPLE_KEY else [])
DISTRICT = {"filters[state.keyword]": "Tamil Nadu", "filters[district]": "Coimbatore"}
done = False
for key, page, label in PLANS:
    try:
        got = fetch(DISTRICT, key, page)
        print("district query worked with the", label, "-", len(got), "rows", flush=True)
        rows = [x for x in got if MARKET.search(x.get("market", ""))]
        done = True
        break
    except Exception as e:
        print("district query failed with the", label, ":", str(e)[:150], flush=True)
done = True  # the slower wider searches only repeat the same failure
for f in () if done else ({"filters[state.keyword]": "Tamil Nadu", "filters[district]": "Coimbatore", "filters[market]": "Sulur(Uzhavar Sandhai )"},
          {"filters[state.keyword]": "Tamil Nadu", "filters[district]": "Coimbatore"},
          {"filters[state]": "Tamil Nadu", "filters[district]": "Coimbatore"},
          {"filters[state.keyword]": "Tamil Nadu"}):
    try:
        got = fetch(f, KEY)
    except Exception as e:
        print("query failed", f, e)
        continue
    rows = [x for x in got if MARKET.search(x.get("market", ""))]
    if rows or (got and "filters[district]" in f):
        break  # the district answered: if Sulur isn't in it, it didn't report today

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
