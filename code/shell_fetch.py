#!/usr/bin/env python3
"""雲端可直接抓取的部分：櫃買（上櫃）歷史、櫃買指數、上市市值權重。
用法：python3 shell_fetch.py YYYYMMDD 工作資料夾
休市（櫃買當日無資料）時以結束碼 3 離開。"""
import sys, os, json, time, datetime, subprocess, re

END = sys.argv[1]
W = sys.argv[2]
os.makedirs(f"{W}/tpex", exist_ok=True)
PAT = re.compile(r"^[1-9]\d{3}$")
MAS = [5, 10, 20, 60, 120, 240]


def get(url, fn=None, tries=5):
    for i in range(tries):
        r = subprocess.run(["curl", "-s", "-m", "40", url], capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)
            if fn:
                json.dump(d, open(fn, "w"), ensure_ascii=False)
            return d
        except Exception:
            time.sleep(15 * (i + 1))
    raise SystemExit(f"無法取得 {url}")


def num(s):
    try:
        return float(str(s).replace(",", "").strip())
    except Exception:
        return None


def tpex_day(d):
    fn = f"{W}/tpex/{d:%Y%m%d}.json"
    if os.path.exists(fn):
        try:
            return json.load(open(fn))
        except Exception:
            pass
    url = f"https://www.tpex.org.tw/www/zh-tw/afterTrading/otc?date={d:%Y}%2F{d:%m}%2F{d:%d}&type=EW&response=json"
    j = get(url, fn)
    time.sleep(1.0)
    return j


end = datetime.date(int(END[:4]), int(END[4:6]), int(END[6:]))
# 1) 休市判斷：櫃買當日沒有收盤行情就視為休市
j = tpex_day(end)
if not (j.get("tables") and j["tables"][0].get("data")):
    os.remove(f"{W}/tpex/{end:%Y%m%d}.json")
    print("HOLIDAY")
    sys.exit(3)

# 2) 櫃買歷史（約 430 個日曆天）。環境變數 TPEXCACHE＝精簡歷史檔（.json.gz），有的日子直接讀，只抓缺的，結束時寫回。
import gzip
TC = os.environ.get("TPEXCACHE")
CC = {"days": {}, "closed": [], "names": {}}
if TC and os.path.exists(TC):
    CC = json.load(gzip.open(TC, "rt", encoding="utf-8"))
closed = set(CC["closed"])
days = []
d = end - datetime.timedelta(days=430)
while d <= end:
    ds = f"{d:%Y%m%d}"
    if d.weekday() < 5 and ds not in closed:
        if ds in CC["days"] and ds != END:
            px = {c: v[0] for c, v in CC["days"][ds].items()}; amt = {c: v[1] for c, v in CC["days"][ds].items()}
            days.append({"date": ds, "px": px, "amt": amt, "nm": CC["names"]})
        else:
            j = tpex_day(d)
            t = j.get("tables") or []
            if t and t[0].get("data"):
                px, amt, nm = {}, {}, {}
                for r in t[0]["data"]:
                    c = r[0].strip()
                    if PAT.match(c):
                        px[c] = num(r[2]); amt[c] = num(r[8]) or 0; nm[c] = r[1].strip()
                days.append({"date": ds, "px": px, "amt": amt, "nm": nm})
                CC["days"][ds] = {c: [px[c], amt[c]] for c in px}; CC["names"].update(nm)
            elif ds != END:
                closed.add(ds)
    d += datetime.timedelta(days=1)
for dd in days:
    if dd["nm"] is not CC["names"]:
        CC["names"].update(dd["nm"])
for dd in days:
    dd["nm"] = CC["names"] if dd["date"] != END else {**CC["names"], **dd["nm"]}
if TC:
    lo = f"{end - datetime.timedelta(days=440):%Y%m%d}"
    CC["days"] = {k: v for k, v in CC["days"].items() if k >= lo}
    CC["closed"] = sorted(x for x in closed if x >= lo)
    with gzip.open(TC, "wt", encoding="utf-8") as f:
        json.dump(CC, f, ensure_ascii=False, separators=(",", ":"))


def breadth(days, ntrend=20):
    last = days[-1]; codes = list(last["px"].keys()); T = len(days)
    above = {n: [0] * T for n in MAS}; valid = {n: [0] * T for n in MAS}
    for c in codes:
        f = []; prev = None
        for dd in days:
            v = dd["px"].get(c)
            if v is not None:
                prev = v
            f.append(prev)
        cum = [0.0]; cnt = []; k = 0
        for v in f:
            if v is not None:
                k += 1
            cnt.append(k); cum.append(cum[-1] + (v or 0))
        for n in MAS:
            for t in range(n - 1, T):
                if cnt[t] < n or f[t] is None or f[t - n + 1] is None:
                    continue
                ma = (cum[t + 1] - cum[t + 1 - n]) / n
                valid[n][t] += 1
                if f[t] > ma + 1e-9 * abs(ma):
                    above[n][t] += 1
    out = {"date": last["date"], "n": len(codes), "ndays": T, "first": days[0]["date"], "now": {}, "trend": {},
           "trendDates": [x["date"] for x in days[-ntrend:]]}
    for n in MAS:
        a, v = above[n][-1], valid[n][-1]
        out["now"][str(n)] = {"above": a, "total": v, "pct": round(a / v * 100, 2)}
        out["trend"][str(n)] = [round(above[n][t] / valid[n][t] * 100, 1) if valid[n][t] else None for t in range(T - ntrend, T)]
    return out


