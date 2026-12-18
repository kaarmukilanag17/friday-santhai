"""Find a freely licensed photo for each item on Wikimedia Commons, cut it out and
place it on a clean white square. Writes img/<key>.webp, img/credits.json and
img/review.jpg (a contact sheet for checking).

Only public domain, CC0, CC BY and CC BY-SA photos are used.
To force a specific photo, put {"key": "File:Exact name.jpg"} in scripts/photo_overrides.json.
To skip an item (keep the drawing), put {"key": null}.
"""
import io, json, re, sys, time, html, subprocess
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ITEMS = json.loads((ROOT / "scripts/items.json").read_text())
OVR = json.loads((ROOT / "scripts/photo_overrides.json").read_text() or "{}")
REDO_P = ROOT / "scripts/redo.json"
REDO = set(json.loads(REDO_P.read_text())) if REDO_P.exists() else set()
# plain search word per item, used inside the white-background collections
TERM = {"tomato": "tomato", "onion": "onion", "shallot": "shallot", "brinjal": "eggplant", "okra": "okra",
        "beans": "green beans", "avarai": "lablab", "cluster": "guar", "drumstick": "moringa", "bitter": "bitter melon",
        "ridge": "luffa", "snake": "snake gourd", "bottle": "bottle gourd", "chowchow": "chayote", "ash": "winter melon",
        "pumpkin": "pumpkin", "cabbage": "cabbage", "cauli": "cauliflower", "cucumber": "cucumber", "capsicum": "green pepper",
        "chilli": "chili", "rawbanana": "plantain", "lemon": "lime", "garlic": "garlic", "corn": "corn", "peas": "pea pod",
        "mushroom": "mushroom", "coriander": "coriander", "curry": "curry leaves", "mint": "mint", "arai": "amaranth",
        "siru": "amaranth", "mulai": "amaranth", "palak": "spinach", "murungaikeerai": "moringa", "agathi": "sesbania",
        "ponnanganni": "alternanthera", "potato": "potato", "carrot": "carrot", "beetroot": "beetroot", "radish": "daikon",
        "ginger": "ginger", "yam": "amorphophallus", "sweetpotato": "sweet potato", "tapioca": "cassava", "banana": "banana",
        "redbanana": "red banana", "mango": "mango", "apple": "apple", "orange": "orange", "sathukudi": "sweet lime",
        "guava": "guava", "grapes": "grapes", "pomegranate": "pomegranate", "amla": "phyllanthus emblica"}
WHITE_SETS = ["Food on white background", "Plants on white background", "Fruits on white background"]
OUT = ROOT / "img"
OUT.mkdir(exist_ok=True)
API = "https://commons.wikimedia.org/w/api.php"
S = requests.Session()
S.headers["User-Agent"] = "FridaySanthaiApp/1.0 (personal grocery app; github.com) python-requests"
ONLY = set(sys.argv[1:])  # optional: only these keys
sys.stdout.reconfigure(line_buffering=True)
START = time.time()

OK_LIC = re.compile(r"^(cc0|public domain|pd|cc[- ]by([- ]sa)?[- ]?\d)", re.I)
BAD_LIC = re.compile(r"\bnc\b|\bnd\b|-nc|-nd", re.I)


def api(**p):
    p.update(format="json", formatversion=2)
    for i in range(4):
        r = S.get(API, params=p, timeout=60)
        if r.status_code == 200:
            return r.json()
        time.sleep(3 * (i + 1))
    r.raise_for_status()


def strip(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s or "")).strip()


def info_props():
    return dict(prop="imageinfo", iiprop="url|extmetadata|mime|size", iiurlwidth=640,
                iiextmetadatafilter="LicenseShortName|Artist|Credit|ImageDescription")


def candidates(q):
    if q.startswith("Category:"):
        d = api(action="query", generator="categorymembers", gcmtitle=q, gcmtype="file", gcmlimit=30, **info_props())
    else:
        d = api(action="query", generator="search", gsrsearch=q + " filetype:bitmap", gsrnamespace=6, gsrlimit=10, **info_props())
    return (d.get("query") or {}).get("pages") or []


