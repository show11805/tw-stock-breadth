import os
import json
T=json.load(open(os.path.join(os.environ["RPT"],"tsmc.json"), encoding="utf-8"))
def md(s): return f"{int(s[4:6])}/{int(s[6:])}"
def ymd(s): return f"{s[:4]}/{int(s[4:6])}/{int(s[6:])}"
def cls(x): return "up" if x>0 else ("down" if x<0 else "")
def tsmc_section(dev_bars, ma_table, count_above):
    s=T["st"]; c=s["close"]; chg=c-s["prev"]; pct=chg/s["prev"]*100
    hi,lo=T["hi"],T["lo"]; pos=(c-lo[1])/(hi[1]-lo[1])*100
    inst_rows="".join(f'<tr><td>{md(o["d"])}</td><td class="r num {cls(o["amt"][0])}">{o["amt"][0]:+,.2f}（{o["lots"][0]:+,} 張）</td><td class="r num {cls(o["amt"][1])}">{o["amt"][1]:+,.2f}（{o["lots"][1]:+,} 張）</td><td class="r num {cls(o["amt"][2])}">{o["amt"][2]:+,.2f}（{o["lots"][2]:+,} 張）</td><td class="r num {cls(o["amt"][3])}">{o["amt"][3]:+,.2f}</td></tr>' for o in T["inst"])
    isum=T["inst_sum"]
    inst_rows+=f'<tr><td><strong>6 日合計</strong></td><td class="r num {cls(isum[0])}">{isum[0]:+,.2f}</td><td class="r num {cls(isum[1])}">{isum[1]:+,.2f}</td><td class="r num {cls(isum[2])}">{isum[2]:+,.2f}</td><td class="r num {cls(isum[3])}">{isum[3]:+,.2f}</td></tr>'
    share={o["d"]:(o["turn"],o["share"]) for o in T["inst"]}
    rec="".join(f'<tr><td>{md(r["d"])}</td><td class="r num">{r["close"]:,.0f}</td><td class="r num {cls(r["chg"])}">{r["chg"]:+,.0f}（{r["pct"]:+.2f}%）</td><td class="r num">{r["vol"]:,}</td><td class="r num">{r["amt"]:,.2f}</td><td class="r num">{r["share"]:.2f}%</td></tr>' for r in T["recent"][::-1])
    END=T["inst"][-1]["d"]; sh0=share[END][1]; sh5=T["A5"]*5
    obj=dict(s); 
    return f'''<section aria-labelledby="s-tsmc"><h2 id="s-tsmc">台積電 2330 單獨統計 <span class="tag">{md(T["recent"][-1]["d"])} 收盤</span></h2>
<div class="stats">
<div class="stat"><span class="k">收盤價</span><span class="v">{c:,.0f} 元</span><span class="d num {cls(chg)}">{chg:+,.0f}（{pct:+.2f}%）</span></div>
<div class="stat"><span class="k">占上市市值（估算）</span><span class="v">{T["weight"]:.2f}%</span><span class="d">市值約 {T["mcap"]:.2f} 兆元</span></div>
<div class="stat"><span class="k">影響加權指數（估算）</span><span class="v {cls(T["contrib"])}">約 {T["contrib"]:+,.0f} 點</span><span class="d">{("占當日漲跌點數 "+format(T["contrib"]/T["idxchg"]*100,".0f")+"%") if T["idxchg"] and T["contrib"]*T["idxchg"]>0 else "與指數方向相反"}（指數 {T["idxchg"]:+,.2f} 點）</span></div>
<div class="stat"><span class="k">站上均線</span><span class="v">{count_above(obj)}／6</span><span class="d">距 240 日線 {s["240"]["dev"]:+.2f}%、距 20 日線 {s["20"]["dev"]:+.2f}%</span></div>
<div class="stat"><span class="k">當日成交金額</span><span class="v">{share[END][0]:,.2f} 億</span><span class="d">占上市成交 {sh0:.2f}%（前 5 日平均 {sh5/5:,.2f} 億）</span></div>
<div class="stat"><span class="k">三大法人當日</span><span class="v {cls(T["inst"][-1]["amt"][3])}">{T["inst"][-1]["amt"][3]:+,.2f} 億</span><span class="d">外資 {T["inst"][-1]["lots"][0]:+,} 張；{T["fstreak"]}</span></div>
</div>
<article class="card"><div class="card-head"><span class="co">與各均線的距離</span></div>
{dev_bars(obj)}
{ma_table(obj, "台積電")}</article>
<div class="range"><h3>在近 240 個交易日收盤區間中的位置</h3>
<div class="range-track" role="img" aria-label="收盤 {c:,.0f} 元位於區間 {pos:.1f}% 處"><span class="range-dot" style="left:{pos:.2f}%"></span></div>
<div class="range-ends"><span>低點 {lo[1]:,.0f} 元（{ymd(lo[0])}）</span><span>目前 {c:,.0f} 元，位於區間 {pos:.1f}%</span><span>高點 {hi[1]:,.0f} 元（{ymd(hi[0])}）</span></div>
<p class="src">距離高點 {(c/hi[1]-1)*100:+.2f}%，距離低點 {(c/lo[1]-1)*100:+.2f}%。</p></div>
<h3>三大法人近 6 個交易日（億元，估算）</h3>
<div class="tbl-wrap"><table><thead><tr><th>日期</th><th class="r">外資</th><th class="r">投信</th><th class="r">自營商</th><th class="r">三大法人合計</th></tr></thead><tbody>{inst_rows}</tbody></table></div>
<p class="src">金額為買賣超股數乘以當日收盤價估算；外資含外資自營商，自營商含避險部位。</p>
<h3>近 10 個交易日行情</h3>
<div class="tbl-wrap"><table><thead><tr><th>日期</th><th class="r">收盤（元）</th><th class="r">漲跌</th><th class="r">成交張數</th><th class="r">成交金額（億元）</th><th class="r">占上市成交比重</th></tr></thead><tbody>{rec}</tbody></table></div>
<p class="src">占上市市值以證交所公開資料平台的已發行普通股數乘以收盤價，除以所有上市股票市值估算；拖累點數以前一日市值權重 {T["weight_prev"]:.2f}% 乘以台積電跌幅與前一日加權指數估算，與指數公司實際計算會有小幅差異。行情取自證交所個股日成交資訊。</p>
</section>'''
