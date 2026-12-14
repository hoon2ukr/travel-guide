#!/usr/bin/env python3
"""Rename the guide brand to the 2027 edition across the static site.

Only the four exact brand strings are rewritten; plain years inside facts,
dates, URLs (Gumroad `-2026` slugs, blog `/2026/12/` paths) and the
`trip-lang-2026` localStorage key are left untouched.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from localize_2027 import h53  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

BRAND = [
    ('세계 여행 백서 2026', '세계 여행 백서 2027년판'),
    ('2026 세계 여행 백서', '2027년판 세계 여행 백서'),
    ('World Travel Guide 2026', 'World Travel Guide 2027 Edition'),
    ('2026世界旅行指南', '2027世界旅行指南'),
]

# index.html runtime strings that already said 2027 but without the edition word.
EXTRA = [
    ("'World Travel Guide 2027 · 89 Destinations from Korea and Kuala Lumpur'",
     "'World Travel Guide 2027 Edition · 89 Destinations from Korea and Kuala Lumpur'"),
    ("T(cv.ko)+' Travel Guide · World Travel Guide 2027'",
     "T(cv.ko)+' Travel Guide · World Travel Guide 2027 Edition'"),
]

DICT_EN = {
    h53('세계 여행 백서 2027년판'): 'World Travel Guide 2027 Edition',
    h53('여행 백서 · 세계 여행 백서 2027년판'): 'Travel Guide · World Travel Guide 2027 Edition',
}
DICT_ZH = {
    h53('세계 여행 백서 2027년판'): '2027世界旅行指南',
    h53('여행 백서 · 세계 여행 백서 2027년판'): '旅行指南 · 2027世界旅行指南',
}

TEXT_EXT = ('.html', '.json', '.txt')


def walk():
    for base, dirs, files in os.walk(ROOT):
        if '/.git' in base or base.endswith('/.git'):
            continue
        for f in files:
            if f.endswith(TEXT_EXT):
                yield os.path.join(base, f)


def main(apply):
    changed = 0
    counts = {k: 0 for k, _ in BRAND}
    for path in walk():
        if os.path.getsize(path) > 12_000_000:
            continue
        try:
            s = open(path, encoding='utf-8').read()
        except UnicodeDecodeError:
            continue
        orig = s
        for old, new in BRAND:
            n = s.count(old)
            if n:
                counts[old] += n
                s = s.replace(old, new)
        rel = os.path.relpath(path, ROOT)
        if rel == 'index.html':
            for old, new in EXTRA:
                if old in s:
                    s = s.replace(old, new)
        if s != orig:
            changed += 1
            if apply:
                open(path, 'w', encoding='utf-8').write(s)
    print('brand occurrences replaced:', counts)
    print('files changed:', changed)
    return counts


def add_dict_entries(apply):
    targets = [
        ('data/i18n.en.json', DICT_EN),
        ('data/i18n.zh.json', DICT_ZH),
    ]
    for rel, entries in targets:
        p = os.path.join(ROOT, rel)
        s = open(p, encoding='utf-8').read()
        add = ','.join(json.dumps(k) + ':' + json.dumps(v, ensure_ascii=False)
                       for k, v in entries.items())
        if all(json.dumps(k) in s for k in entries):
            print(rel, 'already has entries')
            continue
        assert s.lstrip().startswith('{')
        i = s.index('{') + 1
        s = s[:i] + add + ',' + s[i:]
        if apply:
            open(p, 'w', encoding='utf-8').write(s)
        print(rel, 'added', len(entries), 'entries')

    p = os.path.join(ROOT, 'index.html')
    s = open(p, encoding='utf-8').read()
    for var, entries in (('var I18N=', DICT_EN), ('var I18N_ZH=', DICT_ZH)):
        i = s.index(var) + len(var)
        assert s[i] == '{'
        if all(json.dumps(k) in s[i:i + 200] for k in entries):
            continue
        add = ','.join(json.dumps(k) + ':' + json.dumps(v, ensure_ascii=False)
                       for k, v in entries.items())
        s = s[:i + 1] + add + ',' + s[i + 1:]
        print('index.html inline dict updated for', var)
    if apply:
        open(p, 'w', encoding='utf-8').write(s)


if __name__ == '__main__':
    apply = '--apply' in sys.argv
    main(apply)
    add_dict_entries(apply)
    print('applied' if apply else 'dry run only')
