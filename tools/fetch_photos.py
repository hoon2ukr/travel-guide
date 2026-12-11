#!/usr/bin/env python3
"""Wikimedia Commons photo curation for travel-guide (M1).

Usage (run from anywhere):
  python3 -I tools/fetch_photos.py --collect [--ids a,b]               # search + metadata + filter + rank
  python3 -I tools/fetch_photos.py --download [--ids a,b] [--top 6]    # 640px candidate thumbs
  python3 -I tools/fetch_photos.py --sheets-cand [--ids a,b] [--per 6] # candidate review sheets
  python3 -I tools/fetch_photos.py --select                            # picks.json -> selection.json
  python3 -I tools/fetch_photos.py --sheets-final                      # sheet_NN.png (+alts, nophoto.txt)
  python3 -I tools/fetch_photos.py --build-webp --ids a,b [--out DIR]  # 1600px download + 480/960 WebP

Everything is written under C:/GitHub/travel-guide/_dev/photos/ (git-excluded).
API responses are cached in cache/, so reruns are cheap.
Per-destination search hints live in _dev/photos/hints.txt (one line per id:
id|must-tokens (comma)|queries (semicolon)); a copy is embedded below as a fallback.
"""
import sys, os, re, json, time, hashlib, argparse, html, io, urllib.request, urllib.parse, urllib.error, site

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # python -I disables the user site dir; add it back
    sys.path.append(site.getusersitepackages())
    from PIL import Image, ImageDraw, ImageFont

ROOT = "C:/GitHub/travel-guide"
OUT = ROOT + "/_dev/photos"
CACHE = OUT + "/cache"
CAND = OUT + "/cand"
SHEETS = OUT + "/sheets"
UA = "travel-guide-photo-curation/1.0 (https://hoon2ukr.github.io/travel-guide/; hoon2u@naver.com)"
API = "https://commons.wikimedia.org/w/api.php"
SLEEP = 0.4

HINTS_EMBEDDED = ""  # filled by --embed-hints

def load_hints():
    txt = open(OUT + "/hints.txt", encoding="utf-8").read() if os.path.exists(OUT + "/hints.txt") else HINTS_EMBEDDED
    h = {}
    for l in txt.strip().splitlines():
        if not l.strip() or l.startswith("#"): continue
        i, m, q = l.split("|")
        h[i.strip()] = {"must": [x.strip().lower() for x in m.split(",") if x.strip()],
                        "q": [x.strip() for x in q.split(";") if x.strip()]}
    return h

HINTS = load_hints()
# extra queries for re-search: id -> [queries]; loaded from _dev/photos/extra_queries.json
EXTRA = {}
if os.path.exists(OUT + "/extra_queries.json"):
    EXTRA = json.load(open(OUT + "/extra_queries.json", encoding="utf-8"))

BAD_TITLE = re.compile(r"\b(map|maps|flag|logo|diagram|locator|coat of arms|stamp|poster|screenshot|interior|"
                       r"plan|chart|infographic|banner|icon|emblem|seal|bust|portrait|"
                       r"cropped|crop|fragment|inscription|museum|exhibit|menu|ticket|miniature|night)\b", re.I)
BAD_CATS = re.compile(r"copyright|watermark|non-free|fair use|copyvio|speedy deletion|disputed|"
                      r"maps of|logos of|unidentified|butterfl|lepidoptera|insect|spider|birds of|fungi|mammals|"
                      r"reptiles|fishes|people of|food|cuisine|interiors|vehicles|aircraft|trams|buses", re.I)
ALLOWED_LIC = re.compile(r"^(CC0|CC[- ]?BY(-SA)?[ -]\d|Public domain|PD[- ]|PDM|No known copyright)", re.I)
BAD_LIC = re.compile(r"\bNC\b|-NC|\bND\b|-ND|^GFDL|fair use|non-free|all rights reserved|unknown|restricted", re.I)

# ---------------------------------------------------------------- http / cache
_last = [0.0]
def _throttle():
    d = time.time() - _last[0]
    if d < SLEEP:
        time.sleep(SLEEP - d)
    _last[0] = time.time()

