#!/usr/bin/env python3
"""여행지 정적 페이지 89장에 제휴(Klook·Amazon)·운영자 자료 슬롯을 일괄로 넣는다.

  python3 -I tools/affiliate_expand_dest_pages.py            # 바뀔 내용만 확인
  python3 -I tools/affiliate_expand_dest_pages.py --apply    # 실제로 쓰기

페이지마다 세 곳
  top   : 헤더 바로 뒤 — 클룩(도시 이름 검색) + 아마존(그 나라 플러그 형식·보조배터리)
  tours : 핵심 요약(<ul class="pts">) 직후 — data 의 투어 1~2개를 클룩 검색 딥링크로
  own   : 같은 권역 링크(nav.more) 직전 — 도시에 맞는 운영자 자료(Gumroad) 1~2개(제휴 아님)

모든 글은 한국어를 원문으로 두고 data-en / data-zh 를 붙인다(기본 언어 영어).
블록은 <!--aff:이름--> … <!--/aff--> 로 감싸 다시 돌려도 중복되지 않는다.
"""
import html
import json
import os
import re
import sys
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
M = 0xFFFFFFFF


def imul(a, b):
    return (a * b) & M


def h53(s):
    u = []
    for ch in s:
        o = ord(ch)
        if o > 0xFFFF:
            o -= 0x10000
            u += [0xD800 + (o >> 10), 0xDC00 + (o & 0x3FF)]
        else:
            u.append(o)
    h1, h2 = 0xDEADBEEF, 0x41C6CE57
    for c in u:
        h1 = imul(h1 ^ c, 2654435761)
        h2 = imul(h2 ^ c, 1597334677)
    h1 = imul(h1 ^ (h1 >> 16), 2246822507)
    h1 = (h1 ^ imul(h2 ^ (h2 >> 13), 3266489909)) & M
    h2 = imul(h2 ^ (h2 >> 16), 2246822507)
    h2 = (h2 ^ imul(h1 ^ (h1 >> 13), 3266489909)) & M
    n = 4294967296 * (2097151 & h2) + (h1 & M)
    d = "0123456789abcdefghijklmnopqrstuvwxyz"
    o = ""
    while n:
        o = d[n % 36] + o
        n //= 36
    return o or "0"


EN = json.load(open(ROOT + "/data/i18n.en.json", encoding="utf-8"))
ZH = json.load(open(ROOT + "/data/i18n.zh.json", encoding="utf-8"))


def tr_en(s):
    return EN.get(h53(s), s)


def tr_zh(s):
    return ZH.get(h53(s), s)


def esc(s):
    return html.escape(str(s), quote=True)


AID = "147123"
TAG = "honestrev0303-20"


def klook(q):
    return "https://www.klook.com/search/result/?query=%s&aid=%s" % (urllib.parse.quote(str(q), safe=""), AID)


def amazon(q):
    return "https://www.amazon.com/s?k=%s&tag=%s" % (urllib.parse.quote(str(q), safe=""), TAG)


def plug_info(c):
    p = str((c.get("meta") or {}).get("plug", ""))
    out = []
    for m in re.finditer(r"[A-L](?:[\s·,/]?[A-L])*형", p):
        for x in re.findall(r"[A-L]", m.group(0)):
            if x not in out:
                out.append(x)
    out.sort()
    v = re.search(r"(\d{2,3})\s*V", p)
    return " ".join(out).lower(), (int(v.group(1)) if v else 0)


def amazon_items(c):
    letters, volt = plug_info(c)
    up = letters.upper()
    items = [{
        "q": ("travel adapter type " + letters) if letters else "universal travel adapter",
        "ko": "변환 플러그" + ("(%s형)" % up if up else ""),
        "en": "Plug adapter" + (" (type %s)" % up if up else ""),
        "zh": "转换插头" + ("（%s型）" % up if up else ""),
    }]
    if volt and volt < 150:
        items.append({"q": "travel voltage converter 110v to 220v", "ko": "변압기(110V→220V)",
                      "en": "Voltage converter (110→220V)", "zh": "变压器（110V→220V）"})
    else:
        items.append({"q": "travel power bank 10000mah", "ko": "보조배터리 10,000mAh",
                      "en": "Power bank 10,000mAh", "zh": "充电宝10,000mAh"})
    return items