def by_title(t):
    d = api(action="query", titles=t, **info_props())
    return (d.get("query") or {}).get("pages") or []


def lic_ok(p):
    ii = (p.get("imageinfo") or [{}])[0]
    if ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
        return None
    m = ii.get("extmetadata") or {}
    lic = strip((m.get("LicenseShortName") or {}).get("value"))
    if not lic or BAD_LIC.search(lic) or not OK_LIC.search(lic):
        return None
    if ii.get("width", 0) < 400:
        return None
    return dict(title=p["title"], lic=lic, artist=strip((m.get("Artist") or {}).get("value"))[:120] or "Unknown",
                url=ii.get("thumburl") or ii.get("url"), page=ii.get("descriptionurl"))


def get_img(url):
    for i in range(3):
        r = S.get(url, timeout=90)
        if r.status_code == 200:
            return Image.open(io.BytesIO(r.content)).convert("RGB")
        time.sleep(3 * (i + 1))
    return None


def score(im, title, words):
    w, h = im.size
    sm = im.resize((120, int(120 * h / w) or 1)).convert("L")
    sw, sh = sm.size
    px = sm.load()
    border = [px[x, y] for x in range(sw) for y in (0, 1, sh - 2, sh - 1)] + \
             [px[x, y] for y in range(sh) for x in (0, 1, sw - 2, sw - 1)]
    white = sum(v > 228 for v in border) / len(border)
    allpx = list(sm.tobytes())
    cover = sum(v < 228 for v in allpx) / len(allpx)
    cov_ok = 1.0 if 0.12 < cover < 0.75 else 0.4
    t = title.lower()
    tw = sum(1 for x in words if x in t) / max(1, len(words))
    bad = 0.6 if re.search(r"plant|tree|flower|field|market|dish|recipe|leaf spot|disease|seed", t) else 0
    if re.search(r"\bpie\b|dried|\bdry\b|pack|cake|cooked|soup|juice|powder|chips|pickle|fried|candied|jam|bread|salad|\bnut", t):
        bad += 3
    if tw == 0:
        bad += 1
    return white * 2.2 + cov_ok + tw - bad, white


_rembg = None


def cutout(im):
    global _rembg
    if _rembg is None:
        from rembg import new_session, remove
        _rembg = (new_session("isnet-general-use"), remove)
    sess, remove = _rembg
    im = im.copy()
    im.thumbnail((1024, 1024))
    return remove(im, session=sess)


def compose(rgba, size=384):
    bb = rgba.getchannel("A").point(lambda a: 255 if a > 20 else 0).getbbox()
    if bb:
        rgba = rgba.crop(bb)
    fit = int(size * 0.80)
    rgba.thumbnail((fit, fit), Image.LANCZOS)
    canvas = Image.new("RGB", (size, size), "white")
    w, h = rgba.size
    x, y = (size - w) // 2, (size - h) // 2 - int(size * 0.02)
    sh = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(sh)
    d.ellipse([x + w * 0.12, y + h - h * 0.05, x + w * 0.88, y + h + size * 0.05], fill=70)
    sh = sh.filter(ImageFilter.GaussianBlur(size * 0.03))
    canvas.paste(Image.new("RGB", (size, size), (150, 150, 150)), (0, 0), sh)
    canvas.paste(rgba, (x, y), rgba)
    return canvas


def save_progress(msg="Vegetable photos (progress)"):
    """Commit what is done so far, so a time-out never loses work (only on GitHub)."""
    if not Path("/home/runner").exists():
        return
    subprocess.run("git config user.name photo-bot && git config user.email photo-bot@users.noreply.github.com"
                   f" && git add img && (git diff --cached --quiet || (git commit -q -m '{msg}' && git pull -q --rebase && git push -q))",
                   shell=True, cwd=ROOT)