def http_get(url, binary=False, tries=7):
    for k in range(tries):
        _throttle()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "identity"})
            with urllib.request.urlopen(req, timeout=90) as r:
                data = r.read()
                return data if binary else data.decode("utf-8")
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                ra = e.headers.get("Retry-After")
                wait = int(ra) if ra and ra.isdigit() else 3 * (2 ** k)
                print(f"   HTTP {e.code}, backoff {wait}s", flush=True)
                time.sleep(min(wait, 120))
                continue
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError):
            time.sleep(3 * (2 ** k))
    raise RuntimeError("giving up: " + url[:150])

def api(**p):
    p.update(format="json", formatversion="2")
    key = hashlib.md5(json.dumps(p, sort_keys=True).encode()).hexdigest()
    fp = f"{CACHE}/{key}.json"
    if os.path.exists(fp):
        return json.load(open(fp, encoding="utf-8"))
    for k in range(6):
        if "titles" in p:   # long title lists: POST (GET gives 414)
            _throttle()
            req = urllib.request.Request(API, data=urllib.parse.urlencode(p).encode(), headers={"User-Agent": UA})
            try:
                with urllib.request.urlopen(req, timeout=90) as r:
                    j = json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 502, 503, 504):
                    time.sleep(3 * (2 ** k)); continue
                raise
        else:
            j = json.loads(http_get(API + "?" + urllib.parse.urlencode(p)))
        err = j.get("error", {}).get("code", "")
        if err in ("cirrussearch-too-busy-error", "ratelimited", "maxlag", "internal_api_error_DBQueryError"):
            print(f"   api busy ({err}), retry {k+1}", flush=True)
            time.sleep(5 * (2 ** k)); continue
        break
    if "error" in j:
        raise RuntimeError(str(j["error"]))
    os.makedirs(CACHE, exist_ok=True)
    json.dump(j, open(fp, "w", encoding="utf-8"))
    return j

def jload(path, default):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else default

