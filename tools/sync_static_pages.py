#!/usr/bin/env python3
"""destinations/<id>/index.html (검색엔진용 정적 사본)을 라이브 데이터와 맞춘다.

  python3 -I tools/sync_static_pages.py            # 바뀔 내용만 보고(쓰기 없음)
  python3 -I tools/sync_static_pages.py --apply    # 실제로 쓰기

정적 페이지는 아래 값을 라이브 데이터에서 복사한 사본이다. 이 값들만 갱신하고 나머지 구조는 그대로 둔다.
  - 한눈에 보기 <dl class="f"> 의 <dd> 12칸 중: 인천 출발(COVER.fly), 쿠알라룸푸르 출발(KUL.fly),
    로스앤젤레스·뉴욕·프랑크푸르트 출발(ORGMORE.LAX/NYC/FRA.fly), 입국·비자(COVER.visa),
    가기 좋은 때(COVER.best), 12월 날씨·요금(COVER.dec), 이런 여행자에게(COVER.fit), 예산(COVER.budgetMin~Max)
  - 핵심 요약 <ul class="pts"> 4개 항목: data/<id>.json 의 key[0..3] 제목(b)과 본문(t)

번역(data-en, data-zh)은 data/i18n.{en,zh}.json 과 index.html 의 인라인 사전에서만 가져온다.
사전에 없으면 그 칸은 건드리지 않고 목록으로 보고한다(아무것도 지어내지 않는다).
"""
import json, os, re, sys, html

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


def var(lines, name):
    for l in lines:
        if l.startswith("var %s=" % name):
            return json.loads(l[l.index("=") + 1:].rstrip().rstrip(";"))
    raise SystemExit("missing " + name)


def esc(s): return html.escape(s, quote=True)


def span(ko, en, zh):
    return '<span data-en="%s" data-zh="%s">%s</span>' % (esc(en), esc(zh), html.escape(ko, quote=True))


def main():
    apply = "--apply" in sys.argv
    L = open(ROOT + "/index.html", encoding="utf-8").read().split("\n")
    C = {c["id"]: c for c in var(L, "COVER")}; K = var(L, "KUL"); M = var(L, "ORGMORE")
    en = dict(json.load(open(ROOT + "/data/i18n.en.json", encoding="utf-8")), **var(L, "I18N"))
    zh = dict(json.load(open(ROOT + "/data/i18n.zh.json", encoding="utf-8")), **var(L, "I18N_ZH"))
    changed, missing, untouched = [], [], 0
    for i, c in C.items():
        p = "%s/destinations/%s/index.html" % (ROOT, i)
        s = open(p, encoding="utf-8").read(); orig = s
        d = json.load(open("%s/data/%s.json" % (ROOT, i), encoding="utf-8"))
        want_dd = {1: c["fly"], 2: (K.get(i) or {}).get("fly", ""),
                   3: ((M.get("LAX") or {}).get(i) or {}).get("fly", ""),
                   4: ((M.get("NYC") or {}).get(i) or {}).get("fly", ""),
                   5: ((M.get("FRA") or {}).get(i) or {}).get("fly", ""),
                   6: c["visa"], 8: c["best"], 9: c["dec"], 10: c["fit"]}

        def tr(ko):
            k = h53(ko.strip())
            return (en.get(k), zh.get(k))

        # ---- <dl class="f"> dd cells
        dl_m = re.search(r'(<dl class="f">)(.*?)(</dl>)', s, re.S)
        dds = list(re.finditer(r"<dd>(.*?)</dd>", dl_m.group(2), re.S))
        if len(dds) != 12: missing.append((i, "dd count %d" % len(dds))); continue
        inner = dl_m.group(2); new_inner = inner
        for idx in sorted(want_dd, reverse=True):
            ko = want_dd[idx]
            cur_ko = html.unescape(re.sub(r"<[^>]+>", "", dds[idx].group(1))).strip()
            if cur_ko == ko or not ko: continue
            e, z = tr(ko)
            if e is None or z is None:
                missing.append((i, "dd%d no translation: %s" % (idx, ko[:40]))); continue
            a, b = dds[idx].span(1)
            new_inner = new_inner[:a] + span(ko, e, z) + new_inner[b:]
        s = s[:dl_m.start(2)] + new_inner + s[dl_m.end(2):]
        # budget cell (plain text)
        bud = "$%s ~ $%s" % (format(c["budgetMin"], ","), format(c["budgetMax"], ","))
        s = re.sub(r"(<dd>)\$[\d,]+ ~ \$[\d,]+(</dd></dl>)", r"\g<1>%s\g<2>" % bud, s, count=1)

        # ---- key points
        pm = re.search(r'(<ul class="pts">)(.*?)(</ul>)', s, re.S)
        lis = list(re.finditer(r"<li><b>(.*?)</b>(.*?)</li>", pm.group(2), re.S))
        if len(lis) == 4:
            out = []
            ok = True
            for n, k in enumerate(d["key"][:4]):
                eb, zb = tr(k["b"]); et, zt = tr(k["t"])
                if None in (eb, zb, et, zt):
                    # keep the existing item when it already matches; otherwise report
                    cur_b = html.unescape(re.sub(r"<[^>]+>", "", lis[n].group(1))).strip()
                    cur_t = html.unescape(re.sub(r"<[^>]+>", "", lis[n].group(2))).strip()
                    if cur_b == k["b"] and cur_t == k["t"]: out.append(lis[n].group(0)); continue
                    missing.append((i, "key%d no translation" % n)); ok = False; out.append(lis[n].group(0)); continue
                out.append("<li><b>%s</b>%s</li>" % (span(k["b"], eb, zb), span(k["t"], et, zt)))
            new_ul = "".join(out)
            s = s[:pm.start(2)] + new_ul + s[pm.end(2):]
        if s != orig:
            changed.append(i)
            if apply: open(p, "w", encoding="utf-8", newline="").write(s)
        else: untouched += 1
    print("pages changed:", len(changed), "| unchanged:", untouched, "| mode:", "APPLY" if apply else "dry-run")
    print("changed:", changed)
    print("untranslated/skipped:", len(missing))
    for m in missing[:15]: print("  ", m)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
