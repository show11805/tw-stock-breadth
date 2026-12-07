import os
import json, html, re
def md(s): return f"{int(s[4:6])}/{int(s[6:])}"
F=json.load(open(os.path.join(os.environ["RPT"],"flows.json"), encoding="utf-8")); SI=json.load(open(os.path.join(os.environ["RPT"],"seg_inst.json"), encoding="utf-8")); ST=json.load(open(os.path.join(os.environ["RPT"],"seg_browser.json"), encoding="utf-8"))
BADGES=F.get("badges") or {}; NOTICE_SET=set(BADGES.get("notice") or []); PUNISH_SET=set(BADGES.get("punish") or [])
def stock_badges(c):
    b=""
    if c in PUNISH_SET: b+=' <span class="bdg lock">處置</span>'
    elif c in NOTICE_SET: b+=' <span class="bdg warn">注意</span>'
    return b
def ex_note(r, idx):
    return f'・扣2330 {r[idx]:+.2f}%' if len(r)>idx and r[idx] is not None else ''
def ud_note(r, ui, di):
    return f'・漲{r[ui]}/跌{r[di]}' if len(r)>di and r[ui] is not None and r[di] is not None else ''
def cls(x): return "up" if x>0 else ("down" if x<0 else "")
def short(k): return re.sub(r"[（(].*?[)）]","",k)
def bars(rows, title, unit, note="", one=False, neutral=False):
    out=[]
    mx=max(abs(r[1]) for r in rows) or 1
    for row in rows:
        lab,v,sub=row[:3]; disp=row[3] if len(row)>3 else None
        w=abs(v)/mx*(100 if one else 50)
        side="r" if v>=0 else "l"
        sm=f"<small>{sub}</small>" if sub else ""
        val=f'<span class="num fv {"" if neutral else cls(disp if disp is not None else v)}">{((f"{disp:.2f}%" if neutral else f"{disp:+.2f}%") if disp is not None else f"{v:+,.1f}{unit}")}</span>'
        out.append(f'<div class="fr"><span class="lbl">{html.escape(lab)}{sm}</span><div class="ftrack"><span class="axis"></span><div class="fbar {side}{" nb" if neutral else ""}" style="width:{w:.2f}%"></div></div>{val}</div>')
    n=f'<p class="src">{note}</p>' if note else ""
    return f'<div class="fbars{" one" if one else ""}"><h3>{title}</h3>{"".join(out)}{n}</div>'
def seg_label(k):
    a,b=k.split("｜",1); return short(b), a
