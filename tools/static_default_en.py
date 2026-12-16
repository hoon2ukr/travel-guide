#!/usr/bin/env python3
"""정적 HTML 의 '기본 언어'를 영어로 맞춘다 (사이트 기본 언어 = en).

  python3 -I tools/static_default_en.py            # 바뀔 내용만 확인(쓰기 없음)
  python3 -I tools/static_default_en.py --apply    # 실제로 쓰기

왜: <html lang="en">, 영어 title·description 인데 본문 기본 텍스트는 한국어였다.
    (자바스크립트를 실행하지 않는 크롤러·SNS 미리보기·번역 프록시가 읽는 층)

무엇을 바꾸나
  1. <span data-en="English" data-zh="中文">한국어</span>
     → <span data-en="English" data-zh="中文" data-ko="한국어">English</span>
     기본 텍스트(무파라미터 방문) = 영어, 한국어는 data-ko 로 보존해 ?lang=ko 에서 복원.
  2. 페이지 인라인 언어 스크립트: 한국어 복원을 innerHTML 스냅숏 대신 data-ko 에서 읽는다.
     (기본 텍스트가 영어가 되었으므로 스냅숏은 영어가 되어 버린다.)
     data-en 값에 태그가 들어 있는 11개 span 은 textContent 대신 innerHTML 로 넣는다.
  3. 바꾼 뒤 각 파일에 남은 한국어 글자 수를 보고한다(언어 버튼 '한국어'는 제외).
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
HAN = re.compile(r"[가-힣]")
ATTR = re.compile(r'([a-zA-Z0-9:_-]+)\s*=\s*"([^"]*)"')

OLD_SCRIPT = """  [].forEach.call(document.querySelectorAll('[data-en],[data-zh]'),function(e){
    if(e.__ko===undefined)e.__ko=e.innerHTML;
    var v=L==='ko'?null:e.getAttribute('data-'+L);
    if(v!==null)e.textContent=v;else e.innerHTML=e.__ko;
  });"""

NEW_SCRIPT = """  [].forEach.call(document.querySelectorAll('[data-en],[data-zh],[data-ko]'),function(e){
    if(e.__ko===undefined)e.__ko=e.getAttribute('data-ko')!==null?e.getAttribute('data-ko'):e.innerHTML;
    var v=L==='ko'?null:e.getAttribute('data-'+L);
    if(v!==null){if(v.indexOf('<')>=0)e.innerHTML=v;else e.textContent=v}else e.innerHTML=e.__ko;
  });"""

# 정책 페이지 6장은 예전 형태의 스크립트를 쓴다(값을 innerHTML 로 넣는다).
OLD_SCRIPT2 = """  [].forEach.call(document.querySelectorAll('[data-en]'),function(e){
    if(e.__ko===undefined)e.__ko=e.innerHTML;
    var v=L==='ko'?null:e.getAttribute('data-'+L);
    if(v!==null)e.innerHTML=v;else e.innerHTML=e.__ko;
  });"""

NEW_SCRIPT2 = """  [].forEach.call(document.querySelectorAll('[data-en],[data-ko]'),function(e){
    if(e.__ko===undefined)e.__ko=e.getAttribute('data-ko')!==null?e.getAttribute('data-ko'):e.innerHTML;
    var v=L==='ko'?null:e.getAttribute('data-'+L);
    if(v!==null)e.innerHTML=v;else e.innerHTML=e.__ko;
  });"""


def tag_end(s, i):
    """s[i] == '<' 인 태그의 닫는 '>' 위치(따옴표 안의 '>' 는 건너뛴다)."""
    q = None
    j = i + 1
    while j < len(s):
        c = s[j]
        if q:
            if c == q:
                q = None
        elif c in '"\'':
            q = c
        elif c == '>':
            return j
        j += 1
    return -1


def span_close(s, inner_start):
    """span 내용의 끝(짝이 맞는 </span> 시작 위치). 안쪽에 다른 태그가 있어도 센다."""
    depth = 1
    i = inner_start
    while True:
        j = s.find('<', i)
        if j < 0:
            return -1
        if s.startswith('<span', j) and s[j + 5:j + 6] in (' ', '\t', '\n', '\r', '>'):
            k = tag_end(s, j)
            if k < 0:
                return -1
            depth += 1
            i = k + 1
        elif s.startswith('</span>', j):
            depth -= 1
            if depth == 0:
                return j
            i = j + 7
        else:
            k = tag_end(s, j)
            if k < 0:
                return -1
            i = k + 1


def convert_spans(s):
    """data-en span 의 기본 텍스트를 영어로. (새 문자열, 바꾼 수, 건너뛴 목록)"""
    out = []
    pos = 0
    done = 0
    skipped = []
    while True:
        i = s.find('<span', pos)
        if i < 0:
            out.append(s[pos:])
            break
        nxt = s[i + 5:i + 6]
        if nxt not in (' ', '\t', '\n', '\r', '>'):
            out.append(s[pos:i + 5])
            pos = i + 5
            continue
        end = tag_end(s, i)
        if end < 0:
            out.append(s[pos:])
            break
        tag = s[i:end + 1]
        attrs = dict(ATTR.findall(tag))
        if 'data-en' not in attrs or 'data-ko' in attrs:
            out.append(s[pos:end + 1])
            pos = end + 1
            continue
        inner_start = end + 1
        close = span_close(s, inner_start)
        if close < 0:
            skipped.append('unbalanced span @%d' % i)
            out.append(s[pos:end + 1])
            pos = end + 1
            continue
        ko_raw = s[inner_start:close]
        en = html.unescape(attrs['data-en'])
        if not html.unescape(re.sub(r'<[^>]*>', '', ko_raw)).strip():
            out.append(s[pos:end + 1])
            pos = end + 1
            continue
        # data-en 값에 태그가 들어 있으면 그것은 HTML 로 넣는다. 그 밖에는 글자 그대로.
        new_inner = en if '<' in en else html.escape(en, quote=False)
        out.append(s[pos:end])
        out.append(' data-ko="%s">' % html.escape(ko_raw, quote=True))
        out.append(new_inner)
        pos = close
        done += 1
    return ''.join(out), done, skipped


def korean_left(s):
    """<script>/<style> 밖에 남은 한국어 텍스트(무파라미터 방문자가 보는 층)."""
    body = re.sub(r'<(script|style)\b.*?</\1>', '', s, flags=re.S | re.I)
    body = re.sub(r'<[^>]+>', ' ', body)
    return len(HAN.findall(body))


def main():
    apply = '--apply' in sys.argv
    targets = []
    for d in sorted(os.listdir(ROOT + '/destinations')):
        p = '%s/destinations/%s/index.html' % (ROOT, d)
        if os.path.exists(p):
            targets.append(p)
    for d in ('about', 'contact', 'privacy-policy', 'affiliate-disclosure', 'travel-resources', 'photo-credits'):
        p = '%s/%s/index.html' % (ROOT, d)
        if os.path.exists(p):
            targets.append(p)
    changed = []
    total = 0
    leftovers = []
    for p in targets:
        s = open(p, encoding='utf-8').read()
        new, n, skipped = convert_spans(s)
        if OLD_SCRIPT in new:
            new = new.replace(OLD_SCRIPT, NEW_SCRIPT, 1)
            n += 1
        if OLD_SCRIPT2 in new:
            new = new.replace(OLD_SCRIPT2, NEW_SCRIPT2, 1)
            n += 1
        if new != s:
            changed.append((os.path.relpath(p, ROOT), n))
            total += n
            if apply:
                open(p, 'w', encoding='utf-8', newline='').write(new)
        left = korean_left(new)
        if left:
            leftovers.append((os.path.relpath(p, ROOT), left))
        if skipped:
            print('  skipped nested span:', os.path.relpath(p, ROOT), skipped[:2])
    print('files: %d | changed: %d | spans/scripts rewritten: %d | mode: %s'
          % (len(targets), len(changed), total, 'APPLY' if apply else 'dry-run'))
    print('files with Korean text left in the default layer:', len(leftovers))
    for f, n in sorted(leftovers)[:15]:
        print('   %-44s %d chars' % (f, n))
    return 0


if __name__ == '__main__':
    sys.exit(main())
