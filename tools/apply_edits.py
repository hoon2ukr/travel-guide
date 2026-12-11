#!/usr/bin/env python3
"""data/<id>.json 과 data/i18n.{en,zh}.json 에 검증된 수정 목록을 적용한다.

  python tools/apply_edits.py tools/data_edits/<file>.json [--dry-run]

안전장치
  - 각 수정은 'old' 가 현재 값과 정확히 같을 때만 적용한다(다르면 중단, 아무것도 쓰지 않음).
  - 새 한국어 문장마다 en/zh 번역이 있어야 한다(없으면 중단). 사전 키는 index.html 의 h53 과 같다.
  - 옛 사전 키는 지우지 않는다(다른 챕터가 같은 문장을 쓸 수 있다).

참고: 2026-12-10 이후 data/ 가 기준 원본이다. build_data.py 를 --rev 로 다시 돌리면
이 수정이 사라지므로, 새로 만들지 말고 --verify 만 쓴다.
"""
import argparse, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
M = 0xFFFFFFFF


def imul(a, b):
    return (a * b) & M


def h53(s):
    units = []
    for ch in s:
        o = ord(ch)
        if o > 0xFFFF:
            o -= 0x10000
            units += [0xD800 + (o >> 10), 0xDC00 + (o & 0x3FF)]
        else:
            units.append(o)
    h1, h2 = 0xDEADBEEF, 0x41C6CE57
    for c in units:
        h1 = imul(h1 ^ c, 2654435761)
        h2 = imul(h2 ^ c, 1597334677)
    h1 = imul(h1 ^ (h1 >> 16), 2246822507)
    h1 = (h1 ^ imul(h2 ^ (h2 >> 13), 3266489909)) & M
    h2 = imul(h2 ^ (h2 >> 16), 2246822507)
    h2 = (h2 ^ imul(h1 ^ (h1 >> 13), 3266489909)) & M
    n = 4294967296 * (2097151 & h2) + (h1 & M)
    d = "0123456789abcdefghijklmnopqrstuvwxyz"
    out = ""
    while n:
        out = d[n % 36] + out
        n //= 36
    return out or "0"


def load(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def dump(p, o):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(o, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")


def strings(v):
    if isinstance(v, str):
        yield v
    elif isinstance(v, list):
        for x in v:
            yield from strings(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("edits")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    spec = load(a.edits)
    tr = spec["tr"]
    docs, errs, applied = {}, [], []
    for e in spec["edits"]:
        cid = e["id"]
        if cid not in docs:
            docs[cid] = load(os.path.join(DATA, cid + ".json"))
        node = docs[cid]
        for k in e["path"][:-1]:
            node = node[k]
        last = e["path"][-1]
        if e.get("append"):
            node[last].append(e["new"])
        else:
            if node[last] != e["old"]:
                errs.append("%s %s: 현재 값이 old 와 다름\n  현재: %r" % (cid, e["path"], node[last]))
                continue
            node[last] = e["new"]
        for s in strings(e["new"]):
            if any("가" <= c <= "힣" for c in s) and s not in tr:
                errs.append("%s %s: 번역 없음: %s" % (cid, e["path"], s[:40]))
        applied.append((cid, e["path"]))
    if errs:
        print("중단 (아무것도 쓰지 않음):")
        for x in errs:
            print(" -", x)
        sys.exit(1)
    dicts = {l: load(os.path.join(DATA, "i18n.%s.json" % l)) for l in ("en", "zh")}
    added = 0
    for ko, t in tr.items():
        k = h53(ko)
        for l in ("en", "zh"):
            if dicts[l].get(k) != t[l]:
                dicts[l][k] = t[l]
                added += 1
    print("수정 %d건, 사전 항목 %d개 추가/갱신" % (len(applied), added))
    if a.dry_run:
        print("(dry-run: 파일을 쓰지 않았습니다)")
        return
    for cid, d in docs.items():
        dump(os.path.join(DATA, cid + ".json"), d)
    for l, d in dicts.items():
        dump(os.path.join(DATA, "i18n.%s.json" % l), d)
    print("저장 완료:", ", ".join(sorted(docs)), "+ i18n.en/zh")


if __name__ == "__main__":
    main()
