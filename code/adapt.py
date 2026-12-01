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

# ---------- 規則式結論 ----------
d = R["date"]; ti, ot = B["taiex"], SH["otc"]
tch, oc = ti["close"] - ti["prev"], ot["close"] - ot["prev"]
def zone(p):
    return "極端偏弱" if p < 10 else "偏弱" if p < 30 else "中性" if p < 70 else "偏強" if p < 90 else "極端偏強"
cnt = lambda o: sum(1 for n in MAS if o[n] and o[n]["above"])
lead = (f"<strong>{md(d)} 收盤，上市股票有 {tw['now']['5']['pct']:.1f}% 站上 5 日線、{tw['now']['20']['pct']:.1f}% 站上 20 日線、{tw['now']['240']['pct']:.1f}% 站上 240 日線；"
        f"上櫃分別是 {tp['now']['5']['pct']:.1f}%、{tp['now']['20']['pct']:.1f}%、{tp['now']['240']['pct']:.1f}%。</strong>"
        f"加權指數收 {ti['close']:,.2f} 點（<span class=\"{'up' if tch>0 else 'down'}\">{sg(tch)} 點，{sg(tch/ti['prev']*100)}%</span>），站上 {cnt(ti)}／6 條均線；"
        f"櫃買指數收 {ot['close']:,.2f} 點（<span class=\"{'up' if oc>0 else 'down'}\">{sg(oc)} 點，{sg(oc/ot['prev']*100)}%</span>），站上 {cnt(ot)}／6 條均線。")
pts = []
lo = min(MAS, key=lambda n: tw["now"][n]["pct"]); hi = max(MAS, key=lambda n: tw["now"][n]["pct"])
pts.append(f"<strong>上市多空廣度屬於「{zone(tw['now']['20']['pct'])}」。</strong>六條均線中，站上比例最高的是 {hi} 日線（{tw['now'][hi]['pct']:.1f}%），最低的是 {lo} 日線（{tw['now'][lo]['pct']:.1f}%）；上櫃 20 日線之上 {tp['now']['20']['pct']:.1f}%，屬於「{zone(tp['now']['20']['pct'])}」。")
t0, t1 = tw["trend"]["240"][0], tw["trend"]["240"][-1]; p0, p1 = tw["trend"]["20"][0], tw["trend"]["20"][-1]
pts.append(f"<strong>近 20 個交易日的變化：</strong>上市 240 日線之上比例由 {md(tw['trendDates'][0])} 的 {t0:.1f}% 變為 {t1:.1f}%（{sg(t1-t0,1)} 個百分點），20 日線之上由 {p0:.1f}% 變為 {p1:.1f}%（{sg(p1-p0,1)} 個百分點）；上櫃 240 日線之上由 {tp['trend']['240'][0]:.1f}% 變為 {tp['trend']['240'][-1]:.1f}%。")
pts.append(f"<strong>大盤與均線的距離：</strong>加權指數與 240 日線乖離 {sg(ti['240']['dev'])}%、與 20 日線乖離 {sg(ti['20']['dev'])}%；櫃買指數與 240 日線乖離 {sg(ot['240']['dev'])}%、與 20 日線乖離 {sg(ot['20']['dev'])}%。")
# 季線（60 日線）乖離警示：加權指數收盤與 60 日線乖離 ≤ -17% 時列為第一個重點
QALERT = -17.0
qd = ti["60"]["dev"] if ti.get("60") else None
alert = None
if qd is not None:
    if qd <= QALERT:
        alert = f"加權指數季線乖離 {sg(qd)}%，已達 {QALERT:.0f}% 警示門檻，留意國安基金是否進場"
        pts.insert(0, f"<strong>⚠ 季線乖離警示：</strong>加權指數收 {ti['close']:,.2f} 點，季線（60 日線）{ti['60']['ma']:,.2f} 點，乖離 {sg(qd)}%，已達 {QALERT:.0f}% 警示門檻；過去大盤急跌、乖離擴大時曾有國安基金進場護盤，可留意相關消息。")
    else:
        pts.append(f"<strong>加權指數季線乖離：</strong>{sg(qd)}%（季線 {ti['60']['ma']:,.2f} 點），未達 {QALERT:.0f}% 警示門檻；跌到約 {ti['60']['ma']*(1+QALERT/100):,.0f} 點才會觸發。")