# ---------------------------------------------------------------- 운영자 자료(설정 파일에서 읽기)
CFG = open(ROOT + "/config/affiliate-config.js", encoding="utf-8").read()
PRODUCTS = {}
for m in re.finditer(
        r"id:\s*'([a-z0-9-]+)',\s*\n\s*title:\s*'([^']*)',\s*\n\s*price:\s*([\d.]+),\s*priceLabel:\s*'([^']*)',\s*url:\s*'([^']*)'",
        CFG):
    PRODUCTS[m.group(1)] = {"id": m.group(1), "title": m.group(2), "price": m.group(4), "url": m.group(5)}


def own_products(c):
    if c["id"] == "kl":
        ids = ["kuala-lumpur-field-guide-2026", "kl-maafushi-travel-bundle"]
    elif c["id"] == "maldives":
        ids = ["maldives-couple-2027", "maafushi-budget-calculator-2026"]
    elif c.get("country") == "한국":
        ids = ["korea-survival-2026", "couple-budget-2027"]
    else:
        ids = ["couple-budget-2027"]
    return [PRODUCTS[i] for i in ids if i in PRODUCTS and PRODUCTS[i]["url"]]


# 클룩 호텔 목적지 페이지(도시별) — config/klook-hotel-map.json 은 클룩 사이트맵
# sitemap-destination-hotel-plain_en-us.xml(2026-12-17)에서 뽑았다. 값이 없는 3곳은 검색 결과로 보낸다.
KLHOTEL = json.load(open(ROOT + "/config/klook-hotel-map.json", encoding="utf-8"))


def klook_hotel(c):
    v = KLHOTEL.get(c["id"])
    if v:
        return "https://www.klook.com/en-US/destination/%s/3-hotel/?aid=%s" % (v, AID)
    return klook((c.get("en") or c.get("ko") or "") + " hotels")


AFF_NOTE = ("제휴 링크입니다. 이용자가 내는 금액은 같고 운영자가 수수료를 받을 수 있습니다.",
            "Affiliate links: you pay the same and the operator may earn a commission.",
            "联盟链接：您支付金额不变，运营者可能获得佣金。")
OWN_NOTE = ("운영자가 직접 만든 자료이며 제휴 링크가 아닙니다.",
            "Made by the operator. These are not affiliate links.",
            "由运营者自制，不是联盟链接。")


def aff_link(href, ko, en, zh, ga, sub=None):
    subh = ""
    if sub:
        subh = '<small><span data-en="%s" data-zh="%s">%s</span></small>' % (esc(sub[1]), esc(sub[2]), esc(sub[0]))
    return ('<a href="%s" target="_blank" rel="sponsored nofollow noopener noreferrer" data-ga="%s">'
            '<b><span data-en="%s" data-zh="%s">%s</span></b>%s</a>'
            % (esc(href), esc(ga), esc(en), esc(zh), esc(ko), subh))


def own_link(href, title, price, ga):
    return ('<a href="%s" target="_blank" rel="noopener noreferrer" data-ga="%s"><b>%s</b>'
            '<small><span data-en="%s · Gumroad · made by the operator" data-zh="%s · Gumroad · 运营者自制">'
            '%s · Gumroad · 운영자 제작</span></small></a>'
            % (esc(href), esc(ga), esc(title), esc(price), esc(price), esc(price)))


def aff_note(short=False):
    if short:
        return ('<p class="aff-n"><span data-en="Affiliate links" data-zh="联盟链接">제휴 링크</span> · '
                '<a href="../../affiliate-disclosure/" data-p="../../affiliate-disclosure/{q}">'
                '<span data-en="Affiliate disclosure" data-zh="联盟披露">제휴 고지</span></a></p>')
    return ('<p class="aff-n"><span data-en="%s" data-zh="%s">%s</span> '
            '<a href="../../affiliate-disclosure/" data-p="../../affiliate-disclosure/{q}">'
            '<span data-en="Affiliate disclosure" data-zh="联盟披露">제휴 고지</span></a></p>'
            % (esc(AFF_NOTE[1]), esc(AFF_NOTE[2]), esc(AFF_NOTE[0])))