def stat(arr):
    o = {"close": arr[-1], "prev": arr[-2], "days": len(arr)}
    for n in MAS:
        if len(arr) < n:
            o[str(n)] = None; continue
        m = sum(arr[-n:]) / n
        o[str(n)] = {"ma": round(m, 2), "dev": round((arr[-1] / m - 1) * 100, 2), "above": arr[-1] > m}
    return o


def series(c):
    a = []; p = None
    for dd in days:
        v = dd["px"].get(c)
        if v is not None:
            p = v
        if p is not None:
            a.append(p)
    return a


tp = breadth(days)
last = days[-1]
prev_day = days[-2] if len(days) >= 2 else None
tp_ew = None
if prev_day:
    ew_chgs = []
    up_c = dn_c = fl_c = 0
    for c, p1 in last["px"].items():
        p0 = prev_day["px"].get(c)
        if p1 and p0 and p0 > 0:
            pct = (p1 / p0 - 1) * 100
            ew_chgs.append(pct)
            if pct > 0:
                up_c += 1
            elif pct < 0:
                dn_c += 1
            else:
                fl_c += 1
    if ew_chgs:
        tp_ew = {"chg": round(sum(ew_chgs) / len(ew_chgs), 2), "up": up_c, "dn": dn_c, "flat": fl_c, "n": len(ew_chgs)}
top = sorted(((v, c) for c, v in last["px"].items() if v), reverse=True)[:6]
tp_top = [dict(stat(series(c)), code=c, name=last["nm"][c], mkt="上櫃") for v, c in top]

# 3) 櫃買指數（月資料）
otc = []
m = datetime.date(end.year, end.month, 1)
months = []
for i in range(15):
    months.append(m)
    m = (m - datetime.timedelta(days=1)).replace(day=1)
for m in reversed(months):
    j = get(f"https://www.tpex.org.tw/www/zh-tw/indexInfo/inx?date={m:%Y}%2F{m:%m}%2F01&response=json")
    otc += [r for r in j["tables"][0]["data"] if r[0].replace("/", "") <= END]
    time.sleep(1.0)
oser = [num(r[4]) for r in otc]
assert otc[-1][0].replace("/", "") == END, "櫃買指數最新日期不是本日"
otc_s = stat(oser)

# 4) 上市市值權重（台積電），用公開資料平台：當日全部上市收盤 + 已發行股數
if os.environ.get("PC"):  # 電腦版：權重改由 pc_weight.py 用瀏覽器抓的證交所收盤計算
    weight = None
else:
    roc = f"{int(END[:4]) - 1911}{END[4:]}"
    for i in range(13):  # 公開資料平台可能晚一點才更新到本日，最多等 1 小時
        sda = get("https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL")
        if sda and sda[0].get("Date") == roc: break
        time.sleep(300)
    co = get("https://openapi.twse.com.tw/v1/opendata/t187ap03_L")
    assert sda[0]["Date"] == roc, f"上市全部收盤資料日期 {sda[0]['Date']} 不是本日"
    shares = {r["公司代號"].strip(): num(r["已發行普通股數或TDR原股發行股數"]) or 0 for r in co}
    mc0 = mc1 = 0; t0 = t1 = 0
    for r in sda:
        c = r["Code"].strip()
        if not PAT.match(c) or c not in shares:
            continue
        cl = num(r["ClosingPrice"]); ch = num(r["Change"]) or 0
        if not cl:
            continue
        mc0 += shares[c] * cl; mc1 += shares[c] * (cl - ch)
        if c == "2330":
            t0, t1 = shares[c] * cl, shares[c] * (cl - ch)
    weight = {"w0": round(t0 / mc0 * 100, 2), "w1": round(t1 / mc1 * 100, 2), "mcap": round(t0 / 1e12, 2)}

# 5) 上櫃最近 7 個交易日個股資料（雲端版用）：成交金額、收盤、產業別、本日三大法人
D7 = [x["date"] for x in days[-7:]]
coO = get("https://www.tpex.org.tw/openapi/v1/mopsfin_t187ap03_O")
indO = {str(r["SecuritiesCompanyCode"]).strip(): str(r["SecuritiesIndustryCode"]).strip() for r in coO}
tpr = {}
for i, dd in enumerate(days[-7:]):
    for c in dd["px"]:
        s = tpr.setdefault(c, {"nm": dd["nm"][c], "ind": indO.get(c), "a": [0] * 7, "c": [None] * 7})
        s["a"][i] = dd["amt"].get(c) or 0; s["c"][i] = dd["px"].get(c)
q = get(f"https://www.tpex.org.tw/www/zh-tw/insti/dailyTrade?type=Daily&sect=EW&date={END[:4]}%2F{END[4:6]}%2F{END[6:]}&response=json")
for r in q["tables"][0]["data"]:
    c = r[0].strip()
    if c in tpr: tpr[c]["net"] = [num(r[10]) or 0, num(r[13]) or 0, num(r[22]) or 0, num(r[23]) or 0]
json.dump(tpr, open(f"{W}/tp_recent.json", "w"), ensure_ascii=False)

res = dict(end=END, tp=tp, tp_ew=tp_ew, tp_top=tp_top, otc=otc_s, otc_hist_first=otc[0][0], weight=weight,
           tp_dates=[x["date"] for x in days])
json.dump(res, open(f"{W}/shell_result.json", "w"), ensure_ascii=False)
print("OK", tp["now"]["20"], otc_s["close"], weight)
