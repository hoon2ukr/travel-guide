#!/usr/bin/env python3
"""LAX·NYC·FRA 출발지 데이터(89개 여행지 × 3곳)를 CSV에서 만들어 사이트에 반영한다.

  python3 -I tools/add_origins_lax_nyc_fra.py            # 바뀔 내용만 확인(쓰기 없음)
  python3 -I tools/add_origins_lax_nyc_fra.py --apply    # 실제로 쓰기

입력  tools/data/origin-flights-2026-12-12.csv  (세훈님이 보내 준 356행 조사 CSV)
      index.html (COVER·KUL, var ORGMORE 자리)
      data/i18n.en.json, data/i18n.zh.json (한국어 문구 해시 -> 번역)
      destinations/<id>/index.html (89장 정적 사본 — 출발지 3곳 추가)

바꾸는 것
  1. index.html 의 `var ORGMORE={"LAX":{...},"NYC":{...},"FRA":{...}};` 줄을 CSV로 다시 만든다.
     기존 COVER(인천)·KUL 객체는 건드리지 않는다.
  2. 새로 만든 한국어 문구마다 en/zh 번역을 사전에 추가한다(해시 키 h53, 이미 있는 키는 덮어쓰지 않음).
  3. 정적 사본 89장의 한눈에 보기(<dl class="f">)에 LAX·NYC·FRA 출발 줄을 넣고,
     설명·푸터의 출발지 문구를 다섯 곳으로 맞춘다.

원칙: CSV에 없는 사실을 만들지 않는다. 소요시간은 CSV의 최단 총소요(없으면 보통 총소요)를 쓰고,
      항공 요금은 이 조사에 없으므로 "요금 자료 없음"으로 적는다.
"""
import argparse
import csv
import html
import json
import os
import re
import sys
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))).replace("\\", "/")
CSV_PATH = ROOT + "/tools/data/origin-flights-2026-12-12.csv"
NEW_ORIGINS = ["LAX", "NYC", "FRA"]

ORIGIN_NAMES = {
    "LAX": ("로스앤젤레스", "Los Angeles", "洛杉矶"),
    "NYC": ("뉴욕", "New York", "纽约"),
    "FRA": ("프랑크푸르트", "Frankfurt", "法兰克福"),
}

CONF_LABEL = {
    "hi": ("신뢰도 높음", "High confidence", "可信度高"),
    "md": ("신뢰도 보통", "Medium confidence", "可信度中"),
    "lo": ("신뢰도 낮음", "Low confidence", "可信度低"),
}

# 사이트 UI 에서 새로 쓰는 라벨(사전에 없으면 추가)
EXTRA_LABELS = [
    ("프랑크푸르트", "Frankfurt", "法兰克福"),
    ("같은 도시", "Same city", "同城"),
    ("LAX 출발", "Departing LAX", "LAX 出发"),
    ("NYC 출발", "Departing NYC", "NYC 出发"),
    ("FRA 출발", "Departing FRA", "FRA 出发"),
    ("신뢰도 높음", "High confidence", "可信度高"),
    ("신뢰도 보통", "Medium confidence", "可信度中"),
    ("신뢰도 낮음", "Low confidence", "可信度低"),
]


# ---------------------------------------------------------------- h53 (index.html 과 같은 해시)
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


# ---------------------------------------------------------------- 번역 등록
class Tr:
    """ko 문구 -> (en, zh) 모음. 같은 ko 는 한 번만 등록한다."""

    def __init__(self):
        self.m = {}

    def add(self, ko, en, zh):
        old = self.m.get(ko)
        if old is None:
            self.m[ko] = (en, zh)
        elif old != (en, zh):
            raise SystemExit("translation conflict for %r: %r vs %r" % (ko, old, (en, zh)))
        return ko


# ---------------------------------------------------------------- 시간 도우미
def parse_min(s):
    s = (s or "").strip()
    if not s:
        return None
    m = re.fullmatch(r"(\d+)h(\d{2})m", s)
    if not m:
        raise SystemExit("bad duration %r" % s)
    return int(m.group(1)) * 60 + int(m.group(2))


def parse_int(s):
    s = (s or "").strip()
    return int(s) if s else None


