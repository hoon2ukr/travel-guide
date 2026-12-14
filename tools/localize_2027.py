#!/usr/bin/env python3
"""2027 edition rename helper: h53 hash (same as index.html h53) + report/verify."""
import json, re, os, sys

M32 = 0xFFFFFFFF


def h53(s):
    def imul(a, b):
        return (a * b) & M32
    h1 = 0xdeadbeef
    h2 = 0x41c6ce57
    for ch in s:
        c = ord(ch)
        h1 = imul(h1 ^ c, 2654435761)
        h2 = imul(h2 ^ c, 1597334677)
    h1 = imul(h1 ^ (h1 >> 16), 2246822507)
    h1 ^= imul(h2 ^ (h2 >> 13), 3266489909)
    h1 &= M32
    h2 = imul(h2 ^ (h2 >> 16), 2246822507)
    h2 ^= imul(h1 ^ (h1 >> 13), 3266489909)
    h2 &= M32
    n = (2097151 & h2) * 4294967296 + (h1 & M32)
    d = '0123456789abcdefghijklmnopqrstuvwxyz'
    if n == 0:
        return '0'
    out = ''
    while n:
        n, r = divmod(n, 36)
        out = d[r] + out
    return out


if __name__ == '__main__':
    print(h53('세계 여행 백서 2026'), h53('세계 여행 백서 2027년판'))
    print(h53('여행 백서 · 세계 여행 백서 2026'), h53('여행 백서 · 세계 여행 백서 2027년판'))
