#!/usr/bin/env python3
"""사이트 기본 언어를 한국어(ko)에서 영어(en)로 바꾼다 (정적 HTML 95장).

  python3 -I tools/default_lang_en.py            # 바뀔 내용만 확인(쓰기 없음)
  python3 -I tools/default_lang_en.py --apply    # 실제로 쓰기

바꾸는 것 (모두 되돌릴 수 있는 문자열 수준 교체)
  1. <html lang="ko" data-t-en data-t-zh>  →  <html lang="en" data-t-ko data-t-en data-t-zh>
  2. <title>한국어</title>                  →  <title>영어</title>   (한국어 제목은 data-t-ko 로 보존)
  3. meta description content             →  영어, 한국어 원문은 data-ko 로 보존
  4. hreflang: en=기본 주소, ko=?lang=ko, zh-CN=?lang=zh, x-default=기본 주소
  5. og/twitter title·description·site_name → 영어 기본
  6. og:locale → en_US 우선
  7. JSON-LD: 한국어 문자열을 사전(data/i18n.en.json)으로 번역, TouristDestination 은 영어 이름·설명
  8. 인라인 스크립트 기본값: L='ko' → L='en', 저장값 복원 조건, ?lang 접미사 규칙, 언어 버튼 URL 규칙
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


EN = json.load(open(ROOT + "/data/i18n.en.json", encoding="utf-8"))
HAN = re.compile(r"[가-힣]")


def tr(s):
    """한국어 문자열 하나를 영어로. 사전에 없으면 그대로 둔다(지어내지 않는다)."""
    if not isinstance(s, str) or not HAN.search(s):
        return s
    if s in EN:
        return EN[s]
    return EN.get(h53(s), s)


def walk(o):
    if isinstance(o, dict):
        return {k: walk(v) for k, v in o.items()}
    if isinstance(o, list):
        return [walk(v) for v in o]
    return tr(o)


def attr(s):
    return html.escape(s, quote=True)


def convert(s):
    """한 파일을 변환. (새 문자열, 적용한 단계 목록, 못 찾은 단계 목록)"""
    done, miss = [], []

    m = re.search(r'<html lang="ko"( data-t-en="[^"]*" data-t-zh="[^"]*")>', s)
    ko_title = re.search(r"<title>(.*?)</title>", s)
    if m and ko_title:
        en_title = re.search(r'data-t-en="([^"]*)"', m.group(1)).group(1)
        zh_title = re.search(r'data-t-zh="([^"]*)"', m.group(1)).group(1)
        kt = ko_title.group(1)
        s = s[: m.start()] + '<html lang="en" data-t-ko="%s" data-t-en="%s" data-t-zh="%s">' % (
            attr(kt), en_title, zh_title) + s[m.end():]
        s = s.replace("<title>%s</title>" % kt, "<title>%s</title>" % en_title, 1)
        done.append("html+title")
    else:
        miss.append("html+title")
        en_title, zh_title, kt = "", "", ""

    m = re.search(r'<meta name="description" content="([^"]*)" data-en="([^"]*)" data-zh="([^"]*)">', s)
    if m:
        ko_d, en_d, zh_d = m.group(1), m.group(2), m.group(3)
        s = s[: m.start()] + '<meta name="description" content="%s" data-ko="%s" data-en="%s" data-zh="%s">' % (
            en_d, ko_d, en_d, zh_d) + s[m.end():]
        done.append("description")
    else:
        miss.append("description")
        ko_d, en_d = "", ""

    # hreflang: 기본 주소 = 영어, 한국어·중국어는 ?lang=
    m = re.search(r'<link rel="alternate" hreflang="ko" href="([^"]+)"><link rel="alternate" hreflang="en" '
                  r'href="([^"]+)"><link rel="alternate" hreflang="zh-CN" href="([^"]+)">'
                  r'<link rel="alternate" hreflang="x-default" href="([^"]+)">', s)
    if m:
        base = m.group(1)
        zh_u = re.sub(r"\?lang=zh.*$", "", m.group(3)) + "?lang=zh"
        ko_u = re.sub(r"\?lang=[a-z-]+$", "", base) + "?lang=ko"
        new = ('<link rel="alternate" hreflang="en" href="%s"><link rel="alternate" hreflang="ko" href="%s">'
               '<link rel="alternate" hreflang="zh-CN" href="%s"><link rel="alternate" hreflang="x-default" href="%s">'
               % (re.sub(r"\?lang=[a-z-]+$", "", base), ko_u, zh_u, re.sub(r"\?lang=[a-z-]+$", "", base)))
        s = s[: m.start()] + new + s[m.end():]
        done.append("hreflang")
    else:
        miss.append("hreflang")

    if en_title:
        for prop in ("og:title", "twitter:title"):
            pat = r'(<meta (?:property|name)="%s" content=")[^"]*(">)' % prop
            if re.search(pat, s):
                s = re.sub(pat, lambda mm: mm.group(1) + en_title + mm.group(2), s, count=1)
                done.append(prop)
            else:
                miss.append(prop)
    if en_d:
        for prop in ("og:description", "twitter:description"):
            pat = r'(<meta (?:property|name)="%s" content=")[^"]*(">)' % prop
            if re.search(pat, s):
                s = re.sub(pat, lambda mm: mm.group(1) + en_d + mm.group(2), s, count=1)
                done.append(prop)
            else:
                miss.append(prop)

    pat = r'(<meta property="og:site_name" content=")[^"]*(">)'
    if re.search(pat, s):
        s = re.sub(pat, lambda mm: mm.group(1) + "World Travel Guide 2027 Edition" + mm.group(2), s, count=1)
        done.append("og:site_name")
    else:
        miss.append("og:site_name")

    pat = r'<meta property="og:locale" content="ko_KR"><meta property="og:locale:alternate" content="en_US">'
    if pat in s:
        s = s.replace(pat, '<meta property="og:locale" content="en_US">'
                           '<meta property="og:locale:alternate" content="ko_KR">', 1)
        done.append("og:locale")
    else:
        miss.append("og:locale")

    # JSON-LD
    def ld(mm):
        raw = mm.group(1)
        try:
            j = json.loads(raw)
        except Exception:
            return mm.group(0)
        j = walk(j)
        if isinstance(j, dict) and j.get("@type") == "TouristDestination":
            if en_title:
                j["name"] = en_title.split(" · ")[0]
            j["alternateName"] = [x for x in [kt.split(" · ")[0], (zh_title.split(" · ")[0] if zh_title else "")] if x]
            if en_d:
                j["description"] = en_d
            j["inLanguage"] = ["en", "ko", "zh-CN"]
        if isinstance(j, dict) and j.get("@type") == "BreadcrumbList" and en_title:
            kt_short = kt.split(" · ")[0]
            for it in j.get("itemListElement", []):
                if isinstance(it, dict) and it.get("name") in (kt, kt_short):
                    it["name"] = en_title.split(" · ")[0]
        return '<script type="application/ld+json">%s</script>' % json.dumps(j, ensure_ascii=False, separators=(",", ":"))

    s2 = re.sub(r'<script type="application/ld\+json">(.*?)</script>', ld, s, flags=re.S)
    if s2 != s:
        done.append("json-ld")
    s = s2

    # 인라인 스크립트 기본값
    #  1) 저장값 복원 가드: 기본값이 영어이므로 "주소에 ?lang 이 없을 때"가 L==='en' 이다.
    s, n = re.subn(r"if\(L==='ko'\)\{try\{var sv=localStorage\.getItem\('trip-lang-2026'\);[^\n]*?\}catch\(e\)\{\}\}?",
                   "if(L==='en'){try{var sv=localStorage.getItem('trip-lang-2026');"
                   "if(sv==='en'||sv==='ko'||sv==='zh')L=sv}catch(e){}}", s)
    if n:
        done.append("lang guard x%d" % n)
    #  2) GA 스니펫과 페이지 스크립트의 기본값
    reps = [
        ("var L='ko',M={", "var L='en',M={"),
        ("if(LK.hasOwnProperty(q.toLowerCase()))L=LK[q.toLowerCase()]",
         "if(LK.hasOwnProperty(q.toLowerCase()))L=LK[q.toLowerCase()]"),
        (",L='ko';", ",L='en';"),
        (",L='ko',st=null;", ",L='en',st=null;"),
        ("if(sv==='en'||sv==='zh')L=sv", "if(sv==='en'||sv==='ko'||sv==='zh')L=sv"),
        ("var sfx=L==='ko'?'':'?lang='+L;", "var sfx=L==='en'?'':'?lang='+L;"),
        ("if(L==='ko')u.searchParams.delete('lang');else u.searchParams.set('lang',L);",
         "if(L==='en')u.searchParams.delete('lang');else u.searchParams.set('lang',L);"),
    ]
    for a, b in reps:
        if a in s and a != b:
            s = s.replace(a, b)
            done.append(a[:28])
    return s, done, miss


def main():
    apply = "--apply" in sys.argv
    files = []
    for base in ("destinations", ""):
        d = os.path.join(ROOT, base) if base else ROOT
        for name in sorted(os.listdir(d)):
            p = os.path.join(d, name, "index.html")
            if os.path.exists(p):
                files.append(p)
    changed, skipped, problems = [], [], []
    for p in files:
        s = open(p, encoding="utf-8").read()
        if 'trip-lang-2026' not in s:
            skipped.append(os.path.relpath(p, ROOT))
            continue
        new, done, miss = convert(s)
        if new != s:
            changed.append(os.path.relpath(p, ROOT))
            if apply:
                open(p, "w", encoding="utf-8", newline="").write(new)
        if miss:
            problems.append((os.path.relpath(p, ROOT), miss))
    print("changed: %d | unchanged: %d | language script absent: %d | mode: %s"
          % (len(changed), len(files) - len(changed) - len(skipped), len(skipped), "APPLY" if apply else "dry-run"))
    print("language script absent:", skipped)
    print("steps not found:", len(problems))
    for p, mi in problems[:10]:
        print("  ", p, mi)
    return 0


if __name__ == "__main__":
    sys.exit(main())
