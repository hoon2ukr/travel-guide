#!/usr/bin/env python3
"""sitemap.xml 을 페이지의 실제 hreflang 선언과 lastmod 에 맞춰 다시 만든다.

  python3 -I tools/build_sitemap.py            # 무엇이 바뀔지만 확인
  python3 -I tools/build_sitemap.py --apply    # 실제로 쓰기

왜: sitemap 은 기본 URL = 한국어(ko), 페이지 <head> 는 기본 URL = 영어(en) 로 정반대로 선언돼 있었다.
    같은 URL 에 상충하는 hreflang 주석은 구글이 신뢰하지 않고 버린다(리뷰 2026-12-17 §1.2).
    또 lastmod 가 2026-12-11/14 로 낡아 있었다.

규칙
  - 기본 주소 = 영어(en). ?lang=ko / ?lang=zh 가 각 언어판. x-default = 기본 주소.
  - 다국어 선언(data-t-ko)이 없는 페이지(pickle-guide, 한국어 전용)는 alternates 없이 lastmod 만.
  - lastmod = 그 파일을 마지막으로 바꾼 커밋 날짜. 아직 커밋하지 않은 수정이 있으면 오늘 날짜.
  - URL 순서는 기존 sitemap 의 순서를 그대로 두고, 새 페이지만 뒤에 붙인다.
"""
import datetime
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
BASE = "https://hoon2ukr.github.io/travel-guide/"
TODAY = datetime.date.today().isoformat()


def git(args):
    return subprocess.run(["git"] + args, cwd=ROOT, capture_output=True, text=True).stdout.strip()


def pages():
    """(url path, 상대 파일 경로) 목록."""
    out = []
    if os.path.exists(ROOT + "/index.html"):
        out.append(("", "index.html"))
    for name in sorted(os.listdir(ROOT)):
        p = "%s/%s/index.html" % (ROOT, name)
        if os.path.isdir(ROOT + "/" + name) and os.path.exists(p) and name != "destinations":
            out.append((name + "/", name + "/index.html"))
    d = ROOT + "/destinations"
    if os.path.isdir(d):
        for name in sorted(os.listdir(d)):
            p = "%s/%s/index.html" % (d, name)
            if os.path.exists(p) and 'http-equiv="refresh"' not in open(p, encoding="utf-8").read():
                out.append(("destinations/%s/" % name, "destinations/%s/index.html" % name))
    k = ROOT + "/korea"
    if os.path.isdir(k):
        for name in sorted(os.listdir(k)):
            p = "%s/%s/index.html" % (k, name)
            if os.path.isdir("%s/%s" % (k, name)) and os.path.exists(p):
                out.append(("korea/%s/" % name, "korea/%s/index.html" % name))
    return out


def lastmod(rel):
    if git(["status", "--porcelain", "--", rel]):
        return TODAY
    d = git(["log", "-1", "--format=%cs", "--", rel])
    return d or TODAY


def multilingual(path):
    """영어 기본 페이지인가. (한국어 전용 페이지는 alternates 를 달지 않는다)"""
    if not os.path.exists(path):
        return False
    head = open(path, encoding="utf-8").read(3000)
    m = re.search(r'<html[^>]*>', head)
    tag = m.group(0) if m else head
    return not ('lang="ko"' in tag and 'data-t-' not in tag)


def has_zh(path):
    """중국어판(?lang=zh)이 실제로 있는 페이지인가. data-t-z 가 없는 페이지(예: Korea Special 영/한 전용)는 zh alternates 를 달지 않는다."""
    if not os.path.exists(path):
        return False
    head = open(path, encoding="utf-8").read(3000)
    m = re.search(r'<html[^>]*>', head)
    tag = m.group(0) if m else head
    if 'data-t-' not in tag:
        return True  # index.html (SPA i18n) supports zh
    return 'data-t-zh' in tag


def main():
    apply = "--apply" in sys.argv
    old = open(ROOT + "/sitemap.xml", encoding="utf-8").read() if os.path.exists(ROOT + "/sitemap.xml") else ""
    order = [u.replace(BASE, "") for u in re.findall(r"<loc>([^<]+)</loc>", old)]
    found = pages()
    paths = {u for u, _ in found}
    ordered = [u for u in order if u in paths] + [u for u, _ in found if u not in order]
    rows = []
    for u in ordered:
        rel = dict(found)[u]
        loc = BASE + u
        lm = lastmod(rel)
        if multilingual(ROOT + "/" + rel):
            if has_zh(ROOT + "/" + rel):
                alts = ('<xhtml:link rel="alternate" hreflang="en" href="%s"/>'
                        '<xhtml:link rel="alternate" hreflang="ko" href="%s?lang=ko"/>'
                        '<xhtml:link rel="alternate" hreflang="zh-CN" href="%s?lang=zh"/>'
                        '<xhtml:link rel="alternate" hreflang="x-default" href="%s"/>' % (loc, loc, loc, loc))
            else:
                alts = ('<xhtml:link rel="alternate" hreflang="en" href="%s"/>'
                        '<xhtml:link rel="alternate" hreflang="ko" href="%s?lang=ko"/>'
                        '<xhtml:link rel="alternate" hreflang="x-default" href="%s"/>' % (loc, loc, loc))
        else:
            alts = ""
        rows.append("<url><loc>%s</loc><lastmod>%s</lastmod>%s</url>\n" % (loc, lm, alts))
    new = ('<?xml version="1.0" encoding="UTF-8"?>\n'
           '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
           'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "".join(rows) + "</urlset>\n")
    dropped = [u for u in order if u not in paths]
    print("urls: %d (was %d) | with alternates: %d | dropped: %s"
          % (len(rows), len(order), sum(1 for r in rows if 'xhtml:link' in r), dropped or "none"))
    print("lastmod values:", sorted({re.search(r"<lastmod>([^<]+)", r).group(1) for r in rows}))
    if new == old:
        print("no change")
        return 0
    if apply:
        open(ROOT + "/sitemap.xml", "w", encoding="utf-8", newline="").write(new)
        print("written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
