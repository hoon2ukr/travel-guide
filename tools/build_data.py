#!/usr/bin/env python3
"""라이브 index.html 의 인라인 데이터(DATA, I18N, I18N_ZH)에서 지연 로드용 JSON 을 다시 만든다.

배경
  - 홈 index.html 은 DATA(여행지 89곳 본문)와 번역 사전을 필요할 때만 fetch 한다.
  - 기준(source of truth)은 '라이브 인라인 데이터'다. 오래된 JSON 을 되살리지 않는다.

사용
  python tools/build_data.py --rev c7a4776          # 해당 커밋의 index.html 을 기준으로 data/ 생성
  python tools/build_data.py --file path/to/index.html
  python tools/build_data.py --rev c7a4776 --verify # 생성 후 왕복 검증만 다시 실행

출력
  data/<id>.json                89개, 챕터 본문
  data/i18n.en.json, data/i18n.zh.json
      라이브 사전 전체에서 '현재 index.html 에 인라인으로 남긴 키'를 뺀 나머지.
      (홈 첫 화면 문구는 인라인, 나머지는 언어를 고를 때 fetch)

왕복 검증
  JSON 을 다시 합쳤을 때 라이브 인라인 데이터와 키·값이 하나도 다르지 않아야 한다.
  하나라도 다르면 종료 코드 1.
"""
import argparse, json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_text(args):
    if args.file:
        with open(args.file, encoding="utf-8") as f:
            return f.read()
    out = subprocess.run(["git", "-C", ROOT, "show", "%s:index.html" % args.rev],
                         capture_output=True, check=True).stdout
    return out.decode("utf-8")


def var_json(text, name):
    """'var NAME=<json>;' 한 줄을 파싱한다. 줄 머리에 있는 선언만 본다."""
    pre = "var %s=" % name
    for line in text.split("\n"):
        if line.startswith(pre):
            return json.loads(line[len(pre):].rstrip().rstrip("\r").rstrip(";"))
    raise SystemExit("변수를 찾지 못했습니다: %s" % name)


def dump(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--rev", help="라이브 데이터를 가진 git 리비전(예: c7a4776)")
    g.add_argument("--file", help="라이브 데이터를 가진 index.html 경로")
    ap.add_argument("--out", default=os.path.join(ROOT, "data"))
    ap.add_argument("--current", default=os.path.join(ROOT, "index.html"),
                    help="인라인으로 남는 사전 키를 알아낼 현재 index.html")
    ap.add_argument("--verify", action="store_true", help="쓰기 없이 검증만")
    args = ap.parse_args()

    live = read_text(args)
    DATA = var_json(live, "DATA")
    if not DATA:
        raise SystemExit("기준 index.html 에 DATA 가 비어 있습니다(이미 분리된 파일?). 분리 전 리비전을 지정하세요.")
    with open(args.current, encoding="utf-8") as f:
        cur = f.read()
    dicts = {}
    for lang, var in (("en", "I18N"), ("zh", "I18N_ZH")):
        full = var_json(live, var)
        inline = var_json(cur, var)
        # 현재 파일에 인라인으로 남은 키는 값이 라이브와 같아야 한다
        for k, v in inline.items():
            if full.get(k) != v:
                raise SystemExit("[%s] 인라인 키 %s 가 라이브와 다릅니다" % (lang, k))
        dicts[lang] = (full, inline)

    if not args.verify:
        for d in DATA:
            dump(os.path.join(args.out, d["id"] + ".json"), d)
        for lang, (full, inline) in dicts.items():
            rest = {k: v for k, v in full.items() if k not in inline}
            dump(os.path.join(args.out, "i18n.%s.json" % lang), rest)

    # ---- 왕복 검증 ----
    bad = []
    for d in DATA:
        p = os.path.join(args.out, d["id"] + ".json")
        if not os.path.exists(p) or load(p) != d:
            bad.append(d["id"])
    for lang, (full, inline) in dicts.items():
        p = os.path.join(args.out, "i18n.%s.json" % lang)
        merged = dict(inline)
        merged.update(load(p) if os.path.exists(p) else {})
        if merged != full:
            bad.append("i18n." + lang)
    n_files = len([f for f in os.listdir(args.out) if f.endswith(".json")]) if os.path.isdir(args.out) else 0
    print("DATA %d곳, 사전 en %d키 / zh %d키 (인라인 %d키 제외하고 JSON 으로 분리)" % (
        len(DATA), len(dicts["en"][0]), len(dicts["zh"][0]), len(dicts["en"][1])))
    print("data/ 안 JSON %d개" % n_files)
    if bad:
        print("왕복 검증 실패:", bad[:10])
        sys.exit(1)
    print("왕복 검증 통과: 인라인 + JSON == 라이브 (89곳·사전 2개, 글자 단위 동일)")


if __name__ == "__main__":
    main()