AFF_CSS = (
    ".aff{margin:16px 0 0;padding:14px 16px;border:1px solid var(--line);border-left:4px solid var(--ac);border-radius:10px;background:var(--panel)}\n"
    ".aff-t{margin:0;font:700 16px/1.4 var(--display)}\n"
    ".aff-l{display:grid;gap:8px;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));margin:10px 0 0}\n"
    ".aff-l a{display:block;padding:10px 14px;border:1px solid var(--line);border-radius:10px;text-decoration:none;color:var(--ink)}\n"
    ".aff-l a b{display:block;font:700 15px/1.4 var(--display);color:var(--ac)}\n"
    ".aff-l a small{display:block;color:var(--muted);font-size:12.5px}\n"
    ".aff-n{font-size:12.5px;color:var(--muted);margin:8px 0 0}"
)


def block(name, inner):
    return "<!--aff:%s-->%s<!--/aff-->" % (name, inner)


def top_block(c):
    city_en, cp = c["en"], c["ko"]
    cz = tr_zh(cp)
    items = amazon_items(c)
    am_sub = (items[0]["ko"] + " · " + items[1]["ko"],
              items[0]["en"] + " · " + items[1]["en"],
              items[0]["zh"] + " · " + items[1]["zh"])
    inner = ('<div class="aff" data-aff="top"><p class="aff-t"><span data-en="Get ready for this trip" '
             'data-zh="这样准备这趟旅行">이 여행지, 이렇게 준비합니다</span></p><div class="aff-l">' +
             aff_link(klook(city_en + " tours"), cp + " 투어·입장권 보기", city_en + " tours & tickets",
                      cz + "行程与门票", "affiliate_klook_dest_top",
                      ("현지 투어·입장권·공항 픽업", "Local tours, attraction tickets and airport transfers",
                       "当地行程、门票与机场接送")) +
             aff_link(amazon(items[0]["q"]), "출발 전 준비물 보기", "Travel gear for this trip",
                      "出发前必备用品", "affiliate_amazon_dest_top", am_sub) +
             "</div>" + aff_note() + "</div>")
    return block("top", inner)


def tours_block(c):
    rows = [r for r in (((c.get("tours") or {}).get("rows")) or [])[:2] if r and r[0]]
    if not rows:
        return ""
    out = []
    for r in rows:
        ko = str(r[0]).strip()
        en, zh = tr_en(ko), tr_zh(ko)
        q = en if en != ko else ko
        out.append(aff_link(klook(q), ko, en, zh, "affiliate_klook_dest_tour",
                            ("클룩에서 날짜·요금 보기", "See dates and prices on Klook", "在Klook查看日期与价格")))
    inner = ('<div class="aff" data-aff="tours"><p class="aff-t"><span data-en="Popular tours here" '
             'data-zh="当地热门行程">이 도시 인기 투어</span></p><div class="aff-l">' + "".join(out) +
             "</div>" + aff_note(True) + "</div>")
    return block("tours", inner)


def stays_block(c):
    """숙소 영역: 클룩 호텔 목적지 페이지(도시별) 1장."""
    cp, city_en = c["ko"], c["en"]
    cz = tr_zh(cp)
    inner = ('<div class="aff" data-aff="stays"><p class="aff-t"><span data-en="Where to stay" '
             'data-zh="住宿">이 여행지 숙소</span></p><div class="aff-l">' +
             aff_link(klook_hotel(c), cp + " 숙소 보기", "Hotels in " + city_en + " on Klook",
                      cz + "住宿", "affiliate_klook_stays",
                      ("클룩 호텔 검색 · 같은 화면에서 가격 비교",
                       "Klook hotel search — prices on one page",
                       "Klook酒店搜索 · 同页比较价格")) +
             "</div>" + aff_note(True) +
             '<p class="aff-n"><span data-en="The hotel tables in the full guide link to Booking.com. '
             'Compare both before you book." data-zh="完整指南中的住宿表链接到Booking.com，预订前可两边比较。">'
             '전체 가이드의 숙소 표는 Booking.com으로 이어집니다. 예약 전에 두 곳을 함께 비교해 보세요.</span></p></div>')
    return block("stays", inner)


