#!/usr/bin/env python3
"""把 shell_result.json（雲端）與 browser_result.json（內建瀏覽器）轉成網頁需要的資料，並依規則產生結論文字。
用法：python3 adapt.py 工作資料夾"""
import sys, json
W = sys.argv[1]
SH = json.load(open(f"{W}/shell_result.json"))
B = json.load(open(f"{W}/browser_result.json"))
assert SH["end"] == B["tw"]["date"], f"日期不一致：櫃買 {SH['end']}、上市 {B['tw']['date']}"
MAS = ["5", "10", "20", "60", "120", "240"]
def md(s): return f"{int(s[4:6])}/{int(s[6:])}"
def sg(x, d=2): return f"{x:+,.{d}f}"

tw, tp = B["tw"], SH["tp"]
assert tw["trendDates"] == tp["trendDates"], "上市與上櫃的交易日不一致"
allk = sorted(B["top"] + SH["tp_top"], key=lambda k: -k["close"])
R = dict(date=tw["date"], ndays_tw=tw["ndays"], ndays_tp=tp["ndays"], first_tw=tw["first"], first_tp=tp["first"],
         tw=tw["now"], tp=tp["now"], tw_n=tw["n"], tp_n=tp["n"], taiex=B["taiex"], otc=SH["otc"],
         kings=allk[:2], top5=[(k["close"], k["code"], k["name"], k["mkt"]) for k in allk[:5]],
         trend_dates=tw["trendDates"], trend={"上市": tw["trend"], "上櫃": tp["trend"]})
json.dump(R, open(f"{W}/result.json", "w"), ensure_ascii=False)

F = B["flows"]; F["dates"] = SH["tp_dates"][-7:]
json.dump(F, open(f"{W}/flows.json", "w"), ensure_ascii=False)
json.dump({"top": F["si_top"], "bot": F["si_bot"]}, open(f"{W}/seg_inst.json", "w"), ensure_ascii=False)
json.dump({"nsegs": F["nsegs"], "inflow": F["st_in"], "outflow": F["st_out"]}, open(f"{W}/seg_browser.json", "w"), ensure_ascii=False)

T = B["tsmc"]; w = SH["weight"]
pct = T["st"]["close"] / T["st"]["prev"] - 1
T.update(weight=w["w0"], weight_prev=w["w1"], mcap=w["mcap"],
         contrib=round(w["w1"] / 100 * pct * B["taiex"]["prev"], 2), idxchg=round(B["taiex"]["close"] - B["taiex"]["prev"], 2))
# 外資連續買或賣的天數（6 日視窗內）
fs = [o["amt"][0] for o in T["inst"]]
sign = 1 if fs[-1] > 0 else -1; run = 0
for v in reversed(fs):
    if (v > 0 and sign > 0) or (v < 0 and sign < 0): run += 1
    else: break
T["fstreak"] = f"外資近 {run} 日連續{'買超' if sign > 0 else '賣超'}" + ("（本頁只看最近 6 日）" if run == 6 else "")
json.dump(T, open(f"{W}/tsmc.json", "w"), ensure_ascii=False)

# ---------- 首頁三句話（規則式，全部數字取自程式計算） ----------
F2 = json.load(open(f"{W}/flows_v2.json"))
assert F2["dates"][-1] == R["date"], "資金流向明細日期與本日不一致"
d = R["date"]; ti, ot = B["taiex"], SH["otc"]
tch, oc = ti["close"] - ti["prev"], ot["close"] - ot["prev"]
def pp(x): return f"{x:+.1f} 個百分點" if round(x, 1) else "持平"
def amt(x): return f"{x:+,.2f} 億元"
def span(x, t): return f'<span class="{"up" if x > 0 else "down" if x < 0 else ""}">{t}</span>'
lead = (f"{md(d)} 收盤：加權指數 {ti['close']:,.2f} 點（{span(tch, f'{sg(tch)} 點，{sg(tch/ti['prev']*100)}%')}），"
        f"櫃買指數 {ot['close']:,.2f} 點（{span(oc, f'{sg(oc)} 點，{sg(oc/ot['prev']*100)}%')}）。")
# 第一句：廣度
adv = F2["adv"]
def br(mk, o):
    t20 = o["trend"]["20"]; t5 = o["trend"]["5"]
    return t20[-1], t20[-1] - t20[-2], t5[-1], t5[-1] - t5[-2], t20[-2]
a20, d20, a5, d5, p20 = br("上市", tw); b20, e20, b5, e5, q20 = br("上櫃", tp)
down = tch < 0
wa = adv["上市"]; wb = adv["上櫃"]
if down:
    s1 = f"<strong>跌勢很廣：</strong>當日有成交可比較的股票中，上市 {wa['n']:,} 檔有 {wa['dn']:,} 檔下跌（{wa['dn']/wa['n']*100:.1f}%），上櫃 {wb['n']:,} 檔有 {wb['dn']:,} 檔下跌（{wb['dn']/wb['n']*100:.1f}%）。" if max(wa['dn']/wa['n'], wb['dn']/wb['n']) >= .6 else \
         f"<strong>跌勢範圍：</strong>上市 {wa['dn']:,} 檔下跌、{wa['up']:,} 檔上漲；上櫃 {wb['dn']:,} 檔下跌、{wb['up']:,} 檔上漲。"