def main():
    credits_path = OUT / "credits.json"
    credits = {c["k"]: c for c in json.loads(credits_path.read_text())} if credits_path.exists() else {}
    for k, it in ITEMS.items():
        if ONLY and k not in ONLY:
            continue
        if k in OVR and OVR[k] is None:
            credits.pop(k, None)
            (OUT / f"{k}.webp").unlink(missing_ok=True)
            print(k, "skipped by override")
            continue
        if not ONLY and k not in OVR and k not in REDO and k in credits and (OUT / f"{k}.webp").exists():
            continue  # already done
        words = [w for w in re.findall(r"[a-z]+", " ".join(it["q"]).lower()) if len(w) > 3]
        pool = {}
        try:
            if k in OVR:
                titles = OVR[k] if isinstance(OVR[k], list) else [OVR[k]]
                for ti in titles:
                    q = ti if ti.startswith(("File:", "Category:")) else "File:" + ti
                    found = candidates(q) if q.startswith("Category:") else by_title(q)
                    for p in found:
                        c = lic_ok(p)
                        if c:
                            pool.setdefault(c["title"], c)
                    if pool and not q.startswith("Category:"):
                        break
            else:
                t = TERM.get(k, k)
                qs = [f'deepcat:"{cat}" {t}' for cat in WHITE_SETS] + it["q"]
                for qi, q in enumerate(qs):
                    try:
                        found = candidates(q)
                    except Exception as e:
                        print(k, "query failed", q, e)
                        continue
                    for p in found:
                        c = lic_ok(p)
                        if c:
                            c["white_set"] = qi < len(WHITE_SETS)
                            pool.setdefault(c["title"], c)
                    time.sleep(0.5)
        except Exception as e:
            print(k, "search failed", e)
            continue
        best = None
        for c in list(pool.values())[:12]:
            im = get_img(c["url"])
            if im is None:
                continue
            s, white = score(im, c["title"], words + TERM.get(k, k).split())
            if c.get("white_set"):
                s += 1.5
            if k in OVR:
                s += 100
            if not best or s > best[0]:
                best = (s, white, c, im)
        if not best:
            print(k, "NO PHOTO FOUND")
            if k in OVR:  # a forced choice failed: fall back to the drawing rather than keep a wrong photo
                credits.pop(k, None)
                (OUT / f"{k}.webp").unlink(missing_ok=True)
                credits_path.write_text(json.dumps(sorted(credits.values(), key=lambda x: x["k"]), ensure_ascii=False, indent=1))
            continue
        s, white, c, im = best
        try:
            out = compose(cutout(im))
        except Exception as e:
            print(k, "cutout failed", e)
            continue
        out.save(OUT / f"{k}.webp", "WEBP", quality=82, method=6)
        credits[k] = dict(k=k, title=c["title"].replace("File:", ""), artist=c["artist"], license=c["lic"],
                          page=c["page"], score=round(s, 2), check=white < 0.35 and k not in OVR)
        print(k, "->", c["title"], c["lic"], round(s, 2))
        credits_path.write_text(json.dumps(sorted(credits.values(), key=lambda x: x["k"]), ensure_ascii=False, indent=1))
        done_now = getattr(main, "n", 0) + 1
        main.n = done_now
        if done_now % 6 == 0:
            save_progress()
        if time.time() - START > 45 * 60:
            print("stopping early to stay inside the time limit; run again to continue")
            break

    credits_path.write_text(json.dumps(sorted(credits.values(), key=lambda x: x["k"]), ensure_ascii=False, indent=1))
    # contact sheet for review
    keys = [k for k in ITEMS if (OUT / f"{k}.webp").exists()]
    cols, cell = 8, 160
    rows = (len(keys) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 22)), (235, 235, 235))
    d = ImageDraw.Draw(sheet)
    for i, k in enumerate(keys):
        t = Image.open(OUT / f"{k}.webp").resize((cell - 6, cell - 6))
        x, y = (i % cols) * cell, (i // cols) * (cell + 22)
        sheet.paste(t, (x + 3, y + 3))
        d.text((x + 6, y + cell), k + (" (check)" if credits.get(k, {}).get("check") else ""), fill=(20, 20, 20))
    sheet.save(OUT / "review.jpg", quality=80)
    print("done:", len(keys), "photos")
    save_progress("Vegetable photos")


if __name__ == "__main__":
    main()
