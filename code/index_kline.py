#!/usr/bin/env python3
"""加權指數、櫃買指數的週K、月K：本週與本月K棒（開高低收、漲跌、收盤在區間的位置）與 5／10／20 週線、5／10／20 月線位置。
日線開高低收存在精簡歷史檔（每天只補當月），寫出 工作資料夾/kline.json。
用法：python3 index_kline.py 工作資料夾 歷史檔 [瀏覽器資料夾]"""
import sys, os, json, time, datetime, subprocess
W, CACHE = sys.argv[1], sys.argv[2]
LOCAL = sys.argv[3] if len(sys.argv) > 3 else None
END = json.load(open(f"{W}/shell_result.json"))["end"]
end = datetime.date(int(END[:4]), int(END[4:6]), int(END[6:]))
MONTHS_KEEP = 26
C = json.load(open(CACHE)) if os.path.exists(CACHE) else {"taiex": {}, "otc": {}}

def num(s):
    try: return float(str(s).replace(",", "").strip())
    except Exception: return None
def curl(url):
    for i in range(3):
        r = subprocess.run(["curl", "-s", "-m", "40", url], capture_output=True, text=True)
        try: return json.loads(r.stdout)
        except Exception: time.sleep(10 * (i + 1))
    return None
def ad(s):  # 民國或西元 日期字串 → YYYYMMDD
    p = s.replace("-", "/").split("/")
    y = int(p[0]); y = y + 1911 if y < 1911 else y
    return f"{y}{int(p[1]):02d}{int(p[2]):02d}"

months = []; m = end.replace(day=1)
for i in range(MONTHS_KEEP):
    months.append(m); m = (m - datetime.timedelta(days=1)).replace(day=1)
months.reverse()
have = lambda k, m: any(d.startswith(f"{m:%Y%m}") for d in C[k])

for m in months:
    cur = (m.year, m.month) == (end.year, end.month)
    # 加權指數：瀏覽器檔 → 主網站 → 公開資料平台（只有當月）
    if cur or not have("taiex", m):
        rows = None
        fn = f"{LOCAL}/IDX_{m:%Y%m}.json" if LOCAL else None
        if fn and os.path.exists(fn): rows = json.load(open(fn)).get("data")
        if not rows:
            j = curl(f"https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST?date={m:%Y%m}01&response=json")
            if j and j.get("stat") == "OK": rows = j["data"]
        if not rows and cur:
            j = curl("https://openapi.twse.com.tw/v1/indicesReport/MI_5MINS_HIST") or []
            rows = [[x["Date"][:3] + "/" + x["Date"][3:5] + "/" + x["Date"][5:], x["OpeningIndex"], x["HighestIndex"], x["LowestIndex"], x["ClosingIndex"]] for x in j]
        for r in rows or []:
            C["taiex"][ad(r[0])] = [num(r[1]), num(r[2]), num(r[3]), num(r[4])]
        if not cur: time.sleep(3)
    # 櫃買指數
    if cur or not have("otc", m):
        j = curl(f"https://www.tpex.org.tw/www/zh-tw/indexInfo/inx?date={m:%Y}%2F{m:%m}%2F01&response=json")
        for r in ((j or {}).get("tables") or [{}])[0].get("data", []):
            C["otc"][ad(r[0])] = [num(r[1]), num(r[2]), num(r[3]), num(r[4])]
        time.sleep(1)

lo = f"{months[0]:%Y%m}01"
for k in ("taiex", "otc"):
    C[k] = {d: v for d, v in sorted(C[k].items()) if lo <= d <= END and None not in v}
json.dump(C, open(CACHE, "w"), separators=(",", ":"))
for k, nm in (("taiex", "加權指數"), ("otc", "櫃買指數")):
    if END not in C[k]: sys.exit(f"FAIL {nm}本日開高低收未取得")

def bars(daily, key):
    out = []
    for d, (o, h, l, c) in daily:
        dt = datetime.date(int(d[:4]), int(d[4:6]), int(d[6:]))
        k = key(dt)
        if out and out[-1]["k"] == k:
            b = out[-1]; b["h"] = max(b["h"], h); b["l"] = min(b["l"], l); b["c"] = c; b["to"] = d
        else:
            out.append({"k": k, "o": o, "h": h, "l": l, "c": c, "from": d, "to": d})
    return out

def summary(bs, label):
    b = bs[-1]; prev = bs[-2]["c"] if len(bs) > 1 else None
    rng = b["h"] - b["l"]
    res = {"o": b["o"], "h": b["h"], "l": b["l"], "c": b["c"], "from": b["from"], "to": b["to"],
           "prev": prev, "chg": None if prev is None else round(b["c"] - prev, 2),
           "pct": None if prev is None else round((b["c"] - prev) / prev * 100, 2),
           "pos": None if rng <= 0 else round((b["c"] - b["l"]) / rng * 100, 1), "ma": {}}
    cs = [x["c"] for x in bs]
    for n in (5, 10, 20):
        if len(cs) < n: res["ma"][str(n)] = None; continue
        ma = sum(cs[-n:]) / n
        res["ma"][str(n)] = {"ma": round(ma, 2), "dev": round((b["c"] - ma) / ma * 100, 2), "above": b["c"] > ma + 1e-9 * abs(ma)}
    return res

out = {}
for k in ("taiex", "otc"):
    daily = sorted(C[k].items())
    wk = bars(daily, lambda d: tuple(d.isocalendar())[:2])
    mo = bars(daily, lambda d: (d.year, d.month))
    out[k] = {"week": summary(wk, "週"), "month": summary(mo, "月"), "nweeks": len(wk), "nmonths": len(mo), "first": daily[0][0]}
json.dump(out, open(f"{W}/kline.json", "w"), ensure_ascii=False)
print("K線", {k: (v["week"]["c"], v["week"]["pos"], v["month"]["pos"], v["nmonths"]) for k, v in out.items()})