def dur(m):
    h, mm = divmod(int(m), 60)
    if h and mm:
        return "%d시간 %d분" % (h, mm), "%d h %d min" % (h, mm), "%d小时%d分钟" % (h, mm)
    if h:
        return "%d시간" % h, "%d h" % h, "%d小时" % h
    return "%d분" % mm, "%d min" % mm, "%d分钟" % mm


def clean_stop(s):
    """'HND(도쿄 하네다)' -> 'HND', 'KUL(쿠알라룸푸르)' -> 'KUL', 'ICN(추정, ...)' -> 'ICN'."""
    s = (s or "").strip()
    if not s:
        return None
    m = re.match(r"([A-Z]{3}(?:/[A-Z]{3})*)", s)
    return m.group(1) if m else None


def host_of(u):
    u = (u or "").strip()
    if not u:
        return ""
    try:
        return urlparse(u).netloc.replace("www.", "")
    except Exception:
        return ""


def add_range(tr, prefix_ko, prefix_en, prefix_zh, lo, hi):
    """'직항 약 3h~4h' 같은 범위 문구를 등록."""
    kl, el, zl = dur(lo)
    if lo == hi:
        return tr.add(prefix_ko + " " + kl, prefix_en + " " + el, prefix_zh + zl)
    kh, eh, zh_ = dur(hi)
    return tr.add(prefix_ko + " " + kl + "~" + kh, prefix_en + " " + el + "–" + eh, prefix_zh + zl + "～" + zh_)


def time_cell(tr, zmin, ztyp):
    if zmin is not None and ztyp is not None:
        if zmin == ztyp:
            k, e, z = dur(zmin)
            return tr.add("약 %s(최단·보통 동일)" % k, "About %s (fastest and typical the same)" % e, "约%s（最快与一般相同）" % z)
        k1, e1, z1 = dur(zmin)
        k2, e2, z2 = dur(ztyp)
        return tr.add("최단 약 %s · 보통 약 %s" % (k1, k2), "Fastest about %s · Typical about %s" % (e1, e2), "最快约%s · 一般约%s" % (z1, z2))
    if zmin is not None:
        k1, e1, z1 = dur(zmin)
        return tr.add("최단 약 %s · 보통 확인 못함" % k1, "Fastest about %s · typical not verified" % e1, "最快约%s · 一般时长未核实" % z1)
    if ztyp is not None:
        k2, e2, z2 = dur(ztyp)
        return tr.add("보통 약 %s · 최단 확인 못함" % k2, "Typical about %s · fastest not verified" % e2, "一般约%s · 最快时长未核实" % z2)
    return tr.add("확인 못함", "Not verified", "未核实")


def memo_cell(tr, airlines, host, conf):
    parts = []
    if airlines:
        parts.append(("항공사: " + airlines, "Airlines: " + airlines, "航空公司：" + airlines))
    else:
        parts.append(("항공사 정보 없음", "No airline listed", "未标注航空公司"))
    if host:
        parts.append(("출처: " + host, "Source: " + host, "来源：" + host))
    parts.append(CONF_LABEL[conf])
    return tr.add(" · ".join(p[0] for p in parts), " · ".join(p[1] for p in parts), " · ".join(p[2] for p in parts))


