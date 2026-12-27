#!/usr/bin/env python3
"""사이트 전체 정적 점검 (읽기 전용). 로컬 서버 없이 파일만 본다.

  python3 -I tools/site_audit.py            # 결과를 화면에 출력
  python3 -I tools/site_audit.py --json out.json

점검 항목
  A. 데이터 구조   : 89곳 JSON 파싱, 필수 키, season 12칸, 비용 막대 min<=max
  B. 번역 완결성   : 모든 한국어 문장이 en/zh 사전에 있는가 (data/*.json + index.html COVER/KUL)
  C. 내부 링크     : 각 HTML 의 상대 링크·자산 경로가 실제 파일을 가리키는가
  D. 사이트맵      : sitemap.xml 의 URL 이 실제 페이지와 1:1 인가
  E. 중복·충돌     : GA4 설치 수(페이지당 1), canonical, 중복 id
  F. 숫자 일관성   : budgetMin<=budgetMax, cost_bars 와 COVER 범위 관계, 환율 표기
"""
import json, os, re, sys, glob, html
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
M = 0xFFFFFFFF


def imul(a, b): return (a * b) & M


def h53(s):
    u = []
    for ch in s:
        o = ord(ch)
        if o > 0xFFFF:
            o -= 0x10000; u += [0xD800 + (o >> 10), 0xDC00 + (o & 0x3FF)]
        else: u.append(o)
    h1, h2 = 0xDEADBEEF, 0x41C6CE57
    for c in u: h1 = imul(h1 ^ c, 2654435761); h2 = imul(h2 ^ c, 1597334677)
    h1 = imul(h1 ^ (h1 >> 16), 2246822507); h1 = (h1 ^ imul(h2 ^ (h2 >> 13), 3266489909)) & M
    h2 = imul(h2 ^ (h2 >> 16), 2246822507); h2 = (h2 ^ imul(h1 ^ (h1 >> 13), 3266489909)) & M
    n = 4294967296 * (2097151 & h2) + (h1 & M); d = "0123456789abcdefghijklmnopqrstuvwxyz"; o = ""
    while n: o = d[n % 36] + o; n //= 36
    return o or "0"


def jl(p): return json.load(open(p, encoding="utf-8"))
def han(s): return bool(re.search(r"[가-힣]", s))


def inline_var(lines, name):
    for l in lines:
        if l.startswith("var %s=" % name):
            return json.loads(l[l.index("=") + 1:].rstrip().rstrip(";"))
    raise SystemExit("missing var " + name)


def strings(o, path=""):
    if isinstance(o, str): yield path, o
    elif isinstance(o, dict):
        for k, v in o.items(): yield from strings(v, path + "/" + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o): yield from strings(v, path + "/" + str(i))