def jsave(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    json.dump(obj, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, path)

def load_cover():
    for l in open(ROOT + "/index.html", encoding="utf-8"):
        if l.lstrip().startswith("var COVER=["):
            s = l.strip()
            return json.loads(s[s.index("["): s.rindex("]") + 1])
    raise RuntimeError("COVER not found")

# ---------------------------------------------------------------- metadata
TAG = re.compile(r"<[^>]+>")
def clean(s, n=300):
    s = html.unescape(TAG.sub(" ", s or ""))
    return re.sub(r"\s+", " ", s).strip()[:n]

def meta_val(m, k):
    v = m.get(k)
    return v.get("value") if isinstance(v, dict) else None

def parse_info(pg):
    ii = (pg.get("imageinfo") or [None])[0]
    if not ii:
        return None
    m = ii.get("extmetadata") or {}
    cats = (meta_val(m, "Categories") or "").split("|")
    return {
        "title": pg["title"], "file": pg["title"][5:],
        "commons_url": ii.get("descriptionurl"),
        "thumb_url": ii.get("thumburl"),
        "width": ii.get("width"), "height": ii.get("height"), "mime": ii.get("mime"),
        "author": clean(meta_val(m, "Artist"), 200),
        "license": clean(meta_val(m, "LicenseShortName") or "", 80),
        "license_url": clean(meta_val(m, "LicenseUrl"), 300),
        "usage_terms": clean(meta_val(m, "UsageTerms"), 120),
        "restrictions": clean(meta_val(m, "Restrictions"), 80),
        "desc": clean(meta_val(m, "ImageDescription"), 300),
        "object_name": clean(meta_val(m, "ObjectName"), 120),
        "categories": cats, "assess": (meta_val(m, "Assessments") or ""),
        "nonfree": clean(meta_val(m, "NonFree"), 20),
        "date": clean(meta_val(m, "DateTimeOriginal") or meta_val(m, "DateTime"), 40),
    }

def license_ok(c):
    lic = c["license"]
    if not lic or not ALLOWED_LIC.search(lic) or BAD_LIC.search(lic):
        return False, "license:" + (lic or "none")
    if c["restrictions"]:
        return False, "restrictions:" + c["restrictions"]
    if c["nonfree"].lower() in ("true", "1"):
        return False, "nonfree"
    if not c["author"] or len(c["author"]) < 2:
        return False, "no-author"
    if not c["commons_url"]:
        return False, "no-url"
    pd = re.match(r"(CC0|Public domain|PD|PDM|No known)", lic, re.I)
    if not c["license_url"] and not pd:
        return False, "no-license-url"
    return True, ""

def auto_filter(c, must, geo):
    if c["mime"] not in ("image/jpeg", "image/png", "image/webp"):
        return "mime"
    w, h = c["width"] or 0, c["height"] or 0
    if w < 2000 or not h:
        return "small"
    r = w / h
    if not (1.3 <= r <= 2.0):
        return "ratio"
    if BAD_TITLE.search(c["file"]) or BAD_TITLE.search(c["object_name"]):
        return "badtitle"
    cats = " | ".join(c["categories"])
    if BAD_CATS.search(cats):
        return "badcat"
    ok, why = license_ok(c)
    if not ok:
        return why
    blob = (c["file"] + " " + c["desc"] + " " + cats + " " + c["object_name"]).lower()
    if not geo and not any(t in blob for t in must):
        return "place-mismatch"
    return None

def score(c, qrank, qidx, geo, must):
    s = 0.0
    a = c["assess"].lower()
    if "featured" in a: s += 4
    if "quality" in a: s += 2.5
    if "valued" in a: s += 2
    if "potd" in a: s += 0.7
    if geo and qrank is None: s -= 1.5   # geo-only hit: needs other merits
    elif geo: s += 0.5
    if qrank is not None:
        s += 2.0 / (1 + qrank * 0.25) + 1.5 / (1 + qidx * 0.6)
    w, h = c["width"], c["height"]
    s += min(w * h / 12e6, 1.0)
    s -= abs(w / h - 1.5) * 1.0
    blob = (c["file"] + " " + c["object_name"]).lower()
    if any(t in blob for t in must): s += 1.0
    return round(s, 3)

# ---------------------------------------------------------------- collect
OKEXT = (".jpg", ".jpeg", ".png", ".webp")
CATS = 'incategory:"Featured pictures on Wikimedia Commons|Quality images|Valued images"'

def search_titles(did, d, extra_q):
    found = {}
    def add(t, qrank=None, qidx=99, geo=False):
        if not t.lower().endswith(OKEXT) or BAD_TITLE.search(t):
            return
        e = found.setdefault(t, {"qrank": None, "qidx": 99, "geo": False})
        if qrank is not None and (e["qrank"] is None or qidx < e["qidx"] or (qidx == e["qidx"] and qrank < e["qrank"])):
            e["qrank"], e["qidx"] = qrank, qidx
        e["geo"] = e["geo"] or geo
    qs = HINTS[did]["q"] + extra_q
    for qi, q in enumerate(qs):
        for variant in (f"{q} filew:>1999 fileh:>1000 {CATS}", f"{q} filew:>1999 fileh:>1000"):
            j = api(action="query", list="search", srsearch=variant, srnamespace=6,
                    srlimit=15 if "incategory" in variant else 25)
            for rk, x in enumerate(j.get("query", {}).get("search", [])):
                add(x["title"], rk, qi)
    lat, lon = d["pin"]["lat"], d["pin"]["lon"]
    j = api(action="query", list="geosearch", gscoord=f"{lat}|{lon}", gsradius=10000, gsnamespace=6, gslimit=150)
    for x in j.get("query", {}).get("geosearch", []):
        add(x["title"], geo=True)
    j = api(action="query", list="search", srsearch=f"nearcoord:10km,{lat},{lon} filew:>1999 fileh:>1000 {CATS}",
            srnamespace=6, srlimit=30)
    for x in j.get("query", {}).get("search", []):
        add(x["title"], geo=True)
    return found

def fetch_infos(titles):
    out = {}
    titles = sorted(titles)
    for i in range(0, len(titles), 40):
        batch = titles[i:i + 40]
        j = api(action="query", titles="|".join(batch), prop="imageinfo", iiprop="url|size|mime|extmetadata",
                iiurlwidth=640,
                iiextmetadatafilter="ImageDescription|Artist|LicenseShortName|LicenseUrl|UsageTerms|Restrictions|"
                                    "Categories|Assessments|DateTimeOriginal|DateTime|ObjectName|NonFree")
        for pg in j.get("query", {}).get("pages", []):
            c = parse_info(pg)
            if c:
                out[pg["title"]] = c
    return out

def cmd_collect(ids):
    cover = {x["id"]: x for x in load_cover()}
    cands = jload(OUT + "/candidates.json", {})
    for n, did in enumerate(ids, 1):
        d = cover[did]
        print(f"[{n}/{len(ids)}] {did} ...", flush=True)
        try:
            found = search_titles(did, d, EXTRA.get(did, []))
            infos = fetch_infos(list(found))
        except Exception as e:
            print("   ERROR", did, e, flush=True)
            continue
        cur = cands.setdefault(did, {"next": 1, "items": []})
        have = {c["title"]: c for c in cur["items"]}
        rej = {}
        for t, f in found.items():
            c = infos.get(t)
            if not c:
                rej["noinfo"] = rej.get("noinfo", 0) + 1; continue
            why = auto_filter(c, HINTS[did]["must"], f["geo"])
            if why:
                k = why.split(":")[0]; rej[k] = rej.get(k, 0) + 1; continue
            sc = score(c, f["qrank"], f["qidx"], f["geo"], HINTS[did]["must"])
            if t in have:
                have[t]["score"] = sc
                continue
            c.update(score=sc, geo=f["geo"], qidx=f["qidx"], n=cur["next"], seen=False)
            cur["next"] += 1
            cur["items"].append(c)
        cur["items"].sort(key=lambda c: -c["score"])
        cur["items"] = cur["items"][:40]
        print(f"   titles={len(found)} kept={len(cur['items'])} rejected={rej}", flush=True)
        jsave(OUT + "/candidates.json", cands)

# ---------------------------------------------------------------- download
def fetch_image(url):
    data = http_get(url, binary=True)
    return Image.open(io.BytesIO(data)).convert("RGB")

def pool_for(cur, top, new_only):
    return [c for c in cur["items"] if not (new_only and c.get("seen"))][:top]

def cmd_download(ids, top, new_only):
    cands = jload(OUT + "/candidates.json", {})
    for did in ids:
        cur = cands.get(did)
        if not cur: continue
        pool = pool_for(cur, top, new_only)
        os.makedirs(f"{CAND}/{did}", exist_ok=True)
        for c in pool:
            fp = f"{CAND}/{did}/{c['n']:02d}.jpg"
            c["thumb_file"] = fp
            if os.path.exists(fp): continue
            try:
                im = fetch_image(c["thumb_url"])
                if im.width > 640:
                    im = im.resize((640, round(im.height * 640 / im.width)), Image.LANCZOS)
                im.save(fp, quality=86)
            except Exception as e:
                print("   dl fail", did, c["n"], e, flush=True)
        jsave(OUT + "/candidates.json", cands)
        print("downloaded", did, len(pool), flush=True)

# ---------------------------------------------------------------- sheets
def font(sz, bold=False):
    for f in ("malgunbd.ttf" if bold else "malgun.ttf", "arial.ttf"):
        try: return ImageFont.truetype("C:/Windows/Fonts/" + f, sz)
        except Exception: pass
    return ImageFont.load_default()

def crop43(im, w, h):
    r = w / h
    if im.width / im.height > r:
        nw = int(im.height * r); x = (im.width - nw) // 2
        im = im.crop((x, 0, x + nw, im.height))
    else:
        nh = int(im.width / r); y = (im.height - nh) // 2
        im = im.crop((0, y, im.width, y + nh))
    return im.resize((w, h), Image.LANCZOS)

def short_assess(a):
    a = a.lower(); t = []
    if "featured" in a: t.append("FP")
    if "quality" in a: t.append("QI")
    if "valued" in a: t.append("VI")
    return "+".join(t)

def cmd_sheets_cand(ids, per, new_only):
    """Review sheets: one row per destination, `per` candidates per row. Marks shown ones as seen."""
    cands = jload(OUT + "/candidates.json", {})
    cover = {x["id"]: x for x in load_cover()}
    os.makedirs(SHEETS + "/cand", exist_ok=True)
    COLS, CW, CH, LAB, HDR = 6, 266, 200, 30, 24
    rows = []
    for did in ids:
        cur = cands.get(did)
        if not cur: continue
        pool = pool_for(cur, per, new_only)
        if pool: rows.append((did, pool))
    for si in range(0, len(rows), 6):
        chunk = rows[si:si + 6]
        H = len(chunk) * (HDR + CH + LAB + 4)
        sheet = Image.new("RGB", (COLS * CW, H), "white")
        dr = ImageDraw.Draw(sheet)
        y = 0
        for did, pool in chunk:
            d = cover[did]
            dr.rectangle([0, y, sheet.width, y + HDR - 2], fill="#e0e0e0")
            dr.text((6, y + 2), f"{did}  {d['ko']} / {d['en']}  ({d['country']})", font=font(15, True), fill="black")
            for i, c in enumerate(pool):
                x = i * CW
                fp = f"{CAND}/{did}/{c['n']:02d}.jpg"
                if os.path.exists(fp):
                    sheet.paste(crop43(Image.open(fp).convert("RGB"), CW - 4, CH), (x + 2, y + HDR))
                dr.text((x + 3, y + HDR + CH), f"#{c['n']} {short_assess(c['assess'])} {c['file'][:27]}", font=font(11), fill="black")
                dr.text((x + 3, y + HDR + CH + 14), f"{c['width']}x{c['height']} {c['license'][:20]}", font=font(10), fill="#555")
                c["seen"] = True
            y += HDR + CH + LAB + 4
        name = f"{SHEETS}/cand/{chunk[0][0]}__{chunk[-1][0]}.png"
        sheet.save(name)
        print("sheet", name, flush=True)
    jsave(OUT + "/candidates.json", cands)

def sel_cand(cands, did, n):
    for c in cands[did]["items"]:
        if c["n"] == n: return c
    raise KeyError((did, n))

def pack(c):
    return {"file": c["file"], "commons_url": c["commons_url"], "author": c["author"], "license": c["license"],
            "license_url": c["license_url"],
            "width": c["width"], "height": c["height"], "source_title": c["title"], "cand_n": c["n"],
            "assessment": short_assess(c["assess"]), "thumb_file": c.get("thumb_file")}

def cmd_select():
    cover = load_cover()
    cands = jload(OUT + "/candidates.json", {})
    picks = jload(OUT + "/picks.json", {})
    sel = {}
    for d in cover:
        did = d["id"]; p = picks.get(did)
        if not p:
            sel[did] = {"status": "pending", "reason": "not reviewed yet"}; continue
        if "no_photo" in p:
            sel[did] = {"status": "no_photo", "reason": p["no_photo"]}; continue
        prim = pack(sel_cand(cands, did, p["primary"]))
        alts = [pack(sel_cand(cands, did, n)) for n in p.get("alternates", [])]
        sel[did] = {"status": "ok", "primary": prim, "alternates": alts, "confidence": p.get("conf", "high"),
                    "unsure": bool(p.get("unsure")), "reason": p.get("note", "")}
    jsave(OUT + "/selection.json", sel)
    from collections import Counter
    print(Counter(v["status"] for v in sel.values()))
    print(Counter(v["primary"]["license"] for v in sel.values() if v["status"] == "ok"))

def cmd_sheets_final():
    sel = jload(OUT + "/selection.json", {})
    cover = {x["id"]: x for x in load_cover()}
    order = [x["id"] for x in load_cover()]
    os.makedirs(SHEETS, exist_ok=True)
    for f in os.listdir(SHEETS):
        if re.match(r"sheet_(\d+|alts_\d+)\.png$", f): os.remove(f"{SHEETS}/{f}")
    oks = [i for i in order if sel.get(i, {}).get("status") == "ok"]
    COLS, CW, CH = 4, 400, 300
    per = 12
    for si in range(0, len(oks), per):
        chunk = oks[si:si + per]
        rows = (len(chunk) + COLS - 1) // COLS
        sheet = Image.new("RGB", (COLS * CW, rows * (CH + 44)), "white")
        dr = ImageDraw.Draw(sheet)
        for k, did in enumerate(chunk):
            r, cc = divmod(k, COLS); x, y = cc * CW, r * (CH + 44)
            p = sel[did]["primary"]
            if p.get("thumb_file") and os.path.exists(p["thumb_file"]):
                sheet.paste(crop43(Image.open(p["thumb_file"]).convert("RGB"), CW - 4, CH), (x + 2, y))
            d = cover[did]
            flag = " (?)" if sel[did].get("unsure") else ""
            dr.text((x + 4, y + CH + 2), f"{order.index(did)+1:02d} {did}  {d['ko']} / {d['en'][:22]}{flag}",
                    font=font(13, True), fill="#b00000" if flag else "black")
            dr.text((x + 4, y + CH + 22), f"{p['license'][:16]} | {p['assessment'] or '-'} | {p['author'][:22]}",
                    font=font(11), fill="#444")
        name = f"{SHEETS}/sheet_{si // per + 1:02d}.png"
        sheet.save(name); print("sheet", name)
    uns = [i for i in oks if sel[i].get("unsure") and sel[i]["alternates"]]
    for si in range(0, len(uns), 4):
        chunk = uns[si:si + 4]
        sheet = Image.new("RGB", (3 * 400, len(chunk) * 340), "white")
        dr = ImageDraw.Draw(sheet)
        for r, did in enumerate(chunk):
            y = r * 340
            for k, p in enumerate([sel[did]["primary"]] + sel[did]["alternates"][:2]):
                x = k * 400
                if p.get("thumb_file") and os.path.exists(p["thumb_file"]):
                    sheet.paste(crop43(Image.open(p["thumb_file"]).convert("RGB"), 396, 300), (x + 2, y))
                tag = "PRIMARY" if k == 0 else f"ALT {k}"
                dr.text((x + 4, y + 302), f"{did} {cover[did]['ko']} - {tag} (#{p['cand_n']})", font=font(13, True), fill="black")
                dr.text((x + 4, y + 321), p["file"][:60], font=font(11), fill="#444")
        name = f"{SHEETS}/sheet_alts_{si // 4 + 1:02d}.png"
        sheet.save(name); print("sheet", name)
    with open(SHEETS + "/sheet_nophoto.txt", "w", encoding="utf-8") as f:
        for i in order:
            s = sel.get(i, {})
            if s.get("status") in ("no_photo", "pending"):
                f.write(f"{i}\t{cover[i]['ko']}\t{s['status']}\t{s.get('reason','')}\n")
    print("wrote sheet_nophoto.txt")

# ---------------------------------------------------------------- webp
def cmd_build_webp(ids, outdir):
    sel = jload(OUT + "/selection.json", {})
    os.makedirs(outdir, exist_ok=True); os.makedirs(OUT + "/full", exist_ok=True)
    for did in ids:
        s = sel.get(did)
        if not s or s["status"] != "ok":
            print("skip", did); continue
        p = s["primary"]
        j = api(action="query", titles=p["source_title"], prop="imageinfo", iiprop="url|size", iiurlwidth=1600)
        ii = j["query"]["pages"][0]["imageinfo"][0]
        im = fetch_image(ii["thumburl"])
        im.save(f"{OUT}/full/{did}.jpg", quality=90)
        for w in (480, 960):
            h = round(im.height * w / im.width)
            im.resize((w, h), Image.LANCZOS).save(f"{outdir}/{did}-{w}.webp", "WEBP", quality=80, method=6)
        print("built", did, im.size, flush=True)

def cmd_list(ids, per):
    cands = jload(OUT + "/candidates.json", {})
    for did in ids:
        print("==", did)
        for c in pool_for(cands.get(did, {"items": []}), per, False):
            print(f"  #{c['n']} {short_assess(c['assess']):8} {c['width']}x{c['height']} {c['license']} | {c['file'][:70]} | {c['author'][:25]}")

def main():
    ap = argparse.ArgumentParser()
    for f in ("--list", "--collect", "--download", "--sheets-cand", "--select", "--sheets-final", "--build-webp", "--new-only"):
        ap.add_argument(f, action="store_true")
    ap.add_argument("--ids", default="")
    ap.add_argument("--top", type=int, default=6)
    ap.add_argument("--per", type=int, default=6)
    ap.add_argument("--out", default=OUT + "/webp_test")
    a = ap.parse_args()
    for d in (OUT, CACHE, CAND, SHEETS): os.makedirs(d, exist_ok=True)
    allids = [x["id"] for x in load_cover()]
    ids = [i for i in a.ids.split(",") if i] or allids
    for i in ids:
        if i not in HINTS: sys.exit("unknown id / no hints: " + i)
    if a.list: cmd_list(ids, a.per)
    if a.collect: cmd_collect(ids)
    if a.download: cmd_download(ids, a.top, a.new_only)
    if a.sheets_cand: cmd_sheets_cand(ids, a.per, a.new_only)
    if a.select: cmd_select()
    if a.sheets_final: cmd_sheets_final()
    if a.build_webp: cmd_build_webp(ids, a.out)

if __name__ == "__main__":
    main()