# ---------------------------------------------------------------- 항목 만들기
def build_entry(row, cover, idx, tr):
    o = row["출발지"]
    cid = row["여행지ID"]
    ok, oe, oz = ORIGIN_NAMES[o]
    route = row["노선유형"].strip()
    direct_flag = row["직항여부"].strip() == "True"
    dz = parse_min(row["직항 소요"])
    zmin = parse_min(row["최단 총소요"])
    ztyp = parse_min(row["보통 총소요"])
    last = parse_int(row["마지막 구간(분,합산제외)"])
    stop = clean_stop(row["최단 경유지"])
    airlines = row["항공사"].strip()
    conf = {"high": "hi", "med": "md", "low": "lo"}.get(row["신뢰도"].strip(), "md")
    host = host_of(row["출처"])
    note_src = row["비고"]
    code = cover["code"]
    samecity = "같은 도시" in note_src
    no_airport = code == "KTX"  # 강릉은 공항 코드가 아니라 KTX
    us_domestic = route == "domestic_or_ground" and o in ("NYC", "LAX") and cid != "gangneung"
    ground_mentioned = bool(last) or bool(re.search(r"합산하지|합산 안 함|미합산|합산 아님|합산 안함|지상이동|지상 이동|육로", note_src))

    no_price = tr.add(
        "요금 자료 없음(이 조사는 소요시간·직항 여부·항공사만 확인)",
        "No fare data (this survey covers flight time, nonstop status and airlines only)",
        "暂无票价资料（本次调查仅确认飞行时间、直飞情况与航空公司）",
    )

    # ---- 1) 출발지와 같은 도시 (newyork NYC, la LAX)
    if samecity:
        fly = tr.add("출발지와 같은 도시 · 공항 이동 없음", "Same city as your departure · no airport transfer", "与出发地同城 · 无需机场移动")
        r0 = [
            tr.add("같은 도시", "Same city", "同城"),
            tr.add("해당 없음", "Not applicable", "不适用"),
            tr.add("이동 없음", "No transfer", "无需移动"),
            tr.add("출발지와 도착지가 같아 항공편 정보가 없습니다", "Departure and destination are the same city, so there is no flight", "出发地与目的地为同一城市，无航班信息"),
        ]
        n0 = tr.add(
            "출발지와 도착지가 같은 도시라 항공편 정보가 없습니다. 시내 이동과 일정은 인천 출발 기준 안내를 참고하세요.",
            "Departure and destination are the same city, so there is no flight information. For local transport and itineraries, see the Incheon-based guide below.",
            "出发地与目的地为同一城市，因此没有航班信息。市内交通与行程请参考下方以仁川出发为准的指南。",
        )
        return {"direct": False, "flyH": 0.5, "code": code, "fly": fly, "airlines": "", "routes": [r0], "notes": [n0], "conf": "md", "samecity": True}

    # ---- 2) 공항이 없는 곳 (강릉 FRA)
    if no_airport:
        if route == "n/a":
            kr = idx.get(("seoul", "FRA"))
            ksh, esh, zsh = dur(parse_min(kr["보통 총소요"]))  # 11h39m
            flight_m = parse_min(kr["보통 총소요"])
            fly = tr.add(
                "공항 없음 — 인천(ICN) 직항 약 %s + 지상 이동 별도" % ksh,
                "No airport — nonstop to Incheon (ICN) about %s + ground transfer not included" % esh,
                "无机场 — 直飞仁川（ICN）约%s + 地面交通另计" % zsh,
            )
            r1 = [
                tr.add("프랑크푸르트(FRA)→인천(ICN) 직항", "Frankfurt (FRA) → Incheon (ICN) nonstop", "法兰克福（FRA）→仁川（ICN）直飞"),
                no_price,
                tr.add("약 %s(평균)" % ksh, "About %s (average)" % esh, "约%s（平均）" % zsh),
                memo_cell(tr, kr["항공사"], host_of(kr["출처"]), "hi"),
            ]
            r2 = [
                tr.add("인천공항→강릉 지상 이동(AREX+KTX)", "Incheon Airport → Gangneung by ground (AREX + KTX)", "仁川机场→江陵地面交通（AREX+KTX）"),
                no_price,
                tr.add("약 3시간 27분~3시간 43분(Rome2rio)", "About 3 h 27 min–3 h 43 min (Rome2rio)", "约3小时27分～3小时43分（Rome2rio）"),
                tr.add("KTX만 약 2시간 40분 · 총 소요시간에 합산 안 함", "KTX alone about 2 h 40 min · not included in the total flight time", "仅KTX约2小时40分 · 不计入总时长"),
            ]
            notes = [
                tr.add(
                    "강릉에는 공항이 없어 인천공항(ICN)을 거쳐 지상으로 이동합니다. 위 정보는 프랑크푸르트→인천 항공편 기준이며 지상 이동은 합산하지 않았습니다.",
                    "Gangneung has no airport, so you travel via Incheon Airport (ICN) and continue by ground. The figure above is for the Frankfurt–Incheon flight; the ground transfer is not included.",
                    "江陵没有机场，需经仁川机场（ICN）再转地面交通。以上为法兰克福→仁川航班信息，不含地面交通时间。",
                ),
                tr.add(
                    "입국·비자 조건은 인천 출발 기준 안내와 같습니다(한국 여권). 예약 전 항공사 화면에서 편명·시각·터미널을 다시 확인하세요.",
                    "Entry and visa rules are the same as in the Incheon-based guide (Korean passport). Re-check flight numbers, times and terminals on the airline site before booking.",
                    "入境与签证规定与仁川出发指南相同（韩国护照）。预订前请在航空公司页面再次确认航班号、时刻与航站楼。",
                ),
            ]
            return {"direct": False, "flyH": round(flight_m / 60, 2), "code": code, "fly": fly, "airlines": "", "routes": [r1, r2], "notes": notes, "conf": conf}
        # 강릉 NYC/LAX: 인천(ICN)까지 직항 + 지상 이동
        base = zmin if zmin is not None else (dz if dz is not None else ztyp)
        typ = ztyp if ztyp is not None else base
        lo, hi = min(base, typ), max(base, typ)
        kl, el, zl = dur(lo)
        kh, eh, zh_ = dur(hi)
        if lo == hi:
            fly = tr.add(
                "인천(ICN) 직항 약 %s + 강릉까지 지상 이동 별도" % kl,
                "Nonstop to Incheon (ICN) about %s + ground transfer to Gangneung not included" % el,
                "直飞仁川（ICN）约%s + 前往江陵的地面交通另计" % zl,
            )
            r2time = tr.add("약 %s" % kl, "About %s" % el, "约%s" % zl)
        else:
            fly = tr.add(
                "인천(ICN) 직항 약 %s~%s + 강릉까지 지상 이동 별도" % (kl, kh),
                "Nonstop to Incheon (ICN) about %s–%s + ground transfer to Gangneung not included" % (el, eh),
                "直飞仁川（ICN）约%s～%s + 前往江陵的地面交通另计" % (zl, zh_),
            )
            r2time = tr.add("최단 약 %s · 보통 약 %s" % (kl, kh), "Fastest about %s · Typical about %s" % (el, eh), "最快约%s · 一般约%s" % (zl, zh_))
        r1 = [
            tr.add("직항(인천 ICN)", "Nonstop (Incheon ICN)", "直飞（仁川 ICN）"),
            no_price,
            r2time,
            memo_cell(tr, airlines, host, conf),
        ]
        routes = [r1]
        notes = []
        if last:
            kmin, emin, zmin_t = dur(last)
            routes.append([
                tr.add("인천공항→강릉 지상 이동", "Incheon Airport → Gangneung by ground", "仁川机场→江陵地面交通"),
                no_price,
                tr.add("약 %s" % kmin, "About %s" % emin, "约%s" % zmin_t),
                tr.add("총 소요시간에 합산하지 않은 별도 이동", "Separate transfer not included in the total flight time", "不计入总时长的单独移动"),
            ])
            notes.append(tr.add(
                "공항에서 최종 목적지까지 별도 이동이 있습니다(약 %s). 총 소요시간에는 합산하지 않았습니다." % kmin,
                "There is a separate transfer from the airport to the final destination (about %s). It is not included in the total flight time." % emin,
                "从机场到最终目的地需另行移动（约%s），未计入总时长。" % zmin_t,
            ))
        else:
            notes.append(tr.add(
                "인천공항에서 강릉까지의 국내 이동 시간은 이번 조사에서 확인하지 못했습니다. 총 소요시간에는 합산하지 않았습니다.",
                "The domestic transfer time from Incheon Airport to Gangneung was not verified in this survey. It is not included in the total flight time.",
                "本次调查未能核实从仁川机场到江陵的国内交通时间，未计入总时长。",
            ))
        notes.append(tr.add(
            "입국·비자 조건은 인천 출발 기준 안내와 같습니다(한국 여권). 예약 전 항공사 화면에서 편명·시각·터미널을 다시 확인하세요.",
            "Entry and visa rules are the same as in the Incheon-based guide (Korean passport). Re-check flight numbers, times and terminals on the airline site before booking.",
            "入境与签证规定与仁川出发指南相同（韩国护照）。预订前请在航空公司页面再次确认航班号、时刻与航站楼。",
        ))
        return {"direct": True, "flyH": round(base / 60, 2), "code": code, "fly": fly, "airlines": airlines, "routes": routes, "notes": notes, "conf": conf}

    # ---- 3) 직항 (일반 / 미국 국내선 / FRA 국내선)
    if route == "direct" or (route == "domestic_or_ground" and direct_flag):
        base = zmin if zmin is not None else (dz if dz is not None else ztyp)
        typ = ztyp if ztyp is not None else (dz if dz is not None else base)
        lo, hi = min(base, typ), max(base, typ)
        if us_domestic:
            fly = add_range(tr, "미국 국내선 직항 약", "US domestic nonstop about", "美国国内直飞约", lo, hi)
            c0 = tr.add("미국 국내선 직항", "US domestic nonstop", "美国国内直飞")
            extra_note = tr.add(
                "미국 국내선 직항입니다. 한국 여권 소지자가 미국에 입국할 때의 조건(ESTA 등)은 인천 출발 기준 안내를 참고하세요.",
                "This is a US domestic nonstop. For US entry requirements for Korean passport holders (ESTA etc.), see the Incheon-based guide.",
                "这是美国国内直飞航班。韩国护照持有者入境美国的条件（ESTA等）请参考仁川出发指南。",
            )
        else:
            fly = add_range(tr, "직항 약", "Nonstop about", "直飞约", lo, hi)
            c0 = tr.add("직항", "Nonstop", "直飞")
            extra_note = None
        routes = [[c0, no_price, time_cell(tr, zmin, ztyp), memo_cell(tr, airlines, host, conf)]]
        notes = []
        if extra_note:
            notes.append(extra_note)
        elif lo != hi:
            k1, e1, z1 = dur(lo)
            k2, e2, z2 = dur(hi)
            notes.append(tr.add(
                "출처에 따라 소요시간이 약 %s~%s 사이로 다르게 표기됩니다." % (k1, k2),
                "Sources list the flight time differently, from about %s to %s." % (e1, e2),
                "不同来源标注的飞行时间约在%s～%s之间。" % (z1, z2),
            ))
        if ground_mentioned and not last:
            notes.append(tr.add(
                "대표 공항에서 목적지까지의 지상 이동 시간은 총 소요시간에 합산하지 않았습니다.",
                "The ground transfer time from the gateway airport to the destination is not included in the total flight time.",
                "从主要机场到目的地的地面交通时间未计入总时长。",
            ))
        if last:
            kmin, emin, zm = dur(last)
            routes.append([
                tr.add("공항→목적지(마지막 구간)", "Airport → destination (last leg)", "机场→目的地（最后一段）"),
                no_price,
                tr.add("약 %s" % kmin, "About %s" % emin, "约%s" % zm),
                tr.add("총 소요시간에 합산하지 않은 별도 이동", "Separate transfer not included in the total flight time", "不计入总时长的单独移动"),
            ])
            notes.append(tr.add(
                "공항에서 최종 목적지까지 별도 이동이 있습니다(약 %s). 총 소요시간에는 합산하지 않았습니다." % kmin,
                "There is a separate transfer from the airport to the final destination (about %s). It is not included in the total flight time." % emin,
                "从机场到最终目的地需另行移动（约%s），未计入总时长。" % zm,
            ))
        if conf == "lo":
            notes.append(tr.add(
                "출처가 적거나 서로 달라 신뢰도가 낮습니다. 예약 전에 다른 출처도 함께 확인하세요.",
                "Confidence is low because sources are few or disagree. Check other sources before booking.",
                "来源较少或相互不一致，可信度较低。预订前请参考其他来源确认。",
            ))
        notes.append(tr.add(
            "입국·비자 조건은 인천 출발 기준 안내와 같습니다(한국 여권). 예약 전 항공사 화면에서 편명·시각·터미널을 다시 확인하세요.",
            "Entry and visa rules are the same as in the Incheon-based guide (Korean passport). Re-check flight numbers, times and terminals on the airline site before booking.",
            "入境与签证规定与仁川出发指南相同（韩国护照）。预订前请在航空公司页面再次确认航班号、时刻与航站楼。",
        ))
        return {"direct": True, "flyH": round(base / 60, 2), "code": code, "fly": fly, "airlines": airlines, "routes": routes, "notes": notes, "conf": conf}

    # ---- 4) 경유 1회
    if route == "one_stop":
        missing = zmin is None and ztyp is None
        if missing:
            fly = tr.add("직항 없음 · 총 소요시간 확인 못함", "No nonstop · total time not verified", "无直飞 · 总时长未核实")
            flyH = None
        else:
            lo = zmin if zmin is not None else ztyp
            hi = ztyp if (zmin is not None and ztyp is not None) else lo
            lo, hi = min(lo, hi), max(lo, hi)
            if stop:
                fly = add_range(tr, "직항 없음, 경유 약", "No nonstop, about", "无直飞，转机约", lo, hi)
                # 경유지 꼬리 붙이기
                base_ko = fly
                en_old, zh_old = tr.m[base_ko]
                fly = tr.add(base_ko + " (%s 경유)" % stop, en_old + " (via %s)" % stop, zh_old + "（经%s）" % stop)
            else:
                fly = add_range(tr, "직항 없음, 경유 약", "No nonstop, about", "无直飞，转机约", lo, hi)
            flyH = round((zmin if zmin is not None else ztyp) / 60, 2)
        c0 = tr.add("경유 1회(%s 경유)" % stop, "1 stop (via %s)" % stop, "转机1次（经%s）" % stop) if stop else tr.add("경유 1회", "1 stop", "转机1次")
        routes = [[c0, no_price, time_cell(tr, zmin, ztyp), memo_cell(tr, airlines, host, conf)]]
        notes = []
        if missing:
            notes.append(tr.add(
                "신뢰할 수 있는 총 소요시간 출처를 찾지 못해 자료 없음으로 표시했습니다. 직항은 없습니다.",
                "No reliable source for the total travel time was found, so it is shown as no data. There are no nonstop flights.",
                "未找到可靠的总时长来源，因此显示为暂无资料。没有直飞航班。",
            ))
        elif stop:
            notes.append(tr.add(
                "최단 경로는 %s 경유입니다. 환승 대기 시간과 경유지 환승 규정은 항공권에 따라 다르니 예약 전에 확인하세요." % stop,
                "The fastest route connects via %s. Layover time and transit rules at the stop depend on your ticket, so check before booking." % stop,
                "最快路线经%s转机。转机等待时间与中转地规定因机票而异，预订前请确认。" % stop,
            ))
        else:
            notes.append(tr.add(
                "경유지가 출처에 표시되지 않았습니다. 예약 화면에서 경로와 환승 공항을 확인하세요.",
                "The stopover airport was not shown in the source. Check the route and transfer airport on the booking screen.",
                "来源未标注中转地。请在预订页面确认路线与转机机场。",
            ))
        if not missing and zmin is not None and ztyp is not None and zmin != ztyp:
            k1, e1, z1 = dur(min(zmin, ztyp))
            k2, e2, z2 = dur(max(zmin, ztyp))
            notes.append(tr.add(
                "출처에 따라 소요시간이 약 %s~%s 사이로 다르게 표기됩니다." % (k1, k2),
                "Sources list the travel time differently, from about %s to %s." % (e1, e2),
                "不同来源标注的总时长约在%s～%s之间。" % (z1, z2),
            ))
        if last:
            kmin, emin, zm = dur(last)
            routes.append([
                tr.add("공항→목적지(마지막 구간)", "Airport → destination (last leg)", "机场→目的地（最后一段）"),
                no_price,
                tr.add("약 %s" % kmin, "About %s" % emin, "约%s" % zm),
                tr.add("총 소요시간에 합산하지 않은 별도 이동", "Separate transfer not included in the total flight time", "不计入总时长的单独移动"),
            ])
            notes.append(tr.add(
                "공항에서 최종 목적지까지 별도 이동이 있습니다(약 %s). 총 소요시간에는 합산하지 않았습니다." % kmin,
                "There is a separate transfer from the airport to the final destination (about %s). It is not included in the total flight time." % emin,
                "从机场到最终目的地需另行移动（约%s），未计入总时长。" % zm,
            ))
        elif ground_mentioned:
            notes.append(tr.add(
                "대표 공항에서 목적지까지의 지상 이동 시간은 총 소요시간에 합산하지 않았습니다.",
                "The ground transfer time from the gateway airport to the destination is not included in the total flight time.",
                "从主要机场到目的地的地面交通时间未计入总时长。",
            ))
        if conf == "lo":
            notes.append(tr.add(
                "출처가 적거나 서로 달라 신뢰도가 낮습니다. 예약 전에 다른 출처도 함께 확인하세요.",
                "Confidence is low because sources are few or disagree. Check other sources before booking.",
                "来源较少或相互不一致，可信度较低。预订前请参考其他来源确认。",
            ))
        notes.append(tr.add(
            "입국·비자 조건은 인천 출발 기준 안내와 같습니다(한국 여권). 예약 전 항공사 화면에서 편명·시각·터미널을 다시 확인하세요.",
            "Entry and visa rules are the same as in the Incheon-based guide (Korean passport). Re-check flight numbers, times and terminals on the airline site before booking.",
            "入境与签证规定与仁川出发指南相同（韩国护照）。预订前请在航空公司页面再次确认航班号、时刻与航站楼。",
        ))
        e = {"direct": False, "flyH": flyH if flyH is not None else 99, "code": code, "fly": fly, "airlines": airlines, "routes": routes, "notes": notes, "conf": conf}
        if missing:
            e["missing"] = True
        return e

    raise SystemExit("unhandled row %s %s %s" % (cid, o, route))