def section():
    ind=F["ind"]
    trows=[]
    for r in ind:
        lb=f'{html.escape(r["lead_buy"][1])} {r["lead_buy"][0]:+.1f}' if r["lead_buy"] else "—"
        ls=f'{html.escape(r["lead_sell"][1])} {r["lead_sell"][0]:+.1f}' if r["lead_sell"] else "—"
        trows.append(f'<tr><td>{r["k"]}<span class="num" style="color:var(--muted);font-weight:500;font-size:.8rem"> {r["n"]} 檔</span></td><td class="r num {cls(r["inst"])}">{r["inst"]:+,.2f}</td><td class="r num {cls(r["ip"])}">{r["ip"]:+.2f}%</td><td class="r num {cls(r["fi"])}">{r["fi"]:+,.2f}</td><td class="r num {cls(r["tr"])}">{r["tr"]:+,.2f}</td><td class="r num {cls(r["de"])}">{r["de"]:+,.2f}</td><td class="r num {cls(r["d"])}">{r["d"]:+.2f}</td><td class="r num {cls(r["chg"])}">{r["chg"]:+.2f}%</td><td class="r">{lb}／{ls}</td></tr>')
    tbl=f'''<div class="tbl-wrap"><table><thead><tr><th>產業</th><th class="r">三大法人（億元）</th><th class="r">占產業成交</th><th class="r">外資</th><th class="r">投信</th><th class="r">自營商</th><th class="r">成交比重變化（百分點）</th><th class="r">平均漲跌</th><th class="r">法人買超最多／賣超最多（億元）</th></tr></thead><tbody>{"".join(trows)}</tbody></table></div>'''
    turn_sorted=sorted(ind,key=lambda r:-r["T0"])
    fl=lambda v: f'<span class="nw {cls(v)}">{"流進" if v>0 else "流出"} {v:+,.1f} 億</span>'
    turn_bar=bars([(r["k"],r["T0"],f'<span class="nw">成交 {r["T0"]:,.1f} 億</span> '+fl(r["flow1"]),r["sh0"]) for r in turn_sorted],"當日成交金額與占全市場成交比重（右側為占比；小字為當日成交金額與資金流進／流出；依金額排序）","",one=True,neutral=True,note=f'資金流進／流出以整個市場的成交金額計算：（該產業 {md(F["dates"][-1])} 占全市場成交比重 − {md(F["dates"][-2])} 占比）× {md(F["dates"][-1])} 全市場成交金額。全市場 {md(F["dates"][-1])} 成交 {F["M0"]:,.0f} 億元、{md(F["dates"][-2])} 為 {F["M1"]:,.0f} 億元；各產業流進與流出相加約為零，代表資金在產業之間移動。')
    si_buy=bars([(seg_label(r[0])[0],r[5],f'{seg_label(r[0])[1]}・買超 {r[5]:+,.1f} 億元・外資 {r[2]:+.1f}／投信 {r[3]:+.1f}／自營 {r[4]:+.1f}{ud_note(r,9,10)}{ex_note(r,8)}',r[7]) for r in SI["top"]],"三大法人買超前 15 名次產業（依金額排序，長條為金額；右側為占該次產業成交百分比，小字含買超金額）","",one=True)
    si_sell=bars([(seg_label(r[0])[0],r[5],f'{seg_label(r[0])[1]}・賣超 {r[5]:+,.1f} 億元・外資 {r[2]:+.1f}／投信 {r[3]:+.1f}／自營 {r[4]:+.1f}{ud_note(r,9,10)}{ex_note(r,8)}',r[7]) for r in SI["bot"]],"三大法人賣超前 15 名次產業（依金額排序，長條為金額；右側為占該次產業成交百分比，小字含賣超金額）","",one=True)
    st_in=bars([(seg_label(r[0])[0],r[5],f'{seg_label(r[0])[1]}・{r[5]:+,.1f} 億・比重 {r[3]/F["MA5"]*100:.2f}%→{r[2]/F["M0"]*100:.2f}%・平均漲跌 {r[6]:+.2f}%{ud_note(r,7,8)}{ex_note(r,11)}',r[4]) for r in ST["inflow"]],"成交比重增加前 15 名次產業（右側為比重增減百分點，小字為換算金額與前 5 日→當日比重）","",one=True)
    st_out=bars([(seg_label(r[0])[0],r[5],f'{seg_label(r[0])[1]}・{r[5]:+,.1f} 億・比重 {r[3]/F["MA5"]*100:.2f}%→{r[2]/F["M0"]*100:.2f}%・平均漲跌 {r[6]:+.2f}%{ud_note(r,7,8)}{ex_note(r,11)}',r[4]) for r in ST["outflow"]],"成交比重減少前 15 名次產業（右側為比重增減百分點，小字為換算金額與前 5 日→當日比重）","",one=True)
    srow=lambda x:f'<tr><td>{html.escape(x[2])} {x[1]}{stock_badges(str(x[1]))}</td><td>{x[3]}</td><td class="r num {cls(x[0])}">{x[0]:+,.2f}</td><td class="r num {cls(x[4])}">{x[4]:+,.2f}</td><td class="r num {cls(x[5])}">{x[5]:+,.2f}</td><td class="r num {cls(x[6])}">{x[6]:+,.2f}</td><td class="r num {cls(x[7] or 0)}">{"—" if x[7] is None else format(x[7],"+.2f")+"%"}</td></tr>'
    shead='<thead><tr><th>個股</th><th>市場</th><th class="r">三大法人（億元）</th><th class="r">外資</th><th class="r">投信</th><th class="r">自營商</th><th class="r">當日漲跌</th></tr></thead>'
    it=F["inst_tot"]; ws=min(ind,key=lambda r:r["inst"])
    return f'''<section aria-labelledby="s-fl"><h2 id="s-fl">資金流向：產業與次產業 <span class="tag">{md(F["dates"][-1])} 單日</span></h2>
<div class="note">兩種角度一起看：<strong>①三大法人買賣超</strong>是法人實際淨買、淨賣的金額（買賣超股數 × 當日收盤價估算），代表真正的資金進出；<strong>②成交比重變化</strong>是該族群占全市場成交金額的比重，和前 5 個交易日（{md(F["dates"][1])}–{md(F["dates"][-2])}）相比的變化，再乘上當日全市場成交金額換算成億元，代表交易資金往哪裡集中。跌停鎖住的個股買盤少、成交量會萎縮，所以在②會顯示成「撤離」，不等於賣壓變小。</div>
<div class="stats">
<div class="stat"><span class="k">三大法人合計（不含 ETF）</span><span class="v {cls(it[3])}">{it[3]:+,.2f} 億</span><span class="d">外資 {it[0]:+,.2f}／投信 {it[1]:+,.2f}／自營 {it[2]:+,.2f}</span></div>
<div class="stat"><span class="k">上市＋上櫃成交金額（不含 ETF）</span><span class="v">{F["M0"]:,.0f} 億</span><span class="d">前 5 日平均 {F["MA5"]:,.0f} 億（{(F["M0"]/F["MA5"]-1)*100:+.1f}%）</span></div>
<div class="stat"><span class="k">法人賣超最多產業：{ws["k"]}</span><span class="v {cls(ws["inst"])}">{ws["inst"]:+,.2f} 億</span><span class="d">賣超最多 {ws["lead_sell"][1] if ws["lead_sell"] else "—"} {(ws["lead_sell"][0] if ws["lead_sell"] else 0):+,.2f} 億；買超最多 {ws["lead_buy"][1] if ws["lead_buy"] else "—"} {(ws["lead_buy"][0] if ws["lead_buy"] else 0):+,.2f} 億</span></div>
</div>
<h3>產業（證交所／櫃買中心官方產業別）</h3>
{turn_bar}
{tbl}
<p class="src">「占產業成交」＝三大法人買賣超金額 ÷ 該產業當日成交金額，正值代表法人淨買、負值代表淨賣。產業別依證交所、櫃買中心公司基本資料；上市、上櫃合併計算，不含存託憑證。</p>
<h3>次產業（櫃買中心產業價值鏈分類）</h3>
<div class="twocol">{si_buy}{si_sell}</div>
<div class="twocol">{st_in}{st_out}</div>
<p class="src">次產業取自櫃買中心「產業價值鏈資訊平台」的產業鏈環節（涵蓋上市與上櫃），只列成分 5 檔以上的環節，共 {ST["nsegs"]} 個。「占成交」＝該次產業三大法人買賣超金額 ÷ 該次產業當日成交金額。一家公司可能同時屬於多個環節，各環節數字不能相加。若多個環節數字接近且含台積電，可對照小字中「扣2330」之其餘成分股平均漲跌。</p>
<h3>法人買賣超最大的個股</h3>
<div class="twocol"><div class="tbl-wrap"><table>{shead}<tbody>{"".join(srow(x) for x in F["sbuy"])}</tbody></table></div><div class="tbl-wrap"><table>{shead}<tbody>{"".join(srow(x) for x in F["ssell"])}</tbody></table></div></div>
</section>'''
