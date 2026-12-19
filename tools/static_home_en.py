#!/usr/bin/env python3
"""홈 index.html 의 #seo-static 정적 블록을 영어 기본으로 다시 만든다.

  python3 -I tools/static_home_en.py            # 바뀔 내용만 확인
  python3 -I tools/static_home_en.py --apply    # 실제로 쓰기

왜: <html lang="en"> 인데 정적 <h1>·본문이 한국어였고, 89개 도시 링크가 이 블록에만 있었다.
    (자바스크립트를 실행하지 않는 크롤러가 읽는 층 — 리뷰 2026-12-17 §1.1)

블록 내용은 index.html 안의 COVER(89곳)·REGIONS 와 번역 사전
(data/i18n.en.json + 인라인 I18N) 만으로 만든다. 문구를 새로 짓지 않는다.
"""
import html
import json
import os
import re
import sys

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


def varjs(s, name):
    m = re.search(r'^var %s=(.*?);$' % name, s, re.M)
    return json.loads(m.group(1))


def esc(s):
    return html.escape(s, quote=True)


def build(s):
    COVER = varjs(s, "COVER")
    REGIONS = re.findall(r"'([^']+)'", re.search(r'^var REGIONS=\[(.*?)\];$', s, re.M).group(1))
    EN = json.load(open(ROOT + "/data/i18n.en.json", encoding="utf-8"))
    EN.update(varjs(s, "I18N"))

    def T(x):
        if not isinstance(x, str):
            return x
        return EN.get(x, EN.get(h53(x), x))

    free = "https://hooniverse67.gumroad.com/l/malaysia-relocation-free-checklist-2026" \
           "?utm_source=travel_guide&amp;utm_medium=web&amp;utm_campaign=home_strip_free"
    paid = "https://hooniverse67.gumroad.com/l/maldives-couple-guide" \
           "?utm_source=travel_guide&amp;utm_medium=web&amp;utm_campaign=home_strip_product"
    ch = "?utm_source=travel_guide&amp;utm_medium=web&amp;utm_campaign=travel_guide_home"

    out = ['<div class="seo-static" id="seo-static" lang="en">',
           '<h1>World Travel Guide 2027 Edition</h1>',
           '<p>A 2027 world travel guide for travellers departing from Korea, Kuala Lumpur, Los Angeles, New York or Frankfurt. '
           'Pick a country on the globe and compare 89 destinations in 42 countries: nonstop flights and '
           'flight times, visas, hotels, costs, safety and monthly weather, then read it chapter by chapter.</p>']
    for r in REGIONS:
        items = [c for c in COVER if c.get("region") == r]
        if not items:
            continue
        out.append('<h2>%s · %s</h2><ul>' % (esc(T(r)), '%d places' % len(items)))
        for c in items:
            name = esc(T(c["ko"]))
            if not name.endswith("Travel Guide"):
                name += " Travel Guide"
            out.append('<li><a href="destinations/%s/">%s</a> · %s — %s</li>'
                       % (c["id"], name, esc(T(c["country"])), esc(T(c.get("tag") or ""))))
        out.append('</ul>')
    out.append('<p><b>Free checklist</b>: <a href="%s" rel="noopener noreferrer">'
               'Malaysia relocation free checklist 2026 (4-page PDF)</a> · '
               '<b>Featured guide</b>: <a href="%s" rel="noopener noreferrer">'
               'Maldives Couple Travel Guide 2027 (US$4.90)</a> · '
               '<a href="travel-resources/">Travel resources (18)</a></p>' % (free, paid))
    out.append('<p>Read the detailed reviews, videos and notes: '
               '<a href="https://honestreviewnote.blogspot.com%s" target="_blank" rel="noopener noreferrer">Honest Review Note</a> · '
               '<a href="https://blog.naver.com/huginara%s" target="_blank" rel="noopener noreferrer">Korean Blog</a> · '
               '<a href="https://youtube.com/@honestreviewnote%s" target="_blank" rel="noopener noreferrer">YouTube</a> · '
               '<a href="https://klbitesbeyond.blogspot.com%s" target="_blank" rel="noopener noreferrer">KL Bites &amp; Beyond</a></p>'
               % (ch, ch, ch, ch))
    out.append('<p>Website inquiries: <a href="mailto:hoon2u@naver.com">hoon2u@naver.com</a></p>')
    out.append('<nav aria-label="Site information"><a href="about/">About</a> · <a href="contact/">Contact</a> · '
               '<a href="privacy-policy/">Privacy Policy</a> · <a href="affiliate-disclosure/">Affiliate Disclosure</a> · '
               '<a href="travel-resources/">Travel Resources</a></nav>')
    out.append('</div>')
    return "".join(out)


def main():
    apply = "--apply" in sys.argv
    p = ROOT + "/index.html"
    s = open(p, encoding="utf-8").read()
    block = build(s)
    m = re.search(r'<div class="seo-static" id="seo-static"[^>]*>.*?</div></main>', s, re.S)
    if not m:
        raise SystemExit("seo-static block not found")
    new = s[:m.start()] + block + '</main>' + s[m.end():]
    print("old block %d chars -> new block %d chars" % (len(m.group(0)), len(block) + 7))
    print("links in new block:", block.count('<a href="destinations/'))
    if apply:
        open(p, "w", encoding="utf-8", newline="").write(new)
        print("written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