# ---------------------------------------------------------------- index.html 의 변수 읽기
def inline_var(text_lines, name):
    for l in text_lines:
        if l.startswith("var %s=" % name):
            return json.loads(l[l.index("=") + 1:].rstrip().rstrip(";"))
    raise SystemExit("missing var " + name)


def build_all(tr):
    rows = list(csv.DictReader(open(CSV_PATH, encoding="utf-8-sig")))
    lines = open(ROOT + "/index.html", encoding="utf-8").read().split("\n")
    COVER = inline_var(lines, "COVER")
    cover_by_id = {c["id"]: c for c in COVER}
    idx = {(r["여행지ID"], r["출발지"]): r for r in rows}
    data = {}
    for o in NEW_ORIGINS:
        data[o] = {}
        for c in COVER:
            r = idx.get((c["id"], o))
            if r is None:
                raise SystemExit("CSV missing %s %s" % (c["id"], o))
            data[o][c["id"]] = build_entry(r, cover_by_id[c["id"]], idx, tr)
    return data, COVER, rows


# ---------------------------------------------------------------- 정적 사본 89장
STATIC_DESC = [
    ("data-ko", "인천·쿠알라룸푸르 출발 비행", "인천·쿠알라룸푸르·로스앤젤레스·뉴욕·프랑크푸르트 출발 비행"),
    ("data-en", "Flights from Incheon and Kuala Lumpur", "Flights from Incheon, Kuala Lumpur, Los Angeles, New York and Frankfurt"),
    ("data-zh", "仁川与吉隆坡出发的航班", "仁川、吉隆坡、洛杉矶、纽约与法兰克福出发的航班"),
    ("data-ko", "출발지(인천·쿠알라룸푸르) 전환", "출발지(인천·쿠알라룸푸르·로스앤젤레스·뉴욕·프랑크푸르트) 전환"),
    ("data-en", "origin switch (Incheon / Kuala Lumpur)", "origin switch (Incheon / Kuala Lumpur / Los Angeles / New York / Frankfurt)"),
    ("data-zh", "出发地切换（仁川/吉隆坡）", "出发地切换（仁川/吉隆坡/洛杉矶/纽约/法兰克福）"),
]

