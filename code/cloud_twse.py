#!/usr/bin/env python3
"""雲端版上市資料：讀專案裡的歷史快取 → 補齊缺的交易日 → 加上本日（公開資料平台）→ 三大法人（證交所主網站，失敗重試）
→ 次產業分類（櫃買產業價值鏈平台）→ 算出與內建瀏覽器版相同格式的 browser_result.json，並寫回新快取。
用法：python3 cloud_twse.py 工作資料夾 快取檔（.txt，可不存在） [backfill]
環境變數 BUDGET＝補歷史最多花幾分鐘（預設 60）。
結束碼：0 成功；4 三大法人抓不到；5 其他上市資料抓不到；6 歷史尚未補齊（以上皆需用電腦版補跑；新快取一律寫到 工作資料夾/new_cache.txt，要上傳回專案）。"""
import sys, os, json, time, re, gzip, base64, subprocess, html
W, CACHE = sys.argv[1], sys.argv[2]
MODE = sys.argv[3] if len(sys.argv) > 3 else "daily"
BUDGET = float(os.environ.get("BUDGET", "60"))
SH = json.load(open(f"{W}/shell_result.json"))
END = SH["end"]; TPD = SH["tp_dates"]; DATES = TPD[-7:]
PAT = re.compile(r"^[1-9]\d{3}$")
MAS = [5, 10, 20, 60, 120, 240]
def num(s):
    try: return float(str(s).replace(",", "").strip())
    except Exception: return None
