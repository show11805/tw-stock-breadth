#!/usr/bin/env python3
"""一次性：用已下載的證交所每日收盤行情（raw/twse/*.json）與三大法人（t86）建立初始快取。"""
import sys, json, glob, os, re, gzip, base64
SRC, T86DIR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
PAT = re.compile(r"^[1-9]\d{3}$")
def num(s):
    try: return float(str(s).replace(",", "").strip())
    except Exception: return None
C = {"days": {}, "taiex": {}, "nm": {}, "vol": {}, "t86": {}}
for fn in sorted(glob.glob(f"{SRC}/*.json")):
    d = os.path.basename(fn)[:8]
    try: j = json.load(open(fn))
    except Exception: continue
    if j.get("stat") != "OK": continue
    px = {}
    for t in j.get("tables", []):
        tt = t.get("title") or ""
        if "每日收盤行情" in tt:
            for r in t["data"]:
                c = r[0].strip()
                if PAT.match(c):
                    px[c] = [num(r[8]), num(r[4]) or 0]; C["nm"][c] = r[1].strip()
                    if c == "2330": C["vol"][d] = num(r[2])
        if "價格指數(臺灣證券交易所)" in tt:
            for r in t["data"]:
                if r[0].strip() == "發行量加權股價指數": C["taiex"][d] = num(r[1])
    if px: C["days"][d] = px
t86 = {}
for fn in sorted(glob.glob(f"{T86DIR}/t86_*.json")) + [f"{T86DIR}/t86.json"]:
    j = json.load(open(fn)); d = j.get("date")
    if j.get("stat") != "OK" or d not in C["days"]: continue
    t86[d] = {r[0].strip(): [num(r[4]) + num(r[7]), num(r[10]), num(r[11]), num(r[18])] for r in j["data"] if PAT.match(r[0].strip())}
t86 = {d: t86[d] for d in sorted(t86)[-6:]}
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cache_io
keys = cache_io.save(OUT, C["days"], C["taiex"], C["nm"], C["vol"], t86)
print("快取", len(keys), "日", keys[0], "→", keys[-1], "t86", sorted(t86), "大小", os.path.getsize(OUT))