k1, k2 = allk[0], allk[1]
def kp(k):
    ch = k["close"] - k["prev"]
    return f"{k['name']}（{k['mkt']}）收 {k['close']:,.0f} 元（{sg(ch/k['prev']*100)}%），站上 {cnt(k)}／6 條均線"
pts.append(f"<strong>股王、股后：</strong>股王{kp(k1)}；股后{kp(k2)}。")
ind = F["ind"]; it = F["inst_tot"]
b3 = "、".join(f"{r['k']}（{sg(r['inst'])} 億）" for r in ind[:3] if r["inst"] > 0) or "無"
s3 = "、".join(f"{r['k']}（{sg(r['inst'])} 億）" for r in ind[::-1][:3] if r["inst"] < 0) or "無"
pts.append(f"<strong>法人資金：</strong>三大法人合計 {sg(it[3])} 億元（外資 {sg(it[0])}、投信 {sg(it[1])}、自營商 {sg(it[2])}）。買超最多的產業是 {b3}；賣超最多的是 {s3}。次產業買超第一是「{F['si_top'][0][0].split('｜')[1]}」（{sg(F['si_top'][0][5])} 億），賣超第一是「{F['si_bot'][0][0].split('｜')[1]}」（{sg(F['si_bot'][0][5])} 億）。")
fi = sorted(ind, key=lambda r: -r["flow1"])
pts.append(f"<strong>全市場成交資金（和前一交易日比）：</strong>流進最多的是 {fi[0]['k']}（{sg(fi[0]['flow1'],1)} 億，比重 {fi[0]['sh1']:.2f}%→{fi[0]['sh0']:.2f}%），流出最多的是 {fi[-1]['k']}（{sg(fi[-1]['flow1'],1)} 億，比重 {fi[-1]['sh1']:.2f}%→{fi[-1]['sh0']:.2f}%）。全市場成交 {F['M0']:,.0f} 億元，前一交易日 {F['M1']:,.0f} 億元。")
ts = T["st"]; tchg = ts["close"] - ts["prev"]
pts.append(f"<strong>台積電：</strong>收 {ts['close']:,.0f} 元（{sg(tchg,0)} 元、{sg(tchg/ts['prev']*100)}%），站上 {cnt(ts)}／6 條均線，距 240 日線 {sg(ts['240']['dev'])}%；以市值權重估算影響加權指數約 {T['contrib']:+,.0f} 點；三大法人 {sg(T['inst'][-1]['amt'][3])} 億元，{T['fstreak']}。")
p20 = tw["now"]["20"]["pct"]
if p20 < 10:
    call = "判讀：站上 20 日線的比例低於 10%，統計上屬於極端偏弱區，常是短線技術反彈的條件，但只代表賣壓集中，不代表底部已確認；可觀察 5 日、10 日線之上比例能否先回到 50% 以上。"
elif p20 < 30:
    call = "判讀：多數個股仍在 20 日線之下，市場偏弱；可觀察 20 日線之上比例能否連續回升，以及 240 日線之上比例是否止穩。"
elif p20 < 70:
    call = "判讀：站上 20 日線的比例介於三成到七成，多空力道接近；可觀察比例往哪一側突破，以及法人資金集中的產業是否擴散。"
elif p20 < 90:
    call = "判讀：多數個股站上 20 日線，市場偏強；可留意短線乖離擴大後的回檔風險。"
else:
    call = "判讀：站上 20 日線的比例超過 90%，屬於極端偏強區，短線過熱的機率提高。"
call += "本頁僅為統計，不構成投資建議。"
json.dump({"lead": lead, "points": pts, "callout": call, "qdev": qd, "alert": alert}, open(f"{W}/takeaways.json", "w"), ensure_ascii=False)
print("adapt OK", R["date"], len(pts))