def curl(url):
    return subprocess.run(["curl", "-s", "-m", "40", url], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
def getj(url, tries=3, wait=20):
    for i in range(tries):
        try: return json.loads(curl(url))
        except Exception: time.sleep(wait)
    return None
LOCAL = os.environ.get("LOCAL")  # 電腦版：瀏覽器抓好的證交所資料資料夾（MI_日期.json、T86_日期.json），有設定就不連主網站
def twse(url, minutes=60):
    """證交所主網站：被擋時每 5 分鐘重試，最多 minutes 分鐘。電腦版改讀 LOCAL 資料夾。"""
    if LOCAL:
        d = re.search(r"date=(\d{8})", url).group(1)
        fn = f"{LOCAL}/{'T86' if 'T86' in url else 'MI'}_{d}.json"
        return json.load(open(fn)) if os.path.exists(fn) else None
    t0 = time.time()
    while True:
        j = getj("https://www.twse.com.tw" + url, tries=1)
        if j is not None: time.sleep(4); return j
        if time.time() - t0 > minutes * 60: return None
        print("證交所主網站暫時封鎖，5 分鐘後重試", time.strftime("%H:%M"), flush=True); time.sleep(300)

# ---------- 讀快取 ----------
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cache_io
C = {"nm": {}}
if os.path.exists(CACHE):
    days, taiex, C["nm"], vol, t86 = cache_io.load(CACHE)
else:
    days, taiex, vol, t86 = {}, {}, {}, {}

def parse_mi(j, d):
    px = {}; nm = {}
    for t in j.get("tables", []):
        tt = t.get("title") or ""
        if "每日收盤行情" in tt:
            for r in t["data"]:
                c = r[0].strip()
                if PAT.match(c):
                    px[c] = [num(r[8]), num(r[4]) or 0]; nm[c] = r[1].strip()
                    if c == "2330": vol[d] = num(r[2])
        if "價格指數(臺灣證券交易所)" in tt:
            for r in t["data"]:
                if r[0].strip() == "發行量加權股價指數": taiex[d] = num(r[1])
    return px, nm

def save_cache():
    cache_io.save(f"{W}/new_cache.txt", days, taiex, C["nm"], vol, t86)
def bye(code, msg):
    save_cache(); print(msg); sys.exit(code)

# ---------- 補齊快取缺的交易日（以櫃買交易日為準，最近 300 天；有時間上限） ----------
need = [d for d in TPD[-300:] if d not in days and d != END]
t_start = time.time(); filled = 0
for d in need:
    left = BUDGET - (time.time() - t_start) / 60
    if left <= 0: break
    j = twse(f"/rwd/zh/afterTrading/MI_INDEX?date={d}&type=ALLBUT0999&response=json", minutes=left)
    if j is None: break
    if j.get("stat") == "OK":
        p, _ = parse_mi(j, d); days[d] = p; filled += 1
missing = [d for d in TPD[-300:] if d not in days and d != END]
print("本次補歷史", filled, "日，尚缺", len(missing), "日", flush=True)
if MODE == "backfill":
    bye(0 if not missing else 6, "補歷史模式結束")
if missing and not os.environ.get("SKIPMISS"):
    bye(6, "FAIL 歷史尚未補齊，尚缺 %d 日" % len(missing))

# ---------- 本日：電腦版用瀏覽器抓的證交所收盤；雲端版用公開資料平台 ----------
roc = f"{int(END[:4]) - 1911}{END[4:]}"
if LOCAL:
    fn = f"{LOCAL}/MI_{END}.json"
    j = json.load(open(fn)) if os.path.exists(fn) else {}
    if j.get("stat") != "OK": bye(5, "FAIL 上市當日收盤")
    days.pop(END, None); taiex.pop(END, None)
    p, nm = parse_mi(j, END); days[END] = p; C["nm"].update(nm)
    if END not in taiex: bye(5, "FAIL 加權指數")
else:
    sda = None
    for i in range(12):  # 最多等 1 小時，等公開資料平台更新到本日
        sda = getj("https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL")
        if sda and sda[0].get("Date") == roc: break
        print("公開資料平台尚未更新到本日，5 分鐘後重試", flush=True); time.sleep(300)
    if not (sda and sda[0].get("Date") == roc): bye(5, "FAIL 上市當日收盤")
    px = {}; nm = {}
    for r in sda:
        c = r["Code"].strip()
        if PAT.match(c):
            px[c] = [num(r["ClosingPrice"]), num(r["TradeValue"]) or 0]; nm[c] = r["Name"].strip()
            if c == "2330": vol[END] = num(r["TradeVolume"])
    days[END] = px; C["nm"].update(nm)
    mi = getj("https://openapi.twse.com.tw/v1/exchangeReport/MI_INDEX")
    tx = [x for x in (mi or []) if x.get("指數") == "發行量加權股價指數" and x.get("日期") == roc]
    if not tx: bye(5, "FAIL 加權指數")
    taiex[END] = num(tx[0]["收盤指數"])

# ---------- 三大法人（主網站，最近 6 日，只缺的才抓） ----------
for d in DATES[-6:]:
    if d in t86 and d != END: continue
    j = twse(f"/rwd/zh/fund/T86?date={d}&selectType=ALLBUT0999&response=json", minutes=90 if d == END else 60)
    if j is None or j.get("stat") != "OK":
        bye(4, "FAIL 三大法人 " + d)
    o = {}
    for r in j.get("data") or []:
        c = r[0].strip()
        if PAT.match(c): o[c] = [num(r[4]) + num(r[7]), num(r[10]), num(r[11]), num(r[18])]
    t86[d] = o
# 只保留最近 6 日的全部法人資料（台積電 6 日表只需要 2330）
for d in list(t86):
    if d not in DATES[-6:]: del t86[d]

# ---------- 產業別（公開資料平台） ----------
co = getj("https://openapi.twse.com.tw/v1/opendata/t187ap03_L")
IND = {r["公司代號"].strip(): r["產業別"].strip() for r in co} if co else {}
if not IND: bye(5, "FAIL 產業別")

# ---------- 次產業對照（櫃買產業價值鏈平台） ----------
ICS = ["D000","C100","C200","C300","C400","A300","A200","A100","AB10","AB20","E000","AD10","5100","5200","5300","5400","5500","5600","5700","5800","4100","6000","R300","J000","I000","K000","F000","G000","H000","L000","B000","1000","M000","N000","O000","P000","2000","Q000","3000","R000","S000","T000","U000","V000","W000","Y000","X000"]
from html.parser import HTMLParser
try:
    from bs4 import BeautifulSoup  # type: ignore
except ImportError:
    BeautifulSoup = None


class _ICHTMLParser(HTMLParser):
    """無 bs4 環境之標準庫備援解析器。"""
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.title = ""
        self.cur_div = None
        self.div_depth = 0
        self.divs: dict[str, set[str]] = {}

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "title":
            self.in_title = True
        elif tag == "div":
            if self.cur_div is not None:
                self.div_depth += 1
            elif str(d.get("id", "")).startswith("companyList_"):
                self.cur_div = d.get("title") or d["id"]
                self.div_depth = 1
        elif tag == "a" and self.cur_div is not None and "stk_code=" in str(d.get("href", "")):
            m = re.search(r"stk_code=(\w+)", d["href"])
            if m and PAT.match(m.group(1)):
                self.divs.setdefault(self.cur_div, set()).add(m.group(1))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "div" and self.cur_div is not None:
            self.div_depth -= 1
            if self.div_depth <= 0:
                self.cur_div = None

    def handle_data(self, data):
        if self.in_title:
            self.title += data


M = {}
for ic in ICS:
    t = ""
    for k in range(3):
        t = curl(f"https://ic.tpex.org.tw/introduce.php?ic={ic}")
        if "companyList_" in t: break
        time.sleep(10)
    if BeautifulSoup is not None:
        soup = BeautifulSoup(t, "html.parser")
        name = (soup.title.get_text() if soup.title else "").split(">")[-1].replace("產業鏈簡介", "").strip()
        for dv in soup.select('div[id^="companyList_"]'):
            key = name + "｜" + (dv.get("title") or dv["id"])
            s = set(M.get(key, []))
            for a in dv.select('a[href*="stk_code="]'):
                m = re.search(r"stk_code=(\w+)", a["href"])
                if m and PAT.match(m.group(1)): s.add(m.group(1))
            if s: M[key] = sorted(s)
    else:
        parser = _ICHTMLParser()
        parser.feed(t)
        name = parser.title.split(">")[-1].replace("產業鏈簡介", "").strip()
        for div_lbl, codes_set in parser.divs.items():
            key = name + "｜" + div_lbl
            s = set(M.get(key, [])) | codes_set
            if s: M[key] = sorted(s)
    time.sleep(0.3)
if len(M) < 300: bye(5, "FAIL 次產業對照只有 %d" % len(M))

# ---------- 寫回快取 ----------
keys = cache_io.save(f"{W}/new_cache.txt", days, taiex, C["nm"], vol, t86)  # 成功也寫回
days = {d: days[d] for d in keys}
for d in keys[:-12]:
    days[d] = {c: [v[0], 0] for c, v in days[d].items()}

# ---------- 計算（與內建瀏覽器版 b5 相同邏輯） ----------
keys = sorted(days)
assert keys[-1] == END, "上市最後交易日不是本日"
TP = {}  # 上櫃個股（7 日成交金額、收盤、法人）
tpx = json.load(open(f"{W}/tp_recent.json"))
def r2(v): return None if v is None else (round(v, 2) or 0.0)
DR = lambda c: "-DR" in C["nm"].get(c, "")
def breadth(nt=20):
    last = days[END]; codes = [c for c in last if not DR(c)]; T = len(keys)
    ab = {n: [0] * T for n in MAS}; va = {n: [0] * T for n in MAS}
    for c in codes:
        f = []; p = None
        for k in keys:
            v = days[k].get(c)
            if v and v[0] is not None: p = v[0]
            f.append(p)
        cum = [0.0]; cnt = []; kk = 0
        for v in f:
            if v is not None: kk += 1
            cnt.append(kk); cum.append(cum[-1] + (v or 0))
        for n in MAS:
            for t in range(n - 1, T):
                if cnt[t] < n or f[t] is None or f[t - n + 1] is None: continue
                ma = (cum[t + 1] - cum[t + 1 - n]) / n; va[n][t] += 1
                if f[t] > ma + 1e-9 * abs(ma): ab[n][t] += 1
    o = {"date": END, "n": len(codes), "ndays": T, "first": keys[0], "now": {}, "trend": {}, "trendDates": keys[-nt:]}
    for n in MAS:
        o["now"][str(n)] = {"above": ab[n][-1], "total": va[n][-1], "pct": round(ab[n][-1] / va[n][-1] * 100, 2) if va[n][-1] else 0}
        o["trend"][str(n)] = [round(ab[n][t] / va[n][t] * 100, 1) if va[n][t] else None for t in range(T - nt, T)]
    return o
def stat(arr):
    o = {"close": arr[-1], "prev": arr[-2], "days": len(arr)}
    for n in MAS:
        if len(arr) < n: o[str(n)] = None; continue
        m = sum(arr[-n:]) / n; o[str(n)] = {"ma": r2(m), "dev": r2((arr[-1] / m - 1) * 100), "above": arr[-1] > m}
    return o
def ser(c):
    a = []; p = None
    for k in keys:
        v = days[k].get(c)
        if v and v[0] is not None: p = v[0]
        if p is not None: a.append(p)
    return a
tw = breadth()
tai = stat([taiex[k] for k in keys])
top = sorted(((v[0], c) for c, v in days[END].items() if v[0] and not DR(c)), reverse=True)[:6]
top = [dict(stat(ser(c)), code=c, name=C["nm"][c], mkt="上市") for v, c in top]
ts = ser("2330"); l240 = keys[-240:]
hi = lo = None
for k in l240:
    if "2330" not in days[k]: continue
    v = days[k]["2330"][0]
    if hi is None or v > hi[0]: hi = (v, k)
    if lo is None or v < lo[0]: lo = (v, k)
def twamt(k): return sum(v[1] or 0 for v in days[k].values())
recent = []
for i in range(len(keys) - 10, len(keys)):
    k = keys[i]; v = days[k]["2330"]; p = days[keys[i - 1]]["2330"]
    recent.append({"d": k, "close": v[0], "chg": r2(v[0] - p[0]), "pct": r2((v[0] / p[0] - 1) * 100), "vol": round((vol.get(k) or 0) / 1000),
                   "amt": r2(v[1] / 1e8) if v[1] else None, "share": r2(v[1] / twamt(k) * 100) if v[1] else None})
tinst = []
for k in DATES[-6:]:
    v = t86[k].get("2330", [0, 0, 0, 0]); cl = days[k]["2330"][0]
    tinst.append({"d": k, "lots": [round(x / 1000) for x in v], "amt": [r2(x * cl / 1e8) for x in v], "turn": r2(days[k]["2330"][1] / 1e8), "share": r2(days[k]["2330"][1] / twamt(k) * 100)})
tsmc = {"st": stat(ts), "hi": [hi[1], hi[0]], "lo": [lo[1], lo[0]], "recent": recent, "inst": tinst,
        "inst_sum": [r2(sum(o["amt"][i] for o in tinst)) for i in range(4)], "T0": r2(days[END]["2330"][1] / 1e8),
        "A5": r2(sum(days[k]["2330"][1] for k in DATES[1:6]) / 5 / 1e8)}
# 個股合併
D = DATES; I0, I1 = len(D) - 1, len(D) - 2; P5 = [len(D) - 7 + i for i in range(1, 6)]
allx = {}
for c in days[END]:
    if DR(c): continue
    a = [days[k][c][1] if c in days.get(k, {}) else 0 for k in D]
    cl = [days[k][c][0] if c in days.get(k, {}) else None for k in D]
    t = t86[END].get(c)
    allx[c] = {"nm": C["nm"].get(c, c), "m": "上市", "ind": IND.get(c), "a": a, "c": cl, "net": [x * (cl[I0] or 0) / 1e8 for x in t] if t else None}
for c, s in tpx.items():
    if s["c"][I0] is None and s["a"][I0] == 0: continue
    allx[c] = {"nm": s["nm"], "m": "上櫃", "ind": s["ind"], "a": s["a"], "c": s["c"], "net": [x * (s["c"][I0] or 0) / 1e8 for x in s["net"]] if s.get("net") else None}
M0 = sum(s["a"][I0] for s in allx.values()); M1 = sum(s["a"][I1] for s in allx.values()); MS5 = sum(s["a"][i] for s in allx.values() for i in P5)
def agg(codes):
    T0 = T1 = S5 = 0.0; n = up = dn = nc = 0; sc = 0.0; inst = [0.0] * 4; lb = ls = None
    sc_ex = 0.0; nc_ex = 0; has_2330 = "2330" in codes
    for c in codes:
        s = allx.get(c)
        if not s: continue
        n += 1; T0 += s["a"][I0]; T1 += s["a"][I1]; S5 += sum(s["a"][i] for i in P5)
        a, b = s["c"][I0], s["c"][I1]
        if a and b:
            p = (a / b - 1) * 100; sc += p; nc += 1; up += p > 0; dn += p < 0
            if has_2330 and c != "2330":
                sc_ex += p; nc_ex += 1
        if s["net"]:
            for i in range(4): inst[i] += s["net"][i]
            if lb is None or s["net"][3] > lb[0]: lb = [s["net"][3], s["nm"]]
            if ls is None or s["net"][3] < ls[0]: ls = [s["net"][3], s["nm"]]
    sh0, sh5, sh1 = T0 / M0 * 100, S5 / MS5 * 100, T1 / M1 * 100
    return {"n": n, "T0": r2(T0 / 1e8), "A5": r2(S5 / 5 / 1e8), "T1": r2(T1 / 1e8), "sh0": round(sh0, 3), "sh5": round(sh5, 3), "sh1": round(sh1, 3),
            "d": round(sh0 - sh5, 3) or 0.0, "flow": r2((sh0 - sh5) / 100 * M0 / 1e8), "dd": round(sh0 - sh1, 3), "flow1": r2((sh0 - sh1) / 100 * M0 / 1e8),
            "chg": r2(sc / nc) if nc else None, "ex2330_chg": r2(sc_ex / nc_ex) if (has_2330 and nc_ex) else None,
            "up": up, "dn": dn, "fi": r2(inst[0]), "tr": r2(inst[1]), "de": r2(inst[2]), "inst": r2(inst[3]),
            "ip": r2(inst[3] / (T0 / 1e8) * 100) if T0 else 0, "lead_buy": [r2(lb[0]), lb[1]] if lb and lb[0] > 0 else None,
            "lead_sell": [r2(ls[0]), ls[1]] if ls and ls[0] < 0 else None}
N = {'01':'水泥','02':'食品','03':'塑膠','04':'紡織纖維','05':'電機機械','06':'電器電纜','08':'玻璃陶瓷','09':'造紙','10':'鋼鐵','11':'橡膠','12':'汽車','14':'建材營造','15':'航運','16':'觀光餐旅','17':'金融保險','18':'貿易百貨','19':'綜合','20':'其他','21':'化學','22':'生技醫療','23':'油電燃氣','24':'半導體','25':'電腦及週邊設備','26':'光電','27':'通信網路','28':'電子零組件','29':'電子通路','30':'資訊服務','31':'其他電子','32':'文化創意','33':'農業科技','34':'電子商務','35':'綠能環保','36':'數位雲端','37':'運動休閒','38':'居家生活'}
G = {}
for c, s in allx.items():
    if s["ind"] in N: G.setdefault(N[s["ind"]], []).append(c)
ind = sorted((dict(k=k, **agg(cs)) for k, cs in G.items()), key=lambda r: -r["inst"])
segs = [dict(k=k, **agg(cs)) for k, cs in M.items()]; segs = [s for s in segs if s["n"] >= 5]
byI = sorted(segs, key=lambda s: -s["inst"]); byF = sorted(segs, key=lambda s: -s["flow"])
tw_ew = None
if len(keys) >= 2:
    prev_k = keys[-2]
    ew_chgs = []
    up_c = dn_c = fl_c = 0
    for c, v1 in days[END].items():
        if DR(c) or not v1 or not v1[0]:
            continue
        v0 = days[prev_k].get(c)
        if v0 and v0[0] and v0[0] > 0:
            pct = (v1[0] / v0[0] - 1) * 100
            ew_chgs.append(pct)
            if pct > 0: up_c += 1
            elif pct < 0: dn_c += 1
            else: fl_c += 1
    if ew_chgs:
        tw_ew = {"chg": round(sum(ew_chgs) / len(ew_chgs), 2), "up": up_c, "dn": dn_c, "flat": fl_c, "n": len(ew_chgs)}
SIrow = lambda s: [s["k"], s["n"], s["fi"], s["tr"], s["de"], s["inst"], s["T0"], s["ip"], s.get("ex2330_chg"), s["up"], s["dn"]]
STrow = lambda s: [s["k"], s["n"], s["T0"], s["A5"], s["d"], s["flow"], s["chg"], s["up"], s["dn"], s["sh5"], s["sh0"], s.get("ex2330_chg")]
st = sorted(([r2(s["net"][3]), c, s["nm"], s["m"], r2(s["net"][0]), r2(s["net"][1]), r2(s["net"][2]),
              r2((s["c"][I0] / s["c"][I1] - 1) * 100) if s["c"][I0] and s["c"][I1] else None] for c, s in allx.items() if s["net"]), key=lambda x: -x[0])
itot = [r2(sum(s["net"][i] for s in allx.values() if s["net"])) for i in range(4)]
res = {"tw": tw, "tw_ew": tw_ew, "taiex": tai, "top": top, "tsmc": tsmc, "flows": {"M0": r2(M0 / 1e8), "MA5": r2(MS5 / 5 / 1e8), "M1": r2(M1 / 1e8), "inst_tot": itot, "ind": ind,
       "nsegs": len(segs), "si_top": [SIrow(s) for s in byI[:15]], "si_bot": [SIrow(s) for s in byI[-15:][::-1]],
       "st_in": [STrow(s) for s in byF[:15]], "st_out": [STrow(s) for s in byF[-15:][::-1]], "sbuy": st[:8], "ssell": st[-8:][::-1]}}
json.dump(res, open(f"{W}/browser_result.json", "w"), ensure_ascii=False)
print("OK 雲端上市資料", END, "上市", tw["n"], "檔，歷史", tw["ndays"], "日，次產業", len(segs))