def own_block(c):
    prods = own_products(c)
    if not prods:
        return ""
    links = []
    for p in prods:
        u = p["url"] + ("&" if "?" in p["url"] else "?") + \
            "utm_source=travel_guide&utm_medium=web&utm_campaign=guide_dest"
        links.append(own_link(u, p["title"], p["price"], "product_" + p["id"]))
    inner = ('<div class="aff" data-aff="own"><p class="aff-t"><span data-en="Guides for this trip" '
             'data-zh="本地资料">이 여행지 자료</span></p><div class="aff-l">' + "".join(links) +
             '</div><p class="aff-n"><span data-en="%s" data-zh="%s">%s</span></p></div>'
             % (esc(OWN_NOTE[1]), esc(OWN_NOTE[2]), esc(OWN_NOTE[0])))
    return block("own", inner)


def remove_div_block(s, i):
    """Remove the <div> starting at index i, counting nested divs."""
    depth, j = 0, i
    while True:
        o = s.find("<div", j + 4)
        cl = s.find("</div>", j + 4)
        if cl < 0:
            return s
        if 0 <= o < cl:
            depth += 1
            j = o
        elif depth == 0:
            return s[:i] + s[cl + 6:]
        else:
            depth -= 1
            j = cl


def strip_blocks(s):
    s = re.sub(r"\n?<!--aff:(?:top|tours|own|stays)-->.*?<!--/aff-->", "", s, flags=re.S)
    while True:
        i = s.find('<div class="aff">')
        if i < 0:
            break
        s = remove_div_block(s, i)
    return s


def ensure_css(s):
    if ".aff-l{" in s:
        return s
    return s.replace("</style>", AFF_CSS + "\n</style>", 1)


def convert(s, c):
    s = ensure_css(strip_blocks(s))
    s = s.replace("</header>\n", "</header>\n" + top_block(c) + "\n", 1)
    i = s.find('<ul class="pts">')
    if i >= 0:
        tb = tours_block(c)
        if tb:
            j = s.find("</ul>", i)
            s = s[:j + 5] + "\n" + tb + s[j + 5:]
    sb = stays_block(c)
    if sb:
        i = s.find('<nav class="more"')
        if i >= 0:
            s = s[:i] + sb + "\n" + s[i:]
    ob = own_block(c)
    if ob:
        i = s.find('<nav class="more"')
        if i >= 0:
            s = s[:i] + ob + "\n" + s[i:]
    return s


def main():
    apply = "--apply" in sys.argv
    COVER = {}
    for line in open(ROOT + "/index.html", encoding="utf-8").read().split("\n"):
        if line.startswith("var COVER="):
            for cc in json.loads(line[len("var COVER="):].rstrip().rstrip(";")):
                COVER[cc["id"]] = cc
            break
    print("products parsed:", len(PRODUCTS))
    changed, problems = [], []
    for i in sorted(COVER):
        p = "%s/destinations/%s/index.html" % (ROOT, i)
        if not os.path.exists(p):
            problems.append((i, "no page"))
            continue
        c = json.load(open("%s/data/%s.json" % (ROOT, i), encoding="utf-8"))
        s = open(p, encoding="utf-8").read()
        new = convert(s, c)
        if new != s:
            changed.append(i)
            if apply:
                open(p, "w", encoding="utf-8", newline="").write(new)
        if new.count("<!--aff:") != new.count("<!--/aff-->"):
            problems.append((i, "marker mismatch"))
        if '<div class="aff"' not in new:
            problems.append((i, "no aff block"))
    print("pages changed: %d / %d | mode: %s" % (len(changed), len(COVER), "APPLY" if apply else "dry-run"))
    print("problems:", problems[:10])
    return 0


if __name__ == "__main__":
    sys.exit(main())
