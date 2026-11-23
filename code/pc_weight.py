#!/usr/bin/env python3
"""電腦版：用瀏覽器抓的證交所本日收盤（含漲跌）與公開資料平台的已發行股數，計算台積電市值權重，寫回 shell_result.json。
用法：python3 pc_weight.py 工作資料夾 證交所資料夾"""
import sys, json, re, subprocess
W, L = sys.argv[1], sys.argv[2]
SH = json.load(open(f"{W}/shell_result.json")); END = SH["end"]
PAT = re.compile(r"^[1-9]\d{3}$")
def num(s):
    try: return float(str(s).replace(",", "").strip())
    except Exception: return None
co = None
for i in range(5):
    try:
        co = json.loads(subprocess.run(["curl", "-s", "-m", "60", "https://openapi.twse.com.tw/v1/opendata/t187ap03_L"], capture_output=True, text=True).stdout); break
    except Exception: pass
if not co: sys.exit("FAIL 已發行股數抓取失敗")
shares = {r["公司代號"].strip(): num(r["已發行普通股數或TDR原股發行股數"]) or 0 for r in co}
j = json.load(open(f"{L}/MI_{END}.json"))
rows = [r for t in j["tables"] if "每日收盤行情" in t["title"] for r in t["data"]]
mc0 = mc1 = t0 = t1 = 0
for r in rows:
    c = r[0]
    if not PAT.match(c) or c not in shares: continue
    cl = num(r[8]); ch = (num(r[10]) or 0) * (-1 if r[9] == "-" else 1)
    if not cl: continue
    mc0 += shares[c] * cl; mc1 += shares[c] * (cl - ch)
    if c == "2330": t0, t1 = shares[c] * cl, shares[c] * (cl - ch)
if not t0: sys.exit("FAIL 找不到台積電收盤")
SH["weight"] = {"w0": round(t0 / mc0 * 100, 2), "w1": round(t1 / mc1 * 100, 2), "mcap": round(t0 / 1e12, 2)}
json.dump(SH, open(f"{W}/shell_result.json", "w"), ensure_ascii=False)
print("權重", SH["weight"])