STATIC_HEAD = {
    "LAX": ("From Los Angeles (LAX)", "洛杉矶出发", "로스앤젤레스 출발"),
    "NYC": ("From New York (NYC)", "纽约出发", "뉴욕 출발"),
    "FRA": ("From Frankfurt (FRA)", "法兰克福出发", "프랑크푸르트 출발"),
}


def patch_static(idx_lines, data, en_dict, zh_dict, apply):
    COVER = inline_var(idx_lines, "COVER")
    changed = 0
    missing_tr = []
    for c in COVER:
        p = "%s/destinations/%s/index.html" % (ROOT, c["id"])
        s = open(p, encoding="utf-8").read()
        orig = s
        if "From Los Angeles (LAX)" not in s:
            m = re.search(r'(<dt><span data-en="From Kuala Lumpur \(KUL\)".*?</dd>)', s, re.S)
            if not m:
                raise SystemExit("KUL dt/dd not found in " + p)
            rows_html = ""
            for o in NEW_ORIGINS:
                e = data[o][c["id"]]
                ko = e["fly"]
                key = h53(ko)
                en = en_dict.get(key)
                zh = zh_dict.get(key)
                if en is None or zh is None:
                    missing_tr.append((c["id"], o, ko))
                    en = en or ko
                    zh = zh or ko
                de, dz, dk = STATIC_HEAD[o]
                rows_html += (
                    '<dt><span data-en="%s" data-zh="%s" data-ko="%s">%s</span></dt>'
                    '<dd><span data-en="%s" data-zh="%s" data-ko="%s">%s</span></dd>'
                    % (html.escape(de, quote=True), html.escape(dz, quote=True), html.escape(dk, quote=True), html.escape(de, quote=True),
                       html.escape(en, quote=True), html.escape(zh, quote=True), html.escape(ko, quote=True), html.escape(en, quote=True))
                )
            s = s[:m.end(1)] + rows_html + s[m.end(1):]
        for attr, old, new in STATIC_DESC:
            if old in s:
                s = s.replace(old, new)
        if s != orig:
            changed += 1
            if apply:
                open(p, "w", encoding="utf-8", newline="").write(s)
    return changed, missing_tr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--skip-static", action="store_true")
    args = ap.parse_args()

    tr = Tr()
    for ko, en, zh in EXTRA_LABELS:
        tr.add(ko, en, zh)
    data, COVER, rows = build_all(tr)

    en_path = ROOT + "/data/i18n.en.json"
    zh_path = ROOT + "/data/i18n.zh.json"
    EN = json.load(open(en_path, encoding="utf-8"))
    ZH = json.load(open(zh_path, encoding="utf-8"))

    conflicts = []
    add_en = add_zh = 0
    for ko, (en, zh) in tr.m.items():
        k = h53(ko)
        if k in EN:
            if EN[k] != en:
                conflicts.append(("en", ko, EN[k], en))
        else:
            EN[k] = en
            add_en += 1
        if k in ZH:
            if ZH[k] != zh:
                conflicts.append(("zh", ko, ZH[k], zh))
        else:
            ZH[k] = zh
            add_zh += 1

    # ---- index.html : ORGMORE 줄
    idx_path = ROOT + "/index.html"
    s = open(idx_path, encoding="utf-8").read()
    lines = s.split("\n")
    orgmore_json = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    new_line = "var ORGMORE=" + orgmore_json + ";"
    pos = None
    for i, l in enumerate(lines):
        if l.startswith("var ORGMORE="):
            pos = i
            break
    if pos is None:
        for i, l in enumerate(lines):
            if l.startswith("var KUL="):
                pos = i + 1
                break
        if pos is None:
            raise SystemExit("var KUL line not found")
        lines.insert(pos, new_line)
    else:
        lines[pos] = new_line
    s2 = "\n".join(lines)

    print("ORGMORE entries:", {o: len(data[o]) for o in NEW_ORIGINS}, "| json chars:", len(orgmore_json))
    print("dictionary additions: en +%d, zh +%d" % (add_en, add_zh))
    print("translation conflicts (existing kept):", len(conflicts))
    for c in conflicts[:20]:
        print("  ", c[0], repr(c[1][:40]), "| dict:", str(c[2])[:60], "| new:", str(c[3])[:60])

    st_changed, st_missing = patch_static(lines, data, EN, ZH, args.apply and not args.skip_static)
    print("static pages changed:", st_changed, "| missing translations:", len(st_missing))
    for x in st_missing[:10]:
        print("   missing:", x)

    if args.apply:
        open(idx_path, "w", encoding="utf-8", newline="").write(s2)
        json.dump(EN, open(en_path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        json.dump(ZH, open(zh_path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        print("written: index.html, data/i18n.en.json, data/i18n.zh.json, static pages")
    else:
        print("dry-run (use --apply to write)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