else:
    s1 = f"<strong>漲勢範圍：</strong>當日有成交可比較的股票中，上市 {wa['n']:,} 檔有 {wa['up']:,} 檔上漲（{wa['up']/wa['n']*100:.1f}%），上櫃 {wb['n']:,} 檔有 {wb['up']:,} 檔上漲（{wb['up']/wb['n']*100:.1f}%）。"
s1 += f"站上 20 日線的比例，上市 {a20:.1f}%（前一交易日 {p20:.1f}%，{pp(d20)}），上櫃 {b20:.1f}%（前一交易日 {q20:.1f}%，{pp(e20)}）；"
if d20 > 0 and e20 > 0:
    s1 += f"兩邊同步改善，{'上市' if d20 >= e20 else '上櫃'}回升較多。"
elif d20 < 0 and e20 < 0:
    s1 += f"兩邊同步轉弱，{'上櫃' if e20 > d20 else '上市'}降幅較小。"
elif d20 > 0 or e20 > 0:
    s1 += f"{'上市' if d20 > 0 else '上櫃'}先改善，{'上櫃' if d20 > 0 else '上市'}仍{'轉弱' if min(d20, e20) < 0 else '持平'}。"
else:
    s1 += "兩邊大致持平。"
# 第二句：成交集中與實際成交額（只看占全市場成交 1% 以上的產業）
ind2 = F2["ind"]
def nm(k): return "其他業" if k == "其他" else k
conc = sorted([r for r in ind2 if r["sh0"] >= 1], key=lambda r: -r["dp1"])[:2]
mchg = (F2["M0"] / F2["M1"] - 1) * 100
r = conc[0]
s2 = (f"<strong>成交更集中在{nm(r['k'])}：</strong>成交占比 {r['sh1']:.2f}%→{r['sh0']:.2f}%（{r['dp1']:+.2f} 個百分點），"
      f"實際成交額 {r['T1']:,.0f}→{r['T0']:,.0f} 億元（{r['dT']:+,.2f} 億元）")
if r["dT"] < 0 < r["dp1"]:
    s2 += f"；成交額其實減少，是全市場成交額少了 {abs(mchg):.1f}%、其他族群縮得更多，占比才提高"
s2 += f"。同日法人估計{'買超' if r['inst'] > 0 else '賣超'} {abs(r['inst']):,.2f} 億元"
if r["flip"]:
    s2 += (f"，主要是{r['lead'][1]} {r['lead'][2]:+,.2f} 億元；扣除後其餘成分股合計估計"
           f"{'買超' if r['rest'] > 0 else '賣超'} {abs(r['rest']):,.2f} 億元，方向相反")
s2 += "。"
if len(conc) > 1:
    q = conc[1]
    s2 += f"其次是{nm(q['k'])}（{q['dp1']:+.2f} 個百分點，成交額 {q['dT']:+,.2f} 億元，法人估計{'買超' if q['inst'] > 0 else '賣超'} {abs(q['inst']):,.2f} 億元）。"
# 第三句：最值得注意的族群
avg = F2["avg_all"]
cand = [x for x in ind2 if x["sh0"] >= 1 and x["chg"] is not None]
if down:
    pick = sorted([x for x in cand if x["chg"] > avg and x["inst"] > 0], key=lambda x: -(x["chg"] - avg))[:3]
    s3 = f"<strong>值得注意：</strong>全市場個股平均跌 {abs(avg):.2f}%，跌幅較小、成交仍占 1% 以上且法人估計買超的有" + \
         ("、".join(f"{nm(x['k'])}（{'跌' if x['chg'] < 0 else '漲'} {abs(x['chg']):.2f}%，買超 {x['inst']:,.2f} 億元）" for x in pick) if pick else "（今日沒有）") + "。"
else:
    pick = sorted([x for x in cand if x["inst"] > 0 and x["dp1"] > 0], key=lambda x: -x["inst"])[:3]
    s3 = "<strong>值得注意：</strong>成交占比增加且法人估計買超的有" + \
         ("、".join(f"{nm(x['k'])}（漲跌 {x['chg']:+.2f}%，買超 {x['inst']:,.2f} 億元）" for x in pick) if pick else "（今日沒有）") + "。"
seg = F2["lists"]["si_top"][0] if F2["lists"]["si_top"] else None
if seg and seg["inst"] > 0:
    a_, b_ = seg["k"].split("｜", 1)
    s3 += f"次產業法人估計買超最多為{b_}（{a_}產業鏈）{seg['inst']:+,.2f} 億元，最大個股{seg['lead'][1]} {seg['lead'][2]:+,.2f} 億元。"
call = ("本頁只描述當日廣度、成交與法人估計金額的變化，沒有做歷史回測，不推論後續漲跌。法人金額＝買賣超股數 × 當日收盤價（估計），"
        "統計範圍為上市、上櫃普通股（排除 ETF、ETN、特別股、受益證券、存託憑證）。本頁僅為統計，不構成投資建議。")
json.dump({"lead": lead, "points": [s1, s2, s3], "callout": call}, open(f"{W}/takeaways.json", "w"), ensure_ascii=False)
print("adapt OK", R["date"])