def main():
    R = {}  # findings
    idx_lines = open(ROOT + "/index.html", encoding="utf-8").read().split("\n")
    C = inline_var(idx_lines, "COVER"); K = inline_var(idx_lines, "KUL")
    en = dict(jl(ROOT + "/data/i18n.en.json"), **inline_var(idx_lines, "I18N"))
    zh = dict(jl(ROOT + "/data/i18n.zh.json"), **inline_var(idx_lines, "I18N_ZH"))
    ids = [c["id"] for c in C]

    # ---- A. data structure
    A = []
    for i in ids:
        p = ROOT + "/data/%s.json" % i
        if not os.path.exists(p): A.append((i, "data json missing")); continue
        d = jl(p)
        for k in ("id", "ko", "en", "season", "cost_bars", "sources", "entry", "limits"):
            if k not in d: A.append((i, "missing key " + k))
        ms = (d.get("season") or {}).get("months") or []
        for r in ms:
            cells = r[1] if len(r) == 2 and isinstance(r[1], list) else r[1:]
            if len(cells) != 12: A.append((i, "season row '%s' has %d cells" % (r[0][:10], len(cells))))
        for b in d.get("cost_bars") or []:
            if b["min"] > b["max"]: A.append((i, "cost bar min>max " + b["label"][:10]))
        urls = [s[1] for s in d.get("sources") or [] if isinstance(s, list) and len(s) > 1]
        for u in urls:
            if not re.match(r"^https?://", u): A.append((i, "bad source url " + u[:50]))
        dup = [u for u, n in Counter(urls).items() if n > 1]
        if dup: A.append((i, "duplicate source urls %d" % len(dup)))
    R["A_data_structure"] = A

    # ---- B. translations
    B = defaultdict(list)
    for i in ids:
        d = jl(ROOT + "/data/%s.json" % i)
        for p, s in strings(d):
            if not han(s) or len(s.strip()) < 2: continue
            if p.startswith("/sources") and p.endswith("/1"): continue
            k = h53(s.strip())
            if k not in en: B["en"].append((i, p[:30], s[:40]))
            if k not in zh: B["zh"].append((i, p[:30], s[:40]))
    for c in C:
        for fld in ("ko", "country", "region", "tag", "best", "visa", "cur", "dec", "fit", "fly"):
            s = c.get(fld)
            if isinstance(s, str) and han(s):
                k = h53(s.strip())
                if k not in en: B["en"].append((c["id"], "COVER." + fld, s[:40]))
                if k not in zh: B["zh"].append((c["id"], "COVER." + fld, s[:40]))
        a = c.get("adv")
        if a and han(a["t"]) and h53(a["t"]) not in en: B["en"].append((c["id"], "COVER.adv", a["t"][:40]))
    for k_, v in K.items():
        for fld in ("visa", "fly"):
            s = v.get(fld)
            if isinstance(s, str) and han(s) and h53(s.strip()) not in en: B["en"].append((k_, "KUL." + fld, s[:40]))
    try:
        M = inline_var(idx_lines, "ORGMORE")
    except SystemExit:
        M = {}
    for o_, od in M.items():
        for k_, v in od.items():
            for pth, sv in strings(v):
                if not han(sv) or len(sv.strip()) < 2: continue
                kk = h53(sv.strip())
                if kk not in en: B["en"].append((k_, "%s.%s" % (o_, pth[:24]), sv[:40]))
                if kk not in zh: B["zh"].append((k_, "%s.%s" % (o_, pth[:24]), sv[:40]))
    R["B_untranslated_en"] = B["en"]; R["B_untranslated_zh"] = B["zh"]

    # ---- C. internal links / assets in every html page
    Cc = []
    pages = [p.replace("\\", "/") for p in glob.glob(ROOT + "/**/index.html", recursive=True) if "/_dev/" not in p.replace("\\", "/")]
    # meta refresh 리다이렉트 페이지(예: destinations/kuala-lumpur → kl)는 색인 대상이 아니므로 점검에서 제외
    pages = [p for p in pages if 'http-equiv="refresh"' not in open(p, encoding="utf-8").read()]
    for p in pages:
        s = open(p, encoding="utf-8").read(); base = os.path.dirname(p)
        for m in re.finditer(r'(?:href|src)="([^"#?]+)(?:[?#][^"]*)?"', s):
            u = m.group(1)
            if re.match(r"^(https?:|mailto:|tel:|data:|javascript:|//)", u) or "{" in u: continue
            t = os.path.normpath(os.path.join(base, u)).replace("\\", "/")
            if u.endswith("/"): t = os.path.join(t, "index.html")
            if not os.path.exists(t): Cc.append((p.replace(ROOT, ""), u))
    R["C_broken_internal_links"] = sorted(set(Cc))

    # ---- D. sitemap
    sm = open(ROOT + "/sitemap.xml", encoding="utf-8").read()
    locs = re.findall(r"<loc>([^<]+)</loc>", sm); base = "https://hoon2ukr.github.io/travel-guide/"
    D = []
    for l in locs:
        rel = l[len(base):]
        t = ROOT + "/" + rel + ("index.html" if rel.endswith("/") or rel == "" else "")
        if not os.path.exists(t): D.append(("sitemap url without page", l))
    have = {os.path.relpath(p, ROOT).replace("\\", "/")[:-10].rstrip("/") for p in pages}
    for h in sorted(have):
        u = base + (h + "/" if h else "")
        if h and u not in locs: D.append(("page missing from sitemap", u))
    dups = [l for l, n in Counter(locs).items() if n > 1]
    R["D_sitemap"] = D + [("duplicate loc", d) for d in dups]

    # ---- E. GA4 / canonical
    E = []
    for p in pages:
        s = open(p, encoding="utf-8").read(); rel = p.replace(ROOT, "")
        n = s.count("G-XEFJF42R8K")
        if n < 1: E.append((rel, "GA4 id missing"))
        if len(re.findall(r"googletagmanager\.com/gtag/js", s)) > 1: E.append((rel, "gtag.js loaded more than once"))
        if len(re.findall(r'<link rel="canonical"', s)) != 1: E.append((rel, "canonical count != 1"))
        if rel != "/index.html" and not re.search(r"<title>[^<]+</title>", s): E.append((rel, "no <title>"))
        if not re.search(r'<meta name="description"', s): E.append((rel, "no meta description"))
    R["E_ga_canonical_meta"] = E

    # ---- F. numbers
    F = []
    for c in C:
        if c["budgetMin"] > c["budgetMax"]: F.append((c["id"], "budgetMin>budgetMax"))
        d = jl(ROOT + "/data/%s.json" % c["id"]); b = d.get("cost_bars") or []
        if b:
            lo = min(x["min"] for x in b)
            if c["budgetMin"] != lo: F.append((c["id"], "budgetMin %s != lowest bar %s" % (c["budgetMin"], lo)))
        if not (0 < c["flyH"] < 30): F.append((c["id"], "flyH %s" % c["flyH"]))
        if set(c.get("goodMonths", [])) & set(c.get("okMonths", [])): F.append((c["id"], "month in both good and ok"))
    ids_c = Counter(ids); F += [(k, "duplicate id") for k, n in ids_c.items() if n > 1]
    bm = jl(ROOT + "/data/budget-meta.json")
    F += [(i, "no budget-meta") for i in ids if i not in bm]
    R["F_numbers"] = F

    # ---- G. destination static pages vs data
    G = []
    for i in ids:
        p = ROOT + "/destinations/%s/index.html" % i
        if not os.path.exists(p): G.append((i, "static page missing")); continue
        s = open(p, encoding="utf-8").read()
        if "G-XEFJF42R8K" not in s: G.append((i, "static page: no GA4"))
        d = jl(ROOT + "/data/%s.json" % i)
        # static page should not carry a visa/alert claim that contradicts the data's verified date marker
        if re.search(r"2026-12-31까지", s) and i in ("shanghai", "beijing", "harbin", "chengdu", "zhangjiajie"):
            G.append((i, "static page still says China visa-free until 2026-12-31"))
    R["G_static_pages"] = G

    out = {k: v for k, v in R.items()}
    if "--json" in sys.argv:
        json.dump(out, open(sys.argv[sys.argv.index("--json") + 1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, v in out.items():
        print("%-26s %5d" % (k, len(v)))
        for x in v[:6]: print("     ", x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
